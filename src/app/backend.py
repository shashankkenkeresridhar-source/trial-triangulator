"""Back end of the Streamlit app (P4): everything the UI shows, as plain functions that can be tested without a browser.

Brief, section 6: the examiner must be able to upload new documents, submit unseen queries, inspect evidence and
compare retrieval strategies. Mapping:
  upload            ingest_upload()   -> the P2 pipeline (classification, dedup, entities, frames) + incremental index
  unseen queries    investigate()     -> router retrieval + Evidence Frames of the retrieved chunks (extractive mode)
  inspect evidence  evidence()        -> chunk text in its document context, entities, frames, relations, metadata
  compare           compare()         -> all six strategies on the same query, latency, overlap of their top-k
Extractive mode = no LLM: the answer is the extracted evidence itself. Conflict classification (4E) comes in P7,
generated + verified answers (4F) in P8; the UI says so instead of pretending.
"""
from __future__ import annotations

import json
import re
import threading
import time
from collections import defaultdict
from pathlib import Path

from src.ingest.entities import load_terms
from src.retrieval.engine import STRATEGIES, RetrievalEngine, asks_for_result
from src.retrieval.text import tokenize
from src.utils.config import REPO_ROOT, resolve_path

LOCK = threading.Lock()             # one writer/reader at a time: SQLite connection shared by Streamlit threads
UPLOAD_TYPES = ["pdf", "xml", "nxml", "json", "html", "htm", "txt", "md"]


def trial_names() -> dict[str, str]:
    return {nct: (syns[0] if syns else nct) for nct, syns in (load_terms().get("trials") or {}).items()}


def label_trial(nct: str | None) -> str:
    if not nct:
        return "?"
    name = trial_names().get(nct)
    return f"{name} ({nct})" if name and name != nct else nct


# ---------------------------------------------------------------------------------------------- upload
def index_new_chunks(engine: RetrievalEngine) -> dict:
    """Incremental indexing (brief 4A): only chunks that are not yet in BM25 / the dense index are added."""
    engine._searchable, engine._trial_chunks, engine._meta_cache = None, {}, {}
    chunks = engine.searchable_chunks()
    new = [(c, t) for c, t in chunks if c not in engine.bm25.doc_len]
    t0 = time.perf_counter()
    engine.bm25.add_many(new)
    engine.bm25.save(engine.index_dir / "bm25.pkl")
    out = {"new_chunks": len(new), "bm25_seconds": round(time.perf_counter() - t0, 3), "bm25_N": engine.bm25.N}
    if engine.dense is not None and new:
        res = engine.dense.add([c for c, _ in new], [t for _, t in new])
        out["dense"] = {"model": engine.dense.encoder.name, **res}
    engine.conn.executemany("UPDATE chunks SET indexed=1 WHERE chunk_id=?", [(c,) for c, _ in new])
    engine.conn.commit()
    return out


def ingest_upload(ingestor, engine: RetrievalEngine, filename: str, data: bytes) -> dict:
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(filename).name)
    folder = resolve_path(engine.config, "raw_data") / "uploads"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / safe
    path.write_bytes(data)
    with LOCK:
        t0 = time.perf_counter()
        report = ingestor.ingest_document(path)
        if report.get("status") == "ok":
            report["indexing"] = index_new_chunks(engine)
            row = engine.conn.execute("SELECT doc_type_pred, doc_type_conf FROM documents WHERE doc_id=?",
                                      (report["doc_id"],)).fetchone()
            if row:
                report["doc_type_pred"], report["doc_type_conf"] = row[0], round(row[1] or 0, 3)
        report["total_seconds"] = round(time.perf_counter() - t0, 2)
    report.pop("meta", None)
    return report


# ---------------------------------------------------------------------------------------------- investigate
def frames_for_chunks(engine: RetrievalEngine, chunk_ids: list[int]) -> list[dict]:
    if not chunk_ids:
        return []
    q = (f"SELECT f.*, c.heading FROM frames f JOIN chunks c ON c.chunk_id=f.chunk_id "
         f"WHERE f.chunk_id IN ({','.join('?' * len(chunk_ids))})")
    return [dict(r) for r in engine.conn.execute(q, chunk_ids)]


