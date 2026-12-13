"""P3: build / update the retrieval indexes from the SQLite chunks (incremental).

    python -m scripts.build_index                      # add new chunks (indexed=0) to BM25 + the default dense model
    python -m scripts.build_index --models all         # also embed with every model of the 4G experiment
    python -m scripts.build_index --rebuild            # from scratch

Writes data/processed/index/ (gitignored) and results/p3_retrieval/index_build.json (timings, memory, hardware).
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from datetime import datetime

import psutil

from src.retrieval.bm25 import BM25
from src.retrieval.dense import DenseIndex, Encoder, model_slug
from src.retrieval.engine import RetrievalEngine
from src.utils.config import config_hash, load_config, resolve_path
from src.utils.logging_setup import get_logger, setup_logging

logger = get_logger("build_index")
ALL_MODELS = ["sentence-transformers/all-MiniLM-L6-v2", "BAAI/bge-small-en-v1.5", "NeuML/pubmedbert-base-embeddings"]


def rss_mb() -> float:
    return psutil.Process().memory_info().rss / 1024 ** 2


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--models", default="default", help="'default' or 'all'")
    args = ap.parse_args()
    config = load_config()
    setup_logging(config)
    index_dir = resolve_path(config, "index_dir")
    if args.rebuild and index_dir.exists():
        shutil.rmtree(index_dir)
    index_dir.mkdir(parents=True, exist_ok=True)

    eng = RetrievalEngine(config, load_dense=False)
    if args.rebuild:
        eng.conn.execute("UPDATE chunks SET indexed=0")
        eng.bm25 = BM25(config["retrieval"]["bm25"]["k1"], config["retrieval"]["bm25"]["b"])
    chunks = eng.searchable_chunks()
    new = [(c, t) for c, t in chunks if c not in eng.bm25.doc_len]
    report = {"run": datetime.now().isoformat(timespec="seconds"), "config_hash": config_hash(config),
              "searchable_chunks": len(chunks), "new_chunks_this_run": len(new), "models": {}}

    t0 = time.perf_counter()
    eng.bm25.add_many(new)
    eng.bm25.save(index_dir / "bm25.pkl")
    report["bm25"] = {"seconds": round(time.perf_counter() - t0, 3), "N": eng.bm25.N,
                      "vocabulary": len(eng.bm25.postings), "avgdl": round(eng.bm25.avgdl, 1)}
    logger.info("BM25: +%d chunks in %.2fs (N=%d, vocabulary=%d)", len(new), report["bm25"]["seconds"],
                eng.bm25.N, len(eng.bm25.postings))

    d = config["retrieval"]["dense"]
    models = ALL_MODELS if args.models == "all" else [d["embedding_model"]]
    for name in models:
        mem0 = rss_mb()
        t0 = time.perf_counter()
        enc = Encoder(name, d["batch_size"])
        load_s = time.perf_counter() - t0
        idx = DenseIndex(index_dir / model_slug(name), enc, "flat")
        res = idx.add([c for c, _ in chunks], [t for _, t in chunks])
        report["models"][name] = {"device": enc.device, "dim": enc.dim, "load_seconds": round(load_s, 2), **res,
                                  "chunks_per_second": round(res["added"] / res["encode_seconds"], 1) if res["encode_seconds"] else None,
                                  "rss_mb_increase": round(rss_mb() - mem0, 1)}
        logger.info("%s on %s: +%d chunks, %.1fs", name, enc.device, res["added"], res["encode_seconds"])
        del enc, idx

    eng.conn.executemany("UPDATE chunks SET indexed=1 WHERE chunk_id=?", [(c,) for c, _ in chunks])
    eng.conn.commit()
    hw = resolve_path(config, "results_dir") / "hardware.json"
    report["hardware"] = json.loads(hw.read_text()) if hw.exists() else None
    out = resolve_path(config, "results_dir") / "p3_retrieval"
    out.mkdir(parents=True, exist_ok=True)
    (out / "index_build.json").write_text(json.dumps(report, indent=2))
    print(json.dumps({k: v for k, v in report.items() if k != "hardware"}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
