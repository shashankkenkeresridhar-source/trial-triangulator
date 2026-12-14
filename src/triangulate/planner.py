"""Multi-step retrieval planner (brief 4D): decompose, retrieve per step, combine.

Plan
  step 0  understand: intent (fine-tuned DistilBERT if trained, else the rule router), trials, outcomes (graph/NER)
  step 1..n  one retrieval per trial ("<trial name> <question without the other trial names>"), router strategy,
          each with its own top-k: evidence for trial B cannot be crowded out by trial A
  combine  Evidence Frames of all steps (+ the other registry analyses of the same outcome) -> contradiction engine
          per trial/outcome -> one answer table across trials
Decomposition happens when the question involves >= 2 trials (named, or found by graph expansion for a relational
question) or the intent is multi_hop; otherwise there is one step.

To show that the answer depends on the COMBINED evidence (brief 4D), every plan also runs the undecomposed query
once and reports which trials that single retrieval covered: e.g. "single retrieval: evidence for 1 of 2 trials;
decomposed: 2 of 2". The P9 ablation measures this over the evaluation set.
"""
from __future__ import annotations

import re
from pathlib import Path

from src.ingest.entities import load_terms
from src.retrieval.engine import RetrievalEngine

MAX_STEPS = 6
_INTENT = {"model": None, "tried": False}


def classify_intent(engine: RetrievalEngine, query: str, router_intent: str) -> tuple[str, str, float | None]:
    """(intent, source, confidence). DistilBERT if models/intent_distilbert exists and loads, else the router."""
    if not _INTENT["tried"]:
        _INTENT["tried"] = True
        mdir = Path(engine.config["paths"]["models_dir"])
        mdir = mdir if mdir.is_absolute() else Path(__file__).resolve().parents[2] / mdir
        if (mdir / "intent_distilbert" / "intent_meta.json").exists():
            try:
                from src.nlu.intent import DistilBertIntent
                _INTENT["model"] = DistilBertIntent(mdir / "intent_distilbert")
            except Exception:  # noqa: BLE001  (torch/transformers missing on this machine)
                _INTENT["model"] = None
    if _INTENT["model"] is not None:
        label, conf = _INTENT["model"].predict([query])[0]
        return label, "distilbert", round(conf, 3)
    return router_intent, "rule router", None


def _names() -> dict[str, list[str]]:
    return {nct: syns for nct, syns in (load_terms().get("trials") or {}).items()}


def _strip_other_trials(query: str, keep: str, names: dict[str, list[str]]) -> str:
    q = query
    for nct, syns in names.items():          # all trial names, including this step's (it is put in front once)
        for s in sorted(syns + [nct], key=len, reverse=True):
            q = re.sub(rf"(?i)(?<![\w-]){re.escape(s)}(?![\w-])", " ", q)
    q = re.sub(r"(?i)\b(compare|versus|vs\.?|and|between|both|either)\b", " ", q)
    return re.sub(r"\s+", " ", q).strip()


def plan(engine: RetrievalEngine, query: str) -> dict:
    _, ginfo = engine.graph.search(query, 1, allowed=engine.searchable_ids(), members=engine.trial_doc_chunk_ids)
    from src.retrieval.router import route
    router_intent = route(query, ginfo, engine.rcfg["router"]["weights"])["intent"]
    intent, src, conf = classify_intent(engine, query, router_intent)
    named = list(ginfo.get("entities", {}).get("TRIAL", []))
    trials = named or (list(ginfo.get("target_trials", [])) if intent in ("relational", "multi_hop") else [])
    outcomes = list(ginfo.get("entities", {}).get("OUTCOME", []))
    names = _names()
    decompose = (len(trials) >= 2 or intent == "multi_hop") and 0 < len(trials) <= MAX_STEPS \
        and engine.config.get("planner", {}).get("decompose", True)   # switch for the 4D ablation
    steps = []
    if decompose:
        for t in trials:
            sub = f"{names.get(t, [t])[0]} {_strip_other_trials(query, t, names)}".strip()
            steps.append({"id": len(steps) + 1, "trial": t, "subquery": sub,
                          "purpose": f"evidence for {names.get(t, [t])[0]}"})
    else:
        steps.append({"id": 1, "trial": trials[0] if len(trials) == 1 else None, "subquery": query,
                      "purpose": "single retrieval (no decomposition needed)"})
    return {"query": query, "intent": intent, "intent_source": src, "intent_confidence": conf,
            "router_intent": router_intent, "trials": trials, "outcomes": outcomes, "decomposed": decompose,
            "steps": steps, "graph_paths": ginfo.get("paths", [])}


def execute(engine: RetrievalEngine, p: dict, k: int = 5) -> dict:
    """Run every step; return per-step results and the union of retrieved chunk ids (in step order)."""
    seen, chunk_ids = set(), []
    for st in p["steps"]:
        res, info = engine.search(st["subquery"], "router", k)
        st["results"] = res
        st["seconds"] = info.get("seconds")
        st["router"] = info.get("router", {})
        for r in res:
            if r.chunk_id not in seen:
                seen.add(r.chunk_id)
                chunk_ids.append(r.chunk_id)
    # the same question WITHOUT decomposition: which trials does one retrieval cover?
    single, _ = engine.search(p["query"], "router", k)
    cov = lambda ids: sorted({t for t in p["trials"] if ids & engine.trial_chunk_ids(t)})
    p["coverage"] = {"single": cov({r.chunk_id for r in single}), "decomposed": cov(set(chunk_ids)),
                     "trials": p["trials"]}
    p["chunk_ids"] = chunk_ids
    return p