def fmt_frame(f: dict) -> str:
    stat = (f.get("statistic_type") or "estimate").replace("_", " ")
    val = "" if f.get("value") is None else f"{f['value']:g}"
    ci = f" ({f['ci_low']:g} to {f['ci_high']:g})" if f.get("ci_low") is not None and f.get("ci_high") is not None else ""
    pv = str(f.get("p_value") or "").replace("=", "").strip()
    p = f", p {pv}" if pv else ""
    return f"{stat} {val}{ci}{p}".strip()


def highlight(text: str, query: str, width: int = 420) -> str:
    """The passage around the densest match of query words, with those words in bold (markdown)."""
    terms = {t for t in tokenize(query) if len(t) > 2}
    flat = " ".join(text.split())
    if not terms:
        return flat[:width]
    hits = [m.start() for m in re.finditer(r"[A-Za-z0-9.\-]+", flat) if m.group(0).lower() in terms]
    start = max(0, (hits[0] if hits else 0) - width // 4)
    piece = flat[start:start + width]
    for t in sorted(terms, key=len, reverse=True):
        piece = re.sub(rf"(?i)(?<![\w*])({re.escape(t)})(?![\w*])", r"**\1**", piece)
    return ("…" if start else "") + piece + ("…" if start + width < len(flat) else "")


_NLI = {"model": None, "tried": False}


def get_nli(engine: RetrievalEngine):
    if not _NLI["tried"]:
        _NLI["tried"] = True
        try:
            from src.nlu.nli import NLI
            _NLI["model"] = NLI(engine.config["nlu"]["nli"]["model"])
        except Exception:  # noqa: BLE001  (no sentence-transformers / model on this machine)
            _NLI["model"] = None
    return _NLI["model"]


def registry_siblings(engine: RetrievalEngine, frames: list[dict]) -> list[dict]:
    """Other registry analyses of the same trial + outcome + primary/secondary (P4b): DELIVER 0.82 and 0.83."""
    keys = {(f.get("trial_id"), f.get("outcome_canonical"), f.get("outcome_type")) for f in frames
            if f.get("method") == "registry_structured" and f.get("outcome_canonical")}
    have, extra = {f["frame_id"] for f in frames}, []
    for t, oc, ot in keys:
        for r in engine.conn.execute(
                "SELECT f.*, c.heading FROM frames f JOIN chunks c ON c.chunk_id=f.chunk_id WHERE f.method='registry_structured' "
                "AND f.trial_id=? AND f.outcome_canonical=? AND f.outcome_type=?", (t, oc, ot)):
            if r["frame_id"] not in have:
                have.add(r["frame_id"])
                extra.append(dict(r) | {"retrieved": False})
    return extra


def inference_for(f: dict) -> str:
    from src.triangulate.contradiction import null_value, significance
    sig = significance(f)
    stat = (f.get("statistic_type") or "estimate").replace("_", " ")
    arm = f.get("intervention") or "the drug"
    if sig is None:
        return f"{label_trial(f['trial_id'])}: {stat} {f.get('value')} without an interval: significance cannot be judged."
    if sig == "null":
        return (f"{label_trial(f['trial_id'])} · {f.get('outcome_canonical')}: the interval includes {null_value(f.get('statistic_type') or ''):g}, "
                f"so no statistically significant difference.")
    return (f"{label_trial(f['trial_id'])} · {f.get('outcome_canonical')}: the interval lies entirely {sig} "
            f"{null_value(f.get('statistic_type') or ''):g} ({arm} vs {f.get('comparator') or 'comparator'}): statistically significant.")


def investigate(engine: RetrievalEngine, query: str, k: int = 5, use_nli: bool = True) -> dict:
    """P7: plan (4D) -> retrieve per step -> frames -> contradiction engine (4E) -> five separate sections:
    supported facts, conflicting evidence (+ explained differences), inferences, missing information, uncertainty."""
    from src.triangulate.contradiction import EXPLAINED, triangulate
    from src.triangulate.planner import execute, plan
    with LOCK:
        p = execute(engine, plan(engine, query), k)
        frames = frames_for_chunks(engine, p["chunk_ids"])
        for f in frames:
            f["retrieved"] = True
        if p["trials"]:                       # keep frames of the trials asked about (when trials were named/found)
            frames = [f for f in frames if not f.get("trial_id") or f["trial_id"] in p["trials"]]
        if p["outcomes"]:
            focus = [f for f in frames if f.get("outcome_canonical") in p["outcomes"]]
            frames = focus or frames
        else:
            # "primary outcome" / "secondary outcome" without naming it: keep the trial's registered primary
            # (secondary) outcomes, and text frames about those same outcome ids
            want = "primary" if re.search(r"\bprimary\b", query, re.I) else ("secondary" if re.search(r"\bsecondary\b", query, re.I) else None)
            if want:
                ids = {(f["trial_id"], f["outcome_canonical"]) for f in frames
                       if f.get("method") == "registry_structured" and f.get("outcome_type") == want}
                frames = [f for f in frames if (f.get("trial_id"), f.get("outcome_canonical")) in ids] or frames
        # P7c structured lookup: the asked outcome(s) for every trial in play, straight from the registry frames,
        # even if the chunk holding them was not in the top-k (D07: NT-proBNP in EMPULSE)
        if p["outcomes"] and engine.config.get("planner", {}).get("structured_lookup", True):   # off in the 4D ablation
            in_play = p["trials"] or sorted({f["trial_id"] for f in frames if f.get("trial_id")})
            have = {f["frame_id"] for f in frames}
            for t in in_play:
                for r in engine.conn.execute(
                        f"SELECT f.*, c.heading FROM frames f JOIN chunks c ON c.chunk_id=f.chunk_id WHERE f.method='registry_structured' "
                        f"AND f.trial_id=? AND f.outcome_canonical IN ({','.join('?' * len(p['outcomes']))})", (t, *p["outcomes"])):
                    if r["frame_id"] not in have:
                        have.add(r["frame_id"])
                        frames.append(dict(r) | {"retrieved": False})
            frames = [f for f in frames if f.get("outcome_canonical") in p["outcomes"]]   # P7d: no fall-back to unrelated results
        frames += registry_siblings(engine, frames)
        # P7c: the same sentence can sit in two chunks (overlap) -> keep one frame per distinct result
        uniq, seen_k = [], set()
        for f in frames:
            key = (f.get("trial_id"), f.get("outcome_canonical"), f.get("statistic_type"), f.get("value"),
                   f.get("ci_low"), f.get("ci_high"), f.get("doc_id"), f.get("scope"))
            if key not in seen_k:
                seen_k.add(key)
                uniq.append(f)
        frames = uniq
        tri = triangulate([f for f in frames if f.get("trial_id")], get_nli(engine) if use_nli else None)
        seen_c, results = set(), []
        for st_ in p["steps"]:                 # passages of all steps, each chunk once
            for r_ in st_["results"]:
                if r_.chunk_id not in seen_c:
                    seen_c.add(r_.chunk_id)
                    results.append(r_)

    def row(f, extra=None):
        return {"trial": label_trial(f.get("trial_id")), "outcome id": f.get("outcome_canonical") or "",
                "outcome (as written)": (f.get("outcome") or "")[:110], "type": f.get("outcome_type") or "",
                "estimate": fmt_frame(f), "scope": f.get("scope") or "", "population": (f.get("population") or "")[:50],
                "timepoint": (f.get("timepoint") or "")[:40], "source": f"{f['doc_id']} · {(f.get('heading') or '')[:40]}",
                "extraction": "registry" if f.get("method") == "registry_structured" else "text",
                "retrieved": "yes" if f.get("retrieved") else "no: other analysis of the same outcome",
                "chunk_id": f["chunk_id"], "_value": f.get("value"), "_ci_low": f.get("ci_low")} | (extra or {})

    facts, conflicts, explained, inferences, uncertainty = [], [], [], [], []
    for g in tri:
        agree = {id(c["frame"]): c for c in g["comparisons"] if c["category"] == "consistent"}
        for a in g["anchors"]:
            corr = [c["frame"]["doc_id"] for c in g["comparisons"] if c["anchor"] is a and c["category"] == "consistent"]
            facts.append(row(a, {"corroborated by": ", ".join(sorted(set(corr))) or "–"}))
            inferences.append(inference_for(a))
            if a.get("method") != "registry_structured":
                uncertainty.append(f"{label_trial(g['trial_id'])} · {g['outcome']}: only text-extracted evidence (no registry result).")
            if (a.get("scope") or "overall") != "overall":     # P7g: e.g. DELIVER worsening HF 0.84 only in HFimpEF
                uncertainty.append(f"{label_trial(g['trial_id'])} · {g['outcome']}: only a {a['scope']} result in the evidence "
                                   f"({a.get('population') or 'see source'}); no overall result was found.")
        for c in g["comparisons"]:
            item = {"trial": label_trial(g["trial_id"]), "outcome": g["outcome"], "category": c["label"],
                    "reason": "; ".join(c["reasons"]), "a": f"{fmt_frame(c['anchor'])} [{c['anchor']['doc_id']}]",
                    "b": f"{fmt_frame(c['frame'])} [{c['frame']['doc_id']}]",
                    "b sentence": " ".join((c["frame"].get("evidence") or "").split())[:200]
                    if c["frame"].get("method") != "registry_structured" else "(registry)",
                    "nli contradiction": c.get("nli_contradiction"),
                    "_chunk_id": c["frame"].get("chunk_id"), "_value": c["frame"].get("value"),
                    "_ci_low": c["frame"].get("ci_low")}
            if c["category"] in ("genuine_contradiction", "unexplained_difference"):
                conflicts.append(item)
            elif c["category"] in EXPLAINED:
                explained.append(item)
        if len({fmt_frame(a) for a in g["anchors"]}) == 1 and len(g["anchors"]) == 1 and not g["comparisons"]:
            uncertainty.append(f"{label_trial(g['trial_id'])} · {g['outcome']}: a single source; nothing to corroborate it.")
    # cross-trial inference (entity differences are comparisons, not contradictions)
    by_outcome: dict[str, list] = defaultdict(list)
    for g in tri:
        a = next((x for x in g["anchors"] if x.get("method") == "registry_structured"), None) or \
            next((x for x in g["anchors"] if (x.get("scope") or "overall") == "overall"), None)   # P7e: DELIVER win ratio is text-only
        if a:
            by_outcome[g["outcome"]].append(a)
    from src.triangulate.contradiction import significance
    for oc, anchors in by_outcome.items():
        if len({a["trial_id"] for a in anchors}) >= 2:
            sigs = {label_trial(a["trial_id"]): significance(a) for a in anchors}
            same = len(set(sigs.values())) == 1
            inferences.append(f"Across trials, `{oc}`: " + "; ".join(f"{t}: {s or 'n/a'}" for t, s in sigs.items())
                              + (" → same conclusion in every trial." if same else " → the trials point in different "
                                 "directions or differ in significance (different trials: a comparison, not a contradiction)."))

    # P7e (4E terminology): "DAPA-HF reports 0.74 and 0.75 ... Contradiction?" -> say which result each number is
    asked_nums = {float(x) for x in re.findall(r"(?<![\d.])[01]\.\d{1,3}(?![\d.])", query)}
    if len(asked_nums) >= 2:
        where = defaultdict(set)
        for g in tri:
            for a in g["anchors"]:
                if a.get("value") in asked_nums and (a.get("scope") or "overall") == "overall":
                    where[a["value"]].add(f"{g['outcome']} ({(a.get('statistic_type') or '').replace('_', ' ')})")
        if len(where) >= 2 and len({frozenset(v) for v in where.values()}) == len(where):
            inferences.insert(0, "The numbers in the question are different results, not one result reported twice: " + "; ".join(
                f"{v:g} = {', '.join(sorted(where[v]))}" for v in sorted(where)) + ". Different endpoints or measures, so not a contradiction.")
    graph_answer = []
    if p["intent"] == "relational" and p["graph_paths"]:
        # relational questions are answered by the graph (which trials / sponsors / populations), with the
        # registry record as the source of each link; numbers are only context
        graph_answer = [{"link": path, "source": f"registry:{path.split('-> ')[-1]}" if "-> NCT" in path else "registry"}
                        for path in p["graph_paths"]]
        if not asks_for_result(query):
            facts, conflicts, explained, inferences = [], [], [], []   # a list question: the answer is the graph
    missing = []
    if p["decomposed"]:
        cov = p["coverage"]
        if len(cov["single"]) < len(cov["trials"]):
            missing.append(f"Without decomposition, one retrieval found evidence for {len(cov['single'])} of "
                           f"{len(cov['trials'])} trials; the plan retrieved per trial and found {len(cov['decomposed'])}.")
    asked = p["outcomes"]
    for t in p["trials"]:
        if (asks_for_result(query) or asked) and not any(g["trial_id"] == t and (not asked or g["outcome"] in asked) for g in tri):
            missing.append(f"No extracted result for {label_trial(t)}" + (f" on {', '.join(asked)}" if asked else "") + ".")
    if not results:
        missing.append("Nothing retrieved: the corpus may not cover this question.")
    if p["intent"] == "unanswerable" and (p["intent_confidence"] or 0) >= 0.9 and not p["trials"] and not p["outcomes"]:
        missing.append("The intent classifier judges this question out of scope for the corpus: treat any evidence with care.")
    ev_trials = list(dict.fromkeys(p["trials"] + [g["trial_id"] for g in tri]))
    coverage, known = source_coverage(engine, ev_trials[:8])
    missing += [f"Known corpus gap: {g}" for g in known]
    for f in [x for g in tri for x in g["anchors"]] :
        from src.triangulate.contradiction import significance as _sig
        if _sig(f) == "null":
            uncertainty.append(f"{label_trial(f['trial_id'])} · {f.get('outcome_canonical')}: interval crosses the null "
                               f"({fmt_frame(f)}).")
    if conflicts:
        uncertainty.append(f"{len(conflicts)} difference(s) could not be explained by scope, time, measure or reporting.")

    passages = [{"rank": x.rank, "chunk_id": x.chunk_id, "doc_id": x.doc_id, "source_type": x.source_type,
                 "heading": x.heading, "score": x.score, "snippet": highlight(x.text, query),
                 "ranks": x.explain.get("ranks", {}), "coverage_for": x.explain.get("coverage_for"),
                 "timepoint_match": x.explain.get("timepoint_match", False)} for x in results]
    plan_view = {k2: p[k2] for k2 in ("intent", "intent_source", "intent_confidence", "router_intent", "trials",
                                       "outcomes", "decomposed", "coverage", "graph_paths")}
    plan_view["steps"] = [{"step": st["id"], "purpose": st["purpose"], "sub-query": st["subquery"],
                           "results": len(st["results"]), "ms": round((st["seconds"] or 0) * 1000, 1),
                           "router": st["router"].get("intent")} for st in p["steps"]]
    first_router = p["steps"][0]["router"] if p["steps"] else {}
    return {"query": query, "plan": plan_view, "router": first_router,
            "seconds": sum(st["seconds"] or 0 for st in p["steps"]), "facts": facts, "conflicts": conflicts,
            "explained": explained, "inferences": list(dict.fromkeys(inferences)), "missing": missing,
            "uncertainty": list(dict.fromkeys(uncertainty)), "passages": passages, "coverage": coverage,
            "graph_answer": graph_answer,
            "graph": {"paths": p["graph_paths"]}}


ABSTAIN_TEXT = ("The corpus does not contain enough verified evidence to answer this question. "
                "See 'Missing information' for what was looked for.")


def nli_mode(engine: RetrievalEngine) -> str:
    """gate | advisory: decided on the DEV split by scripts.eval_verifier (results/p8_verifier/nli_decision.json)."""
    f = resolve_path(engine.config, "results_dir") / "p8_verifier" / "nli_decision.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8")).get("nli_mode", "gate")
    return engine.config.get("verification", {}).get("nli_mode", "gate")


