"""P3 demo: the same queries through every retrieval strategy, side by side.

    python -m scripts.compare_retrievers                       # the built-in example queries
    python -m scripts.compare_retrievers --query "your question"
    python -m scripts.compare_retrievers --dense-models all    # also dense results of every built embedding model

These example queries are for development/demonstration ONLY. They must not be copied into the
evaluation set (eval/queries.jsonl), which is written separately in P5.
Output: results/p3_retrieval/examples.md
"""
from __future__ import annotations

import argparse
import sys

from src.retrieval.dense import DenseIndex, Encoder, model_slug
from src.retrieval.engine import STRATEGIES, RetrievalEngine
from src.utils.config import load_config, resolve_path
from src.utils.logging_setup import setup_logging

EXAMPLES = [
    ("exact", "EMPEROR-Preserved primary outcome hazard ratio"),
    ("semantic", "does the drug help people whose heart still pumps normally"),
    ("relational", "which trials tested dapagliflozin"),
    ("temporal", "change in 6-minute walk distance at 12 weeks"),
    ("multi_hop", "compare DAPA-HF and DELIVER on cardiovascular death"),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--query", action="append")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--dense-models", default="default", help="'default' or 'all' (every model built by build_index)")
    args = ap.parse_args()
    config = load_config()
    setup_logging(config)
    eng = RetrievalEngine(config)
    extra_dense = []
    if args.dense_models == "all":
        from scripts.build_index import ALL_MODELS
        d = config["retrieval"]["dense"]
        for name in ALL_MODELS:
            if name != d["embedding_model"] and (eng.index_dir / model_slug(name) / "ids.npy").exists():
                extra_dense.append((name, DenseIndex(eng.index_dir / model_slug(name), Encoder(name, d["batch_size"]), "flat")))
    queries = [("custom", q) for q in args.query] if args.query else EXAMPLES
    lines = ["# P3 retriever comparison", "", "Top results per strategy (doc · heading · first words). Development examples only, not evaluation queries.", ""]
    for label, q in queries:
        lines += [f"## [{label}] {q}", ""]
        _, rinfo = eng.search(q, "router", args.k)
        r = rinfo.get("router", {})
        lines.append(f"Router: **{r.get('intent')}**, weights {r.get('weights')}; why: {'; '.join(r.get('features', []))}")
        g = rinfo.get("graph", {})
        if g.get("paths"):
            lines.append(f"Graph paths: {', '.join(g['paths'][:6])}")
        if r.get("focus_trials"):
            lines.append(f"Focus trials (per-trial BM25 lists): {r['focus_trials']}")
        if r.get("coverage"):
            lines.append(f"Coverage guarantee: one chunk per trial -> {sorted(set(r['coverage'].values()))}")
        lines.append("")
        for s in STRATEGIES:
            res, info = eng.search(q, s, args.k)
            extra = f" (expansion: {', '.join(info['expansion_terms'][:8])})" if info.get("expansion_terms") and s == "bm25_expanded" else ""
            lines.append(f"**{s}**{extra} · {info['seconds']}s")
            for x in res:
                lines.append(f"  {x.rank}. `{x.doc_id}` · {x.heading[:60]} · \"{' '.join(x.text.split()[:16])}...\"")
            lines.append("")
        for name, idx in extra_dense:
            lines.append(f"**dense [{name.split('/')[-1]}]**")
            for x in eng._results(idx.search(q, args.k), args.k):
                lines.append(f"  {x.rank}. `{x.doc_id}` · {x.heading[:60]} · \"{' '.join(x.text.split()[:16])}...\"")
            lines.append("")
    out = resolve_path(config, "results_dir") / "p3_retrieval"
    out.mkdir(parents=True, exist_ok=True)
    (out / "examples.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
