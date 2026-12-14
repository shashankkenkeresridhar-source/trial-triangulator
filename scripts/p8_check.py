"""P8 check on DEVELOPMENT queries only: generate + verify + retry/abstain, for each generator given.

  python -m scripts.p8_check                                    # template only (fast)
  python -m scripts.p8_check --generators template hf:Qwen/Qwen2.5-0.5B-Instruct
Writes results/p8_answers/dev_answers.md (answer shown, decision, every claim with its checks) and caches model output.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from src.app import backend as B  # noqa: E402
from src.retrieval.engine import RetrievalEngine  # noqa: E402
from src.utils.config import load_config, resolve_path  # noqa: E402
from src.utils.logging_setup import setup_logging  # noqa: E402

EXTRA = ["the DELIVER hazard ratio one", "which trials used a win ratio"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--generators", nargs="+", default=["template"])
    a = ap.parse_args()
    config = load_config()
    setup_logging(config)
    eng = RetrievalEngine(config, load_dense=importlib.util.find_spec("sentence_transformers") is not None)
    dev = [json.loads(x) for x in (REPO / "eval" / "dev_queries.jsonl").read_text(encoding="utf-8").splitlines()]
    L = ["# P8 check on development queries", ""]
    for q, meta in [(d["query"], f"{d['id']} · expected `{d['expected_behaviour']}`") for d in dev] + [(q, "app query") for q in EXTRA]:
        L += [f"## {q}", f"*{meta}*", ""]
        for g in a.generators:
            r = B.answer(eng, q, config["retrieval"]["top_k"], generator=g)
            gen = r["generation"]
            L += [f"**{g}** · decision **{r['decision']}** · support {r['support_rate'] if r['support_rate'] is None else round(r['support_rate'], 2)} · "
                  f"rounds {[(x['k'], x['supported'], x['gaps']) for x in r['rounds']]} · {gen['latency_s']:.2f} s"
                  f"{' (cached)' if gen['cached'] else ''} · prompt tokens {gen['prompt_tokens']} · output tokens {gen['output_tokens']}", "",
                  f"> {r['answer']}", ""]
            L += [f"- {'OK ' if c['supported'] == 'yes' else 'NO '} [{c['type']}] {c['claim'][:170]}"
                  + (f"  ← {c['why not']}" if c['why not'] else "") for c in r["claims"]]
            L.append("")
    out = resolve_path(config, "results_dir") / "p8_answers" / "dev_answers.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