def answer(engine: RetrievalEngine, query: str, k: int = 5, generator: str | None = None, use_nli: bool = True,
           max_passages: int | None = None, context_chars: int | None = None, checks: tuple[str, ...] | None = None) -> dict:
    """P8 (4F): investigate -> generate from numbered sources -> verify every claim -> if the verifier finds no
    supported claim, or an asked trial/outcome has no evidence, retrieve again with a larger k -> answer / partial /
    abstain. The investigation of the last round is returned too, so the UI shows the evidence behind the answer."""
    from src.llm.generate import answer_type, build_sources, generate, generation_dict
    from src.verification.verifier import Verifier, claim_rows
    vcfg, lcfg = engine.config.get("verification", {}), engine.config.get("llm", {})
    if generator is None:
        from src.llm.generate import default_generator
        generator = default_generator(engine.config)
    max_passages = max_passages or lcfg.get("max_context_passages", 3)
    context_chars = context_chars or lcfg.get("context_chars", 600)
    nli = get_nli(engine) if use_nli else None
    verifier = Verifier(engine.tagger, nli, checks or ("citation", "numbers", "entities", "nli"), nli_mode=nli_mode(engine))
    rounds, kk, prev_sig = [], k, None
    for attempt in range(int(vcfg.get("max_retries", 2)) + 1):
        inv_k = investigate(engine, query, kk, use_nli=use_nli)
        atype = answer_type(query)
        if atype:   # P10e: the missing-information section says what kind of answer was not extracted
            what = {"count": "participant or event count", "date": "date"}[atype]
            trials = ", ".join(label_trial(t) for t in inv_k["plan"]["trials"]) or "the asked trial(s)"
            inv_k["missing"].insert(0, f"No extracted {what} for {trials}: Evidence Frames hold effect estimates, not "
                                       f"{what}s. The retrieved passages below may contain it.")
        sources_k, notes_k = build_sources(engine.conn, inv_k, max_passages, context_chars)
        sig = tuple(s.text for s in sources_k)
        if sig == prev_sig:                      # the larger k gave the generator nothing new: stop
            rounds[-1]["note"] = f"retry with k={kk} found no new evidence"
            break
        prev_sig, inv, sources, notes = sig, inv_k, sources_k, notes_k
        gen = generate(generator, query, inv, sources, notes, lcfg.get("max_new_tokens", 220))
        with LOCK:
            ver = verifier.verify_answer(gen.text, sources, inv["missing"])
        gaps = [m for m in inv["missing"] if m.startswith("No extracted result") or m.startswith("Nothing retrieved")]
        rounds.append({"round": attempt + 1, "k": kk, "sources": len(sources), "claims": len(ver["claims"]),
                       "supported": ver["n_supported"], "unsupported": ver["n_unsupported"], "gaps": len(gaps),
                       "generation s": round(gen.latency_s, 3), "cached": gen.cached, "note": ""})
        if (ver["n_supported"] > 0 and not gaps) or ver["abstains"]:
            break
        kk *= int(vcfg.get("retry_top_k_multiplier", 2))
    if ver["abstains"] or ver["n_supported"] == 0:
        decision, shown = "abstain", ABSTAIN_TEXT
    else:
        decision = "partial" if (ver["n_unsupported"] or gaps) else "answer"
        shown = ver["shown_answer"]
    return {"query": query, "decision": decision, "answer": shown, "raw_answer": gen.text,
            "generation": generation_dict(gen), "claims": claim_rows(ver), "support_rate": ver["support_rate"],
            "rounds": rounds, "sources": [{"id": s.sid, "doc_id": s.doc_id, "heading": s.heading[:70], "kind": s.kind,
                                           "text": s.text} for s in sources],
            "investigation": inv, "generator": generator}


