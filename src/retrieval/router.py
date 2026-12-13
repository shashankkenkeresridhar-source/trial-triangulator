"""Reciprocal Rank Fusion (from scratch) and the adaptive query router (brief 4B).

RECIPROCAL RANK FUSION (Cormack, Clarke & Büttcher, SIGIR 2009)
    RRF(d) = Σ_r  w_r / (k + rank_r(d))          rank starts at 1; k = 60 (config)
Why ranks and not scores? BM25 scores (0..30), cosine similarities (0..1) and graph scores (counts) live on
different scales, and normalising them is fragile. Ranks are comparable across retrievers. The constant k
damps the influence of the very top ranks, so one retriever alone can't dominate: rank 1 gives 1/61,
rank 10 gives 1/70. A chunk ranked well by SEVERAL retrievers wins. The weights w_r let the router trust one
retriever more for a given query type.

THE ROUTER: decides which retrievers to use and how much to trust each, from TRANSPARENT query features:
  exact       NCT id, sponsor study number, quoted phrase, trial acronym, a specific number ("0.79")
              -> BM25-heavy (exact tokens matter, embeddings blur them)
  temporal    a calendar filter ("before 2022") or a timepoint ("at 12 weeks")
              -> date filter + timepoint boost on top of the hybrid
  relational  "which trials", "tested", "compared", "sponsored", "enrolled", or drug/population without a trial
              -> graph-heavy
  multi_hop   two or more trials, or comparison words ("compare", "versus", "differ", "both")
              -> hybrid now; decomposed into sub-questions in P7
  semantic    none of the above (paraphrased, conceptual questions)
              -> dense-heavy
The rules give a transparent first decision. In P6 the fine-tuned intent classifier is added as an extra
signal, and the UI shows which features fired.
"""
from __future__ import annotations

import re
from collections import defaultdict

from src.retrieval.temporal import TemporalInfo, parse_temporal

EXACT_RE = re.compile(r'"[^"]+"|\bNCT\d{8}\b|\b\d+\.\d+\b|\b[A-Z]\d{3,}[A-Z]*\d+\b|\b\d{4}\.\d{3}\b')
RELATION_RE = re.compile(r"\b(which|what) (trials?|studies|drugs?)\b|\btested\b|\bsponsor|\benroll|\bcompared? (with|to|against)\b|"
                         r"\bwhich (outcomes?|populations?)\b|\blist\b", re.I)
COMPARE_RE = re.compile(r"\bcompar(e|ed|ison)\b|\bversus\b|\bvs\.?\b|\bdiffer|\bboth\b|\bconsistent\b|\bcontradict|\bagree\b", re.I)


def rrf(rankings: dict[str, list[int]], weights: dict[str, float], k: int = 60) -> list[tuple[int, float]]:
    scores: dict[int, float] = defaultdict(float)
    for name, ranked_ids in rankings.items():
        w = weights.get(name, 0.0)
        if w <= 0:
            continue
        for rank, cid in enumerate(ranked_ids, start=1):
            scores[cid] += w / (k + rank)
    return sorted(scores.items(), key=lambda x: -x[1])


def route(query: str, graph_info: dict, weights_cfg: dict) -> dict:
    """Return {intent, weights, temporal, features (why)}."""
    features = []
    ents = graph_info.get("entities", {})
    n_trials = len(ents.get("TRIAL", []))
    temporal: TemporalInfo = parse_temporal(query)
    exact_hits = EXACT_RE.findall(query)
    if exact_hits:
        features.append(f"exact tokens: {exact_hits[:4]}")
    if n_trials:
        features.append(f"trial(s) named: {ents['TRIAL']}")
    if temporal.is_temporal:
        features.append(f"temporal: {temporal.matched}")
    rel = RELATION_RE.search(query)
    if rel:
        features.append(f"relation words: '{rel.group(0)}'")
    if (ents.get("DRUG") or ents.get("POPULATION")) and not n_trials:
        features.append("drug/population without a named trial -> graph expansion")
    cmp_ = COMPARE_RE.search(query)
    if cmp_:
        features.append(f"comparison words: '{cmp_.group(0)}'")

    if n_trials >= 2 or (cmp_ and (n_trials >= 1 or ents.get("DRUG"))):
        intent = "multi_hop"
    elif rel or ((ents.get("DRUG") or ents.get("POPULATION")) and not n_trials and not ents.get("OUTCOME")):
        intent = "relational"
    elif exact_hits or (n_trials == 1 and not temporal.is_temporal):
        intent = "exact"
    elif temporal.is_temporal:
        intent = "temporal"
    else:
        intent = "semantic"
    weights = dict(weights_cfg.get(intent, weights_cfg["default"]))
    if not features:
        features.append("no special features -> semantic (dense-heavy)")
    return {"intent": intent, "weights": weights, "temporal": temporal, "features": features}
