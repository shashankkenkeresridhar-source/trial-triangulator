"""Mark evaluation items as verified by the student (only after checking them against the original source).

    python -m eval.mark_verified --by "Your Name" T01 T02 T03
    python -m eval.mark_verified --by "Your Name" --unverify T07

The AI never runs this: verification is the student's independent check (CLAUDE.md rule 5).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--by", required=True)
    ap.add_argument("--unverify", action="store_true")
    a = ap.parse_args()
    wanted, seen = set(a.ids), set()
    for name in ("queries.jsonl", "dev_queries.jsonl"):
        path = REPO / "eval" / name
        rows = [json.loads(r) for r in path.read_text(encoding="utf-8").splitlines()]
        for r in rows:
            if r["id"] in wanted:
                r["verified"] = not a.unverify
                r["verified_by"] = None if a.unverify else a.by
                r["verified_on"] = None if a.unverify else date.today().isoformat()
                seen.add(r["id"])
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    missing = wanted - seen
    print(f"{'unverified' if a.unverify else 'verified'}: {sorted(seen)}" + (f"; unknown ids: {sorted(missing)}" if missing else ""))
    total = sum(json.loads(r)["verified"] for r in (REPO / "eval" / "queries.jsonl").read_text().splitlines())
    print(f"test items verified so far: {total}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