def source_coverage(engine: RetrievalEngine, trials: list[str]) -> tuple[list[dict], list[str]]:
    """Which source types the corpus has for each trial, plus the curated known gaps (configs/corpus.yaml).
    P4c: the earlier check only fired for numeric questions about a named trial, so e.g. DAPA-MI's missing
    publication was never mentioned. Coverage is shown for every trial in the evidence."""
    import yaml
    gaps_cfg = yaml.safe_load((REPO_ROOT / "configs" / "corpus.yaml").read_text(encoding="utf-8")).get("known_gaps", [])
    rows, gaps = [], []
    for t in trials:
        n = {st: 0 for st in ("registry", "publication", "regulatory_review")}
        for (st,) in engine.conn.execute("SELECT source_type FROM documents WHERE ';' || trial_ids || ';' LIKE ?", (f"%;{t};%",)):
            n[st] = n.get(st, 0) + 1
        rows.append({"trial": label_trial(t), "registry": n["registry"], "publications": n["publication"],
                     "FDA reviews": n["regulatory_review"]})
        name = trial_names().get(t, t)
        gaps += [g for g in gaps_cfg if g.split(":")[0].strip().lower() == name.lower()]
    return rows, gaps


# ---------------------------------------------------------------------------------------------- compare
def compare(engine: RetrievalEngine, query: str, k: int = 5, strategies: list[str] | None = None) -> dict:
    out, ids = {}, {}
    with LOCK:
        for s in strategies or STRATEGIES:
            if s == "dense" and engine.dense is None:
                continue
            res, info = engine.search(query, s, k)
            out[s] = {"seconds": info["seconds"], "results": [
                {"rank": x.rank, "chunk_id": x.chunk_id, "doc_id": x.doc_id, "heading": x.heading[:70],
                 "snippet": " ".join(x.text.split()[:24]) + "…"} for x in res],
                "extra": {kk: info[kk] for kk in ("expansion_terms", "router", "graph") if kk in info}}
            ids[s] = {x.chunk_id for x in res}
    names = list(ids)
    overlap = {a: {b: round(len(ids[a] & ids[b]) / len(ids[a] | ids[b]), 2) if ids[a] | ids[b] else 0.0 for b in names}
               for a in names}
    return {"strategies": out, "overlap": overlap}


