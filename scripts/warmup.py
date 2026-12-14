"""Before a demo: download and load every model once, run one query end to end, and report what is available.

    python -m scripts.warmup              # all models, incl. Qwen 1.5B (~3 GB download the first time)
    python -m scripts.warmup --no-llm     # skip the LLM (the app then falls back to the template generator)

Prints one line per component (ok / missing) and the time of a full answer, so problems show up before the exam,
not during it.
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from src.utils.config import load_config, resolve_path  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-llm", action="store_true")
    a = ap.parse_args()
    config = load_config()
    ok = True
    db = resolve_path(config, "sqlite_db")
    print(f"database        {'ok' if db.exists() else 'MISSING (extract demo_data.tgz or run scripts.build_corpus_db)'}")
    ok &= db.exists()
    intent = REPO / "models" / "intent_distilbert" / "intent_meta.json"
    print(f"intent model    {'ok' if intent.exists() else 'missing -> rule router intent is used (train: scripts.train_intent)'}")
    from src.retrieval.engine import RetrievalEngine
    t0 = time.perf_counter()
    eng = RetrievalEngine(config, load_dense=importlib.util.find_spec("sentence_transformers") is not None)
    print(f"retrieval       ok ({'dense on' if eng.dense else 'dense OFF'}) {time.perf_counter() - t0:.1f} s")
    from src.app import backend as B
    t0 = time.perf_counter()
    nli = B.get_nli(eng)
    print(f"NLI model       {'ok' if nli else 'missing (sentence-transformers / download)'} {time.perf_counter() - t0:.1f} s")
    gen = "template" if a.no_llm else "hf:" + config["llm"]["generator"].split(":", 1)[1] \
        if config["llm"]["generator"].startswith("auto:") else config["llm"]["generator"]
    t0 = time.perf_counter()
    r = B.answer(eng, "does the drug help people whose heart still pumps normally", config["retrieval"]["top_k"], generator=gen)
    print(f"answer ({gen})  {r['decision']} via {r['generation']['generator']} in {time.perf_counter() - t0:.1f} s "
          f"(generation {r['generation']['latency_s']:.1f} s{', cached' if r['generation']['cached'] else ''})")
    print(f"  > {r['answer'][:200]}")
    print("READY" if ok else "NOT READY: see the lines above")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
