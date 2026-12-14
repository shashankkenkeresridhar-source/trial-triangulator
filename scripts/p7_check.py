"""P7 check on DEV queries only (never test queries): plan, facts, conflicts, explained differences.

    python -m scripts.p7_check            -> prints and writes results/p7_triangulation/dev_check.md
"""
from __future__ import annotations

import json
import sys

from src.app import backend as B
from src.retrieval.engine import RetrievalEngine
from src.utils.config import REPO_ROOT, load_config, resolve_path
from src.utils.logging_setup import setup_logging

EXTRA = ["the DELIVER hazard ratio one", "which trials used a win ratio"]   # the two app queries from P4b/P4c


def main() -> int:
    config = load_config()
    setup_logging(config)
    import importlib.util
    eng = RetrievalEngine(config, load_dense=importlib.util.find_spec("sentence_transformers") is not None)
    dev = [json.loads(x) for x in (REPO_ROOT / "eval" / "dev_queries.jsonl").read_text(encoding="utf-8").splitlines()]
    L = ["# P7 check on development queries", ""]
    for q, meta in [(d["query"], f"{d['id']} · expected `{d['expected_behaviour']}`") for d in dev] + [(q, "app query") for q in EXTRA]:
        r = B.investigate(eng, q, config["retrieval"]["top_k"])
        pl = r["plan"]
        L += [f"## {q}", f"*{meta}* · intent **{pl['intent']}** ({pl['intent_source']}) · "
              f"{'decomposed: ' + str(len(pl['steps'])) + ' steps, coverage single ' + str(len(pl['coverage']['single'])) + ' / decomposed ' + str(len(pl['coverage']['decomposed'])) + ' of ' + str(len(pl['trials'])) if pl['decomposed'] else 'one step'}", ""]
        L += [f"- GRAPH {g['link']}" for g in r.get("graph_answer", [])[:6]]
        L += [f"- FACT {f['trial']} · {f['outcome id']} · {f['estimate']} · scope {f['scope']} · {f['extraction']} · corroborated by {f['corroborated by']}" for f in r["facts"][:8]]
        L += [f"- CONFLICT {c['category']}: {c['reason']} | {c['a']} vs {c['b']}" for c in r["conflicts"][:6]]
        L += [f"- EXPLAINED {c['category']}: {c['reason']} | {c['b']}" for c in r["explained"][:6]]
        L += [f"- MISSING {m[:160]}" for m in r["missing"]]
        L += [f"- INFERENCE {i[:160]}" for i in r["inferences"][:4]]
        L += [f"- PASSAGE {x['rank']} {x['doc_id']} · {(x.get('heading') or '')[:60]}" for x in r["passages"][:3]]
        L.append("")
    out = resolve_path(config, "results_dir") / "p7_triangulation" / "dev_check.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