# ---------------------------------------------------------------------------------------------- evidence
def evidence(engine: RetrievalEngine, chunk_id: int, context_chars: int = 700) -> dict | None:
    with LOCK:
        row = engine.conn.execute(
            "SELECT c.*, d.title, d.source_type, d.file_format, d.url, d.licence, d.doc_date, d.trial_ids, d.text_path, "
            "d.doc_type_pred, d.doc_type_conf, d.meta_json FROM chunks c JOIN documents d ON d.doc_id=c.doc_id "
            "WHERE c.chunk_id=?", (chunk_id,)).fetchone()
        if not row:
            return None
        row = dict(row)
        ents = [dict(r) for r in engine.conn.execute(
            "SELECT label, text, canonical, method FROM entities WHERE chunk_id=? ORDER BY start", (chunk_id,))]
        frames = frames_for_chunks(engine, [chunk_id])
        rels = [dict(r) for r in engine.conn.execute(
            "SELECT subj, pred, obj, method FROM relations WHERE chunk_id=?", (chunk_id,))]
        dup = None
        if row.get("duplicate_of"):
            dup = engine.conn.execute("SELECT doc_id FROM chunks WHERE chunk_id=?", (row["duplicate_of"],)).fetchone()
    before = after = ""
    tp = REPO_ROOT / row["text_path"] if row.get("text_path") else None
    if tp and tp.exists() and row.get("char_start") is not None:
        full = tp.read_text(encoding="utf-8")
        before = full[max(0, row["char_start"] - context_chars):row["char_start"]]
        after = full[row["char_end"]:row["char_end"] + context_chars]
    meta = json.loads(row.pop("meta_json") or "{}")
    for k in ("minhash",):
        row.pop(k, None)
    return {"chunk": row, "before": before, "after": after, "entities": ents, "frames": frames, "relations": rels,
            "trials": [label_trial(t) for t in (row.get("trial_ids") or "").split(";") if t],
            "duplicate_of_doc": dup[0] if dup else None, "meta": {k: v for k, v in meta.items() if not isinstance(v, (dict, list))}}


