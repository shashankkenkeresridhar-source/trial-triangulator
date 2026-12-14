"""P9: evaluation and resource-constrained optimisation (brief 4G + section 5).

Every configuration choice is made on the DEV split; the TEST split is only reported (never used to choose).

  python -m scripts.run_experiments retrieval     # strategies, router ablations, embedding models, depth, latency
  python -m scripts.run_experiments indexing      # exact (FAISS flat) vs approximate (HNSW) per embedding model
  python -m scripts.run_experiments chunks        # chunk size {128, 256, 512} words: BM25 + dense recall, index size
  python -m scripts.run_experiments decomposition # 4D ablation: single retrieval vs decomposed plan, per-trial coverage
  python -m scripts.run_experiments generation    # model size x context length (dev grid), final config on test
  python -m scripts.run_experiments all

Relevance: a chunk is relevant for an item if it contains one of the item's evidence snippets (normalised text),
or is a duplicate of / duplicated by such a chunk. Items whose expected behaviour is `abstain` (no evidence) are
excluded from retrieval metrics and scored on abstention instead. Each item lists 1-2 snippets, so other chunks may
also answer it: all recall numbers are LOWER bounds.
Outputs: results/p9/<experiment>.json and results/p9/report_<experiment>.md
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import random
import re
import sqlite3
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from eval.build_eval import norm  # noqa: E402
from src.utils.config import load_config, resolve_path  # noqa: E402

KS = [1, 3, 5, 10, 20]
OUT = None


def load_items(split: str) -> list[dict]:
    p = REPO / "eval" / ("queries.jsonl" if split == "test" else "dev_queries.jsonl")
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]


def relevant_sets(conn, item: dict) -> list[set[int]]:
    """One set of relevant chunk ids per evidence snippet (incl. duplicates of those chunks)."""
    out = []
    for ev in item["evidence"]:
        n = norm(ev["snippet"])
        hits = {cid for cid, t in conn.execute("SELECT chunk_id, text FROM chunks WHERE doc_id=?", (ev["doc_id"],))
                if n in norm(t)}
        extra = set()
        for cid in hits:
            r = conn.execute("SELECT duplicate_of FROM chunks WHERE chunk_id=?", (cid,)).fetchone()
            if r and r[0]:
                extra.add(r[0])
            extra |= {x for (x,) in conn.execute("SELECT chunk_id FROM chunks WHERE duplicate_of=?", (cid,))}
        if hits:
            out.append(hits | extra)
    return out


def bootstrap(values: list[float], n: int = 1000, seed: int = 7) -> tuple[float, float]:
    if not values:
        return (float("nan"), float("nan"))
    rng = random.Random(seed)
    means = sorted(statistics.fmean(rng.choices(values, k=len(values))) for _ in range(n))
    return (round(means[int(0.025 * n)], 3), round(means[int(0.975 * n) - 1], 3))


def score_ranking(ranked: list[int], rels: list[set[int]]) -> dict:
    allrel = set().union(*rels) if rels else set()
    first = next((i + 1 for i, c in enumerate(ranked) if c in allrel), None)
    out = {"rr": 1 / first if first else 0.0}
    for k in KS:
        top = set(ranked[:k])
        out[f"hit@{k}"] = 1.0 if top & allrel else 0.0
        out[f"evid@{k}"] = sum(1 for r in rels if top & r) / len(rels) if rels else 0.0
    return out


def summarise(rows: list[dict]) -> dict:
    s = {m: round(statistics.fmean(r[m] for r in rows), 3) for m in rows[0] if m not in ("id", "type", "ms")}
    s["mrr_ci95"] = bootstrap([r["rr"] for r in rows])
    s["hit@5_ci95"] = bootstrap([r["hit@5"] for r in rows])
    s["ms_median"] = round(statistics.median(r["ms"] for r in rows), 1)
    s["n"] = len(rows)
    return s


def write(name: str, data: dict, md: list[str]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(data, indent=1, default=str), encoding="utf-8")
    (OUT / f"report_{name}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


def md_table(header: list[str], rows: list[list]) -> list[str]:
    return ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]


# ------------------------------------------------------------------------------------------------ retrieval
def exp_retrieval(config: dict) -> None:
    from src.retrieval.dense import DenseIndex, Encoder, model_slug
    from src.retrieval.engine import RetrievalEngine
    has_dense = importlib.util.find_spec("sentence_transformers") is not None
    eng = RetrievalEngine(config, load_dense=has_dense)
    rcfg = config["retrieval"]["router"]
    variants = [("bm25", "bm25", {}), ("bm25 + synonym expansion", "bm25_expanded", {}), ("graph", "graph", {})]
    if eng.dense:
        variants.append((f"dense ({config['retrieval']['dense']['embedding_model'].split('/')[-1]})", "dense", {}))
    variants += [("hybrid RRF (fixed weights)", "hybrid", {}), ("router (full system)", "router", {}),
                 ("router - per-trial lists", "router", {"trial_filter_weight": 0.0}),
                 ("router - frame list", "router", {"frame_weight": 0.0}),
                 ("router - dense", "router", {"_no_dense": True})]
    results, md = {}, ["# P9 retrieval (lower-bound recall: 1-2 labelled snippets per item)", ""]
    for split in ("dev", "test"):
        items = [it for it in load_items(split) if it["expected_behaviour"] != "abstain" and it["evidence"]]
        rels = {it["id"]: relevant_sets(eng.conn, it) for it in items}
        items = [it for it in items if rels[it["id"]]]
        results[split] = {}
        for name, strat, override in variants:
            saved, saved_dense = dict(rcfg), eng.dense
            rcfg.update({k: v for k, v in override.items() if not k.startswith("_")})
            if override.get("_no_dense"):
                eng.dense = None
            rows = []
            for it in items:
                t0 = time.perf_counter()
                res, _ = eng.search(it["query"], strat, max(KS))
                ms = (time.perf_counter() - t0) * 1000
                rows.append({"id": it["id"], "type": it["type"], "ms": ms, **score_ranking([r.chunk_id for r in res], rels[it["id"]])})
            rcfg.clear(); rcfg.update(saved); eng.dense = saved_dense
            by_type = defaultdict(list)
            for r in rows:
                by_type[r["type"]].append(r["hit@5"])
            results[split][name] = {"summary": summarise(rows), "hit@5_by_type": {t: round(statistics.fmean(v), 3) for t, v in by_type.items()},
                                    "per_item": rows}
        md += [f"## {split} split ({len(items)} items)", ""]
        md += md_table(["strategy", "hit@1", "hit@3", "hit@5", "hit@10", "evidence recall@5", "MRR", "MRR 95% CI", "hit@5 95% CI", "median ms"],
                       [[n, r["summary"]["hit@1"], r["summary"]["hit@3"], r["summary"]["hit@5"], r["summary"]["hit@10"], r["summary"]["evid@5"],
                         r["summary"]["rr"], r["summary"]["mrr_ci95"], r["summary"]["hit@5_ci95"], r["summary"]["ms_median"]]
                        for n, r in results[split].items()])
        types = sorted({t for r in results[split].values() for t in r["hit@5_by_type"]})
        md += ["", f"hit@5 by query type ({split}):", ""] + md_table(
            ["strategy"] + types, [[n] + [r["hit@5_by_type"].get(t, "–") for t in types] for n, r in results[split].items()])
        md.append("")
    # retrieval depth: router recall vs k (test) -> the k used for generation
    rr = results["test"]["router (full system)"]["summary"]
    md += ["## Retrieval depth (router, test)", ""] + md_table(["k"] + [str(k) for k in KS],
                                                                  [["hit@k"] + [rr[f"hit@{k}"] for k in KS], ["evidence recall@k"] + [rr[f"evid@{k}"] for k in KS]])
    # embedding models (dense only), if their indexes were built
    if has_dense:
        from scripts.build_index import ALL_MODELS
        emb = {}
        for mname in ALL_MODELS:
            d = eng.index_dir / model_slug(mname)
            if not (d / "ids.npy").exists():
                continue
            enc = Encoder(mname, config["retrieval"]["dense"]["batch_size"])
            idx = DenseIndex(d, enc, "flat")
            for split in ("dev", "test"):
                items = [it for it in load_items(split) if it["expected_behaviour"] != "abstain" and it["evidence"]]
                rows = []
                for it in items:
                    rel = relevant_sets(eng.conn, it)
                    if not rel:
                        continue
                    t0 = time.perf_counter()
                    ranked = [c for c, _ in idx.search(it["query"], max(KS))]
                    rows.append({"id": it["id"], "type": it["type"], "ms": (time.perf_counter() - t0) * 1000, **score_ranking(ranked, rel)})
                info = json.loads((d / "info.json").read_text()) if (d / "info.json").exists() else {}
                emb.setdefault(mname, {})[split] = summarise(rows) | {"dim": enc.dim, "params": sum(p.numel() for p in enc.model.parameters()),
                                                                      "index_mb": round((d / "embeddings.npy").stat().st_size / 1e6, 2), "n": info.get("n")}
        results["embedding_models"] = emb
        md += ["", "## Embedding model choice (dense retrieval alone; choice made on dev)", ""] + md_table(
            ["model", "params (M)", "dim", "index MB", "dev hit@5", "dev MRR", "test hit@5", "test MRR", "test hit@5 95% CI", "median ms/query"],
            [[m.split("/")[-1], round(v["test"]["params"] / 1e6, 1), v["test"]["dim"], v["test"]["index_mb"], v["dev"]["hit@5"], v["dev"]["rr"],
              v["test"]["hit@5"], v["test"]["rr"], v["test"]["hit@5_ci95"], v["test"]["ms_median"]] for m, v in emb.items()])
    write("retrieval", results, md)


# ------------------------------------------------------------------------------------------------ indexing
def exp_indexing(config: dict) -> None:
    import faiss
    import numpy as np

    from scripts.build_index import ALL_MODELS
    from src.retrieval.dense import Encoder, make_index, model_slug
    idir = resolve_path(config, "index_dir")
    items = [it for it in load_items("test") if it["expected_behaviour"] != "abstain"]
    out, rows = {}, []
    for mname in ALL_MODELS:
        d = idir / model_slug(mname)
        if not (d / "ids.npy").exists():
            continue
        emb, ids = np.load(d / "embeddings.npy"), np.load(d / "ids.npy")
        enc = Encoder(mname, config["retrieval"]["dense"]["batch_size"])
        q = enc.encode([it["query"] for it in items], is_query=True)
        res = {}
        for kind, m, ef in (("flat", 32, 64), ("hnsw", 16, 16), ("hnsw", 32, 64), ("hnsw", 32, 128)):
            t0 = time.perf_counter()
            idx = make_index(emb.shape[1], kind, m, ef)
            idx.add_with_ids(emb, ids)
            build = time.perf_counter() - t0
            t0 = time.perf_counter()
            for _ in range(20):                                   # repeat: the corpus is small, single runs are noise
                _, got = idx.search(q, 10)
            per_q = (time.perf_counter() - t0) * 1000 / (20 * len(items))
            res[f"{kind} M={m} ef={ef}" if kind == "hnsw" else "flat (exact)"] = {"ids": got, "build_s": build, "ms_per_query": per_q}
        exact = res["flat (exact)"]["ids"]
        for name, r in res.items():
            overlap = statistics.fmean(len(set(r["ids"][i]) & set(exact[i])) / 10 for i in range(len(items)))
            rows.append([mname.split("/")[-1], name, round(overlap, 3), round(r["build_s"] * 1000, 1), round(r["ms_per_query"], 4)])
            out.setdefault(mname, {})[name] = {"recall@10_vs_exact": overlap, "build_ms": r["build_s"] * 1000, "ms_per_query": r["ms_per_query"]}
        out[mname]["n_vectors"] = int(len(ids))
        out[mname]["faiss_threads"] = faiss.omp_get_max_threads()
    md = ["# P9 exact vs approximate indexing (test queries; search repeated 20x)", "",
          "recall@10 vs exact = share of the exact top-10 that the index returns. With ~1000 vectors exact search is already "
          "sub-millisecond, so HNSW can only lose recall here; it would pay off at millions of chunks.", ""]
    md += md_table(["model", "index", "recall@10 vs exact", "build ms", "ms/query"], rows)
    write("indexing", out, md)


# ------------------------------------------------------------------------------------------------ chunk size
def exp_chunks(config: dict) -> None:
    from src.ingest.backmatter import is_backmatter
    from src.ingest.chunking import build_full_text, chunk_document
    from src.ingest.loaders import load_any, load_jats, load_pdf, load_registry
    from src.retrieval.bm25 import BM25
    from src.retrieval.text import tokenize
    conn = sqlite3.connect(resolve_path(config, "sqlite_db"))
    docs = conn.execute("SELECT doc_id, source_type, local_path FROM documents").fetchall()
    parsed = {}
    for doc_id, stype, path in docs:
        p = REPO / path
        if not p.exists():
            continue
        if stype == "registry":
            parsed[doc_id] = load_registry(p, doc_id)
        elif stype == "publication":
            parsed[doc_id] = load_jats(p, doc_id)
        elif stype == "regulatory_review":
            parsed[doc_id] = load_pdf(p, doc_id, "regulatory_review", config["ingest"].get("pdf_min_quality", 0.35))
        else:
            parsed[doc_id] = load_any(p, doc_id, stype)
    has_dense = importlib.util.find_spec("sentence_transformers") is not None
    enc = None
    if has_dense:
        from src.retrieval.dense import Encoder
        enc = Encoder(config["retrieval"]["dense"]["embedding_model"], config["retrieval"]["dense"]["batch_size"])
    out, rows = {}, []
    overlap_share = config["ingest"]["chunk_overlap_tokens"] / config["ingest"]["chunk_size_tokens"]
    for size in (128, 256, 512):
        chunks = []                                         # (doc_id, text)
        for doc_id, doc in parsed.items():
            full, spans = build_full_text(doc)
            for c in chunk_document(full, spans, size, max(1, int(size * overlap_share))):
                if not is_backmatter(c.heading, c.text):
                    chunks.append((doc_id, f"{c.heading}\n{c.text}"))
        bm = BM25(config["retrieval"]["bm25"]["k1"], config["retrieval"]["bm25"]["b"])
        bm.add_many([(i, t) for i, (_, t) in enumerate(chunks)])
        vecs = enc.encode([t for _, t in chunks]) if enc else None
        res = {}
        for split in ("dev", "test"):
            items = [it for it in load_items(split) if it["expected_behaviour"] != "abstain" and it["evidence"]]
            per = {"bm25": [], "dense": []}
            for it in items:
                rel = [{i for i, (d, t) in enumerate(chunks) if d == ev["doc_id"] and norm(ev["snippet"]) in norm(t)} for ev in it["evidence"]]
                rel = [r for r in rel if r]
                if not rel:
                    per["bm25"].append(score_ranking([], [set()]) | {"lost": 1})
                    continue
                ranked = [c for c, _ in bm.search([(t, 1.0) for t in tokenize(it["query"])], 20)]
                per["bm25"].append(score_ranking(ranked, rel) | {"lost": 0})
                if enc is not None:
                    import numpy as np
                    qv = enc.encode([it["query"]], is_query=True)[0]
                    ranked = list(np.argsort(-(vecs @ qv))[:20])
                    per["dense"].append(score_ranking(ranked, rel) | {"lost": 0})
            res[split] = {k: {m: round(statistics.fmean(r[m] for r in v), 3) for m in ("hit@5", "rr", "evid@5", "lost")}
                          for k, v in per.items() if v}
        out[size] = {"n_chunks": len(chunks), "mean_words": round(statistics.fmean(len(t.split()) for _, t in chunks), 1), **res}
        rows.append([size, len(chunks), out[size]["mean_words"], res["dev"]["bm25"]["hit@5"], res["dev"].get("dense", {}).get("hit@5", "–"),
                     res["test"]["bm25"]["hit@5"], res["test"].get("dense", {}).get("hit@5", "–"), res["test"]["bm25"]["lost"]])
    md = ["# P9 chunk size (words; overlap kept at the same share; back-matter removed; plain BM25 and dense, no router)", "",
          "'snippet split' = share of test items whose evidence snippet no longer fits inside one chunk (cut by a boundary). "
          "The chunk size is chosen on DEV.", ""]
    md += md_table(["chunk words", "chunks", "mean words", "dev BM25 hit@5", "dev dense hit@5", "test BM25 hit@5", "test dense hit@5", "test snippet split"], rows)
    write("chunks", out, md)


# ------------------------------------------------------------------------------------------------ decomposition
def exp_decomposition(config: dict) -> None:
    from src.retrieval.engine import RetrievalEngine
    from src.triangulate.planner import execute, plan
    eng = RetrievalEngine(config, load_dense=importlib.util.find_spec("sentence_transformers") is not None)
    rows, out = [], {}
    for split in ("dev", "test"):
        res = []
        for it in load_items(split):
            if it["expected_behaviour"] == "abstain":
                continue
            p = plan(eng, it["query"])
            if len(p["trials"]) < 2:
                continue
            p = execute(eng, p, config["retrieval"]["top_k"])
            cov = p["coverage"]
            res.append({"id": it["id"], "trials": len(cov["trials"]), "single": len(cov["single"]), "decomposed": len(cov["decomposed"])})
        if res:
            s = {"items": len(res), "trials": sum(r["trials"] for r in res),
                 "single_cov": round(sum(r["single"] for r in res) / sum(r["trials"] for r in res), 3),
                 "decomposed_cov": round(sum(r["decomposed"] for r in res) / sum(r["trials"] for r in res), 3),
                 "items_improved": sum(r["decomposed"] > r["single"] for r in res), "per_item": res}
            out[split] = s
            rows.append([split, s["items"], s["trials"], s["single_cov"], s["decomposed_cov"], s["items_improved"]])
    md = ["# P9 ablation: multi-step retrieval (4D)", "", "## Retrieval coverage", "", "Queries that name >= 2 trials. Coverage = share of "
          "the named trials with at least one retrieved chunk about that trial in the top-k (k from config).", ""]
    md += md_table(["split", "queries", "trials named", "coverage: one retrieval", "coverage: decomposed plan", "queries improved"], rows)
    md += answer_dependence(eng, config, out)
    write("decomposition", out, md)


def answer_dependence(eng, config: dict, out: dict) -> list[str]:
    """4D: does the FINAL ANSWER depend on the combined evidence? The same multi-trial questions are answered under
    three conditions, with the deterministic template generator (no LLM in the comparison):
      full            decomposed plan (one retrieval per trial) + structured lookup of the asked outcome + retries
      one retrieval   no decomposition, no structured lookup, no retries: one router retrieval, top-k
      one passage     as 'one retrieval' but only the top-1 passage
    Score = share of the named trials that have at least one SUPPORTED factual sentence in the verified answer."""
    from src.app import backend as B
    k = config["retrieval"]["top_k"]
    pcfg = config.setdefault("planner", {})
    vcfg = config.setdefault("verification", {})
    saved = (dict(pcfg), vcfg.get("max_retries", 2))
    conds = [("full (decomposed + lookup)", True, True, 2, k), ("one retrieval", False, False, 0, k), ("one passage (top-1)", False, False, 0, 1)]
    md = ["", "## Does the final answer depend on the combined evidence? (answer level, template generator)", "",
          "Score per query = named trials with >= 1 supported factual sentence in the VERIFIED answer / named trials.", ""]
    rows = []
    for split in ("dev", "test"):
        items = [it for it in load_items(split) if it["expected_behaviour"] != "abstain"]
        for name, dec, look, retries, kk in conds:
            pcfg.update({"decompose": dec, "structured_lookup": look})
            vcfg["max_retries"] = retries
            per = []
            for it in items:
                a = B.answer(eng, it["query"], kk, generator="template")
                named = a["investigation"]["plan"]["trials"]
                if len(named) < 2:
                    continue
                covered = set()
                for c in a["claims"]:
                    if c["supported"] == "yes" and c["type"] in ("factual", "qualitative"):
                        found = set(re.findall(r"NCT\d{8}", c["claim"])) | {e.canonical for e in eng.tagger.tag(c["claim"]) if e.label == "TRIAL"}
                        covered |= found & set(named)
                ok = answer_correct(it, a)
                per.append({"id": it["id"], "named": len(named), "covered": len(covered), "decision": a["decision"],
                            "value_correct": ok["correct"] if ok["kind"] == "value" else None})
            if not per:
                continue
            cov = sum(r["covered"] for r in per) / sum(r["named"] for r in per)
            full = sum(r["covered"] == r["named"] for r in per)
            vals = [r["value_correct"] for r in per if r["value_correct"] is not None]
            out.setdefault("answer_level", {}).setdefault(split, {})[name] = {"per_item": per, "trial_coverage": round(cov, 3),
                                                                             "all_trials_answered": full, "n": len(per)}
            rows.append([split, name, len(per), round(cov, 3), f"{full}/{len(per)}", round(statistics.fmean(vals), 3) if vals else "–",
                         sum(r["decision"] == "abstain" for r in per)])
    pcfg.clear(); pcfg.update(saved[0]); vcfg["max_retries"] = saved[1]
    md += md_table(["split", "condition", "queries", "named trials covered in the answer", "queries with every trial answered",
                    "value accuracy", "abstained"], rows)
    md += ["", "If 'one passage' and 'one retrieval' cover fewer named trials than 'full', the answer depends on evidence combined "
               "from several retrieval operations (brief 4D)."]
    return md


# ------------------------------------------------------------------------------------------------ generation
def answer_correct(item: dict, ans: dict) -> dict:
    """Answer quality from the reference: abstain items must abstain; items with reference values must state the
    (first) reference value in the SHOWN (verified) answer; other items: answered = not abstained (manual check)."""
    from src.verification.verifier import _numbers
    abst = ans["decision"] == "abstain"
    if item["expected_behaviour"] == "abstain":
        return {"correct": 1.0 if abst else 0.0, "kind": "abstain"}
    if abst:
        return {"correct": 0.0, "kind": "value" if item["reference_values"] else "open"}
    if item["reference_values"]:
        nums = _numbers(ans["answer"])
        vals = [v["value"] for v in item["reference_values"] if v.get("value") is not None]
        hit = [any(abs(x - v) < 0.0051 for x in nums) for v in vals]
        return {"correct": 1.0 if hit and hit[0] else 0.0, "value_recall": sum(hit) / len(hit) if hit else 0.0, "kind": "value"}
    return {"correct": None, "kind": "open"}


def run_generation(eng, items, gen, k, passages, chars) -> dict:
    from src.app import backend as B
    rows = []
    for it in items:
        t0 = time.perf_counter()
        a = B.answer(eng, it["query"], k, generator=gen, max_passages=passages, context_chars=chars)
        wall = time.perf_counter() - t0
        g = a["generation"]
        n_claims = len([c for c in a["claims"] if c["type"] in ("factual", "qualitative")])
        n_bad = len([c for c in a["claims"] if c["supported"] == "NO"])
        rows.append({"id": it["id"], "decision": a["decision"], **answer_correct(it, a), "gen_s": g["latency_s"], "cached": g["cached"],
                     "prompt_tokens": g["prompt_tokens"], "output_tokens": g["output_tokens"], "wall_s": wall,
                     "claims": n_claims, "unsupported": n_bad, "rounds": len(a["rounds"])})
    val = [r for r in rows if r["kind"] == "value"]
    ab = [r for r in rows if r["kind"] == "abstain"]
    fresh = [r for r in rows if not r["cached"] and r["output_tokens"]]
    claims = sum(r["claims"] for r in rows)
    return {"rows": rows, "value_accuracy": round(statistics.fmean(r["correct"] for r in val), 3) if val else None,
            "value_acc_ci95": bootstrap([r["correct"] for r in val]),
            "abstain_correct": round(statistics.fmean(r["correct"] for r in ab), 3) if ab else None,
            "answered_open": round(statistics.fmean(r["decision"] != "abstain" for r in rows if r["kind"] == "open"), 3)
            if any(r["kind"] == "open" for r in rows) else None,
            "abstain_rate": round(statistics.fmean(r["decision"] == "abstain" for r in rows), 3),
            "unsupported_claim_rate": round(sum(r["unsupported"] for r in rows) / claims, 3) if claims else None,
            "median_gen_s": round(statistics.median(r["gen_s"] for r in rows), 3),
            "median_prompt_tokens": statistics.median(r["prompt_tokens"] for r in rows if r["prompt_tokens"]) if any(r["prompt_tokens"] for r in rows) else None,
            "tokens_per_s": round(sum(r["output_tokens"] for r in fresh) / sum(r["gen_s"] for r in fresh), 1) if fresh else None,
            "median_wall_s": round(statistics.median(r["wall_s"] for r in rows), 3), "n": len(rows)}


def exp_generation(config: dict, models: list[str]) -> None:
    from src.retrieval.engine import RetrievalEngine
    eng = RetrievalEngine(config, load_dense=importlib.util.find_spec("sentence_transformers") is not None)
    k = config["retrieval"]["top_k"]
    dev, test = load_items("dev"), load_items("test")
    out, md = {"context_grid_dev": {}, "models_dev": {}, "models_test": {}}, ["# P9 generation: model size, context length, latency", ""]
    # 1) context length grid on DEV with the middle model
    mid = next((m for m in models if "1.5B" in m), models[0])
    grid_rows = []
    for passages in (1, 3, 6):
        for chars in (300, 600, 1200):
            r = run_generation(eng, dev, f"hf:{mid}", k, passages, chars)
            out["context_grid_dev"][f"{passages}x{chars}"] = {kk: v for kk, v in r.items() if kk != "rows"}
            grid_rows.append([passages, chars, r["median_prompt_tokens"], r["value_accuracy"], r["answered_open"], r["abstain_rate"],
                              r["unsupported_claim_rate"], r["median_gen_s"]])
    best = max(out["context_grid_dev"].items(), key=lambda kv: ((kv[1]["value_accuracy"] or 0) + (kv[1]["answered_open"] or 0),
                                                                -(kv[1]["unsupported_claim_rate"] or 0), -(kv[1]["median_gen_s"] or 0)))[0]
    bp, bc = (int(x) for x in best.split("x"))
    md += [f"## Context length (dev, {mid.split('/')[-1]}): passages x characters per source", ""]
    md += md_table(["passages", "chars/source", "median prompt tokens", "value accuracy", "open questions answered", "abstain rate",
                    "unsupported claim rate", "median generation s"], grid_rows)
    md += ["", f"Chosen on dev: **{bp} passages x {bc} characters** (best accuracy + answered; ties -> fewer unsupported claims, then faster).", ""]
    # 2) model size: template + each model, chosen context, dev then test
    gens = ["template"] + [f"hf:{m}" for m in models]
    for split, items, key in (("dev", dev, "models_dev"), ("test", test, "models_test")):
        rows = []
        for g in gens:
            r = run_generation(eng, items, g, k, bp, bc)
            out[key][g] = r
            params = "–"
            if g.startswith("hf:"):
                from src.llm.generate import HFGenerator
                try:
                    params = round(sum(p.numel() for p in HFGenerator(g[3:])._load()[1].parameters()) / 1e9, 2)
                except Exception:  # noqa: BLE001
                    params = "?"
            rows.append([g.replace("hf:Qwen/", ""), params, r["value_accuracy"], r["value_acc_ci95"], r["abstain_correct"], r["answered_open"],
                         r["abstain_rate"], r["unsupported_claim_rate"], r["median_gen_s"], r["tokens_per_s"], r["median_wall_s"]])
        md += [f"## Generator / model size ({split}, {bp} passages x {bc} chars)", ""]
        md += md_table(["generator", "params (B)", "value accuracy", "95% CI", "abstains when it should", "open answered", "abstain rate",
                        "unsupported claims (raw output)", "median gen s", "tokens/s", "median end-to-end s"], rows)
        md.append("")
    out["chosen_context"] = {"passages": bp, "chars": bc}
    md += ["value accuracy = the first reference value appears in the VERIFIED answer (unsupported sentences removed). "
           "Open questions (no reference value) are only counted as answered / abstained: their content needs a manual check. "
           "Latency of cached answers is the latency of the original run (GPU unless stated)."]
    write("generation", out, md)


def main() -> int:
    global OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("experiment", choices=["retrieval", "indexing", "chunks", "decomposition", "generation", "all"])
    ap.add_argument("--models", nargs="+", default=None)
    a = ap.parse_args()
    config = load_config()
    OUT = resolve_path(config, "results_dir") / "p9"
    models = a.models or config["llm"]["models"]
    todo = ["retrieval", "indexing", "chunks", "decomposition", "generation"] if a.experiment == "all" else [a.experiment]
    for e in todo:
        print(f"\n===== {e} =====")
        {"retrieval": exp_retrieval, "indexing": exp_indexing, "chunks": exp_chunks, "decomposition": exp_decomposition}.get(
            e, lambda c: exp_generation(c, models))(config)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
