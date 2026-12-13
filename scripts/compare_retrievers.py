"""P3 demo: the same queries through every retrieval strategy, side by side.

    python -m scripts.compare_retrievers                       # the built-in example queries
    python -m scripts.compare_retrievers --query "your question"

These example queries are for development/demonstration ONLY. They must not be copied into the
evaluation set (eval/queries.jsonl), which is written separately in P5.
Output: results/p3_retrieval/examples.md
"""
from __future__ import annotations

import argparse
import sys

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
    args = ap.parse_args()
    config = load_config()
    setup_logging(config)
    eng = RetrievalEngine(config)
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
        lines.append("")
        for s in STRATEGIES:
            res, info = eng.search(q, s, args.k)
            extra = f" (expansion: {', '.join(info['expansion_terms'][:8])})" if info.get("expansion_terms") and s == "bm25_expanded" else ""
            lines.append(f"**{s}**{extra} · {info['seconds']}s")
            for x in res:
                lines.append(f"  {x.rank}. `{x.doc_id}` · {x.heading[:60]} · \"{' '.join(x.text.split()[:16])}...\"")
            lines.append("")
    out = resolve_path(config, "results_dir") / "p3_retrieval"
    out.mkdir(parents=True, exist_ok=True)
    (out / "examples.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