# ---------------------------------------------------------------------------------------------- triangulation preview
def outcome_options(engine: RetrievalEngine) -> list[str]:
    with LOCK:
        return [r[0] for r in engine.conn.execute(
            "SELECT outcome_canonical, COUNT(*) n FROM frames WHERE outcome_canonical != '' "
            "GROUP BY outcome_canonical ORDER BY n DESC")]


def triangulation_rows(engine: RetrievalEngine, outcome: str, trial: str | None = None,
                       include_text: bool = False) -> list[dict]:
    """Registry frames (structured, reliable) by default; text-extracted frames (regex over sentences/tables, lower
    precision: outcome and trial can be wrong) only on request, and never those without a trial."""
    q = ("SELECT f.*, c.heading FROM frames f LEFT JOIN chunks c ON c.chunk_id=f.chunk_id WHERE f.outcome_canonical=? "
         "AND f.trial_id != ''" + ("" if include_text else " AND f.method='registry_structured'")
         + (" AND f.trial_id=?" if trial else "") + " ORDER BY f.trial_id, f.source_type, f.value")
    with LOCK:
        rows = [dict(r) for r in engine.conn.execute(q, (outcome, trial) if trial else (outcome,))]
    return [{"trial": label_trial(r["trial_id"]), "source": r["source_type"], "estimate": fmt_frame(r),
             "outcome (as written)": (r.get("outcome") or "")[:90], "type": r.get("outcome_type") or "",
             "analysis set": (r.get("analysis_set") or "")[:50], "timepoint": (r.get("timepoint") or "")[:40],
             "method": r.get("method"), "document": r["doc_id"], "chunk_id": r["chunk_id"]} for r in rows]


