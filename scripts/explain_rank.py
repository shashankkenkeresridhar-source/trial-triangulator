"""Why is (or isn't) a chunk retrieved? Failure-analysis tool (used for P3c/P3d, reused in P9 / brief 4G).

    python -m scripts.explain_rank --query "EMPEROR-Preserved primary outcome hazard ratio" \
        --doc registry:NCT03057951 --heading "primary outcome"

For every chunk of --doc whose heading contains --heading, prints:
  * its rank in EVERY list the router fused (bm25, dense, graph, per-trial lists, frames) and in the final result
  * the BM25 term contributions (which query words matched, and how much each added)
  * the Evidence Frames stored on it, and the start of its text
Then the router's top-k, each with its source type, whether it carries a frame, and the start of its text, so
you can see if the top results actually contain the asked number.
Output: printed, and saved to results/p3_retrieval/explain_<slug>.md
"""
from __future__ import annotations

import argparse
import re
import sys

from src.retrieval.engine import RetrievalEngine
from src.utils.config import load_config, resolve_path
from src.utils.logging_setup import setup_logging

NUM_RE = re.compile(r"\b(HR|hazard ratio|OR|RR|difference)\b[^.;]{0,40}?\d+\.\d+", re.I)


def rank_of(ids: list[int], cid: int) -> str:
    return str(ids.index(cid) + 1) if cid in ids else "-"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--query", required=True)
    ap.add_argument("--doc", required=True, help="doc_id, e.g. registry:NCT03057951")
    ap.add_argument("--heading", default="", help="substring of the chunk heading (case-insensitive)")
    ap.add_argument("--k", type=int, default=5)
    args = ap.parse_args()
    config = load_config()
    setup_logging(config)
    out = explain(RetrievalEngine(config), args.query, args.doc, args.heading, args.k)
    slug = re.sub(r"[^a-z0-9]+", "_", args.query.lower())[:50].strip("_")
    path = resolve_path(config, "results_dir") / "p3_retrieval" / f"explain_{slug}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
    return 0


def explain(eng: RetrievalEngine, query: str, doc: str, heading_part: str, k: int) -> list[str]:
    class A:  # keep the body below readable
        pass
    args = A()
    args.query, args.doc, args.heading, args.k = query, doc, heading_part, k
    res, info = eng.search(args.query, "router", args.k)
    r = info.get("router", {})
    fused_ids = [c for c, _ in eng.last_fused]
    out = [f"# explain_rank: {args.query}", "",
           f"Router: **{r.get('intent')}**; weights {eng.last_weights}",
           f"Focus trials: {r.get('focus_trials')}; frame list size: {r.get('frame_list')}; coverage: {r.get('coverage')}", ""]
    terms, _ = eng.query_terms(args.query, expand=True)
    searchable = eng.searchable_ids()
    rows = eng.conn.execute("SELECT chunk_id, heading, text FROM chunks WHERE doc_id=? ORDER BY chunk_id", (args.doc,)).fetchall()
    targets = [x for x in rows if args.heading.lower() in (x[1] or "").lower()]
    out.append(f"## Target chunks: {args.doc} / heading contains '{args.heading}' ({len(targets)} found)")
    for cid, heading, text in targets:
        out += ["", f"### chunk {cid} · {heading[:90]}",
                f"- searchable: {cid in searchable}; final router rank: {rank_of(fused_ids, cid)} of {len(fused_ids)}",
                "- rank per list: " + ", ".join(f"{name} {rank_of(ids, cid)}" for name, ids in eng.last_rankings.items())]
        contrib = [x for x in eng.bm25.explain(terms, cid) if x["tf"]]
        out.append("- BM25 terms: " + (", ".join(f"{x['term']}(tf {x['tf']}, +{x['contribution']:.2f})" for x in contrib) or "none"))
        frames = eng.conn.execute("SELECT trial_id, outcome_canonical, outcome_type, statistic_type, value, ci_low, ci_high "
                                  "FROM frames WHERE chunk_id=?", (cid,)).fetchall()
        out.append(f"- frames on this chunk: {[tuple(f) for f in frames] or 'none'}")
        out.append(f"- text: \"{' '.join(text.split()[:60])}...\"")
        m = NUM_RE.search(text)
        out.append(f"- contains an effect estimate: {m.group(0) if m else 'no'}")
    out += ["", f"## Router top {args.k}"]
    for x in res:
        has_frame = eng.conn.execute("SELECT COUNT(*) FROM frames WHERE chunk_id=?", (x.chunk_id,)).fetchone()[0]
        m = NUM_RE.search(x.text)
        out.append(f"{x.rank}. chunk {x.chunk_id} `{x.doc_id}` · {x.heading[:70]} · frames {has_frame} · "
                   f"estimate: {m.group(0) if m else 'no'} · ranks {x.explain.get('ranks')}")
    return out


if __name__ == "__main__":
    sys.exit(main())