def triangulation_view(engine: RetrievalEngine, outcome: str, trial: str | None = None, include_text: bool = True,
                       use_nli: bool = True) -> list[dict]:
    from src.triangulate.contradiction import triangulate
    q = ("SELECT f.*, c.heading FROM frames f LEFT JOIN chunks c ON c.chunk_id=f.chunk_id WHERE f.outcome_canonical=? "
         "AND f.trial_id != ''" + ("" if include_text else " AND f.method='registry_structured'") + (" AND f.trial_id=?" if trial else ""))
    with LOCK:
        frames = [dict(r) for r in engine.conn.execute(q, (outcome, trial) if trial else (outcome,))]
        groups = triangulate(frames, get_nli(engine) if use_nli else None)
    out = []
    for g in groups:
        rows = [{"role": "anchor", "category": "–", "estimate": fmt_frame(a), "scope": a.get("scope") or "",
                 "source": a["doc_id"], "outcome (as written)": (a.get("outcome") or "")[:90], "reason": "",
                 "chunk_id": a["chunk_id"]} for a in g["anchors"]]
        rows += [{"role": "compared", "category": c["label"], "estimate": fmt_frame(c["frame"]),
                  "scope": c["frame"].get("scope") or "", "source": c["frame"]["doc_id"],
                  "outcome (as written)": (c["frame"].get("outcome") or "")[:90], "reason": "; ".join(c["reasons"]),
                  "chunk_id": c["frame"]["chunk_id"]} for c in g["comparisons"]]
        out.append({"trial": label_trial(g["trial_id"]), "outcome": g["outcome"], "rows": rows})
    return out


# ---------------------------------------------------------------------------------------------- corpus
def corpus_overview(engine: RetrievalEngine) -> dict:
    with LOCK:
        docs = [dict(r) for r in engine.conn.execute(
            "SELECT d.doc_id, d.source_type, d.file_format, substr(d.title,1,80) title, d.trial_ids, d.doc_date, "
            "d.doc_type_pred, round(d.doc_type_conf,2) conf, d.n_chunks, d.licence FROM documents d ORDER BY d.source_type, d.doc_id")]
        counts = {t: engine.conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                  for t in ("documents", "chunks", "entities", "relations", "frames")}
        counts["searchable chunks"] = len(engine.searchable_ids())
    reports = sorted(str(p.relative_to(REPO_ROOT)) for p in (REPO_ROOT / "results").rglob("*.md")) if (REPO_ROOT / "results").exists() else []
    ev = {}
    for name in ("queries.jsonl", "dev_queries.jsonl"):
        p = REPO_ROOT / "eval" / name
        if p.exists():
            rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
            ev[name] = {"items": len(rows), "verified": sum(bool(r.get("verified")) for r in rows),
                        "by_type": dict(sorted(defaultdict(int, {}).items()))}
            by = defaultdict(int)
            for r in rows:
                by[r["type"]] += 1
            ev[name]["by_type"] = dict(by)
    for d in docs:
        d["trials"] = ", ".join(trial_names().get(t, t) for t in (d.pop("trial_ids") or "").split(";") if t)
    return {"documents": docs, "counts": counts, "reports": reports, "eval": ev}
