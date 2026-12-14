"""Automatic cross-check of reference answers against the RAW registry records (independent of the pipeline).

    python -m eval.check_registry_answers            # test + dev
    python -m eval.check_registry_answers --split test

Why: the brief asks for independently verified reference answers. The student verifies every item by hand; this
script adds a second, mechanical check for the registry numbers. It reads data/raw/registry/<NCT>.json directly
(ClinicalTrials.gov API v2 format) and does NOT use the database, the loaders or the Evidence Frames, so an
ingestion bug cannot make a wrong reference answer look right.

For every reference value of an item whose evidence includes a registry record, it looks for a match among
  * the statistical analyses of all outcome measures (paramValue, ciLowerLimit, ciUpperLimit), and
  * the actual enrolment count.
Results per value: MATCH (value and CI agree within tolerance), NOT_IN_REGISTRY (comes from a publication or the
FDA review: check by hand), or MISMATCH (registry has the value but a different CI: fix the item).
Output: printed and saved to results/eval/registry_crosscheck.md
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TOL = 0.006


def fnum(x):
    try:
        return float(str(x).replace("−", "-"))
    except (TypeError, ValueError):
        return None


def registry_numbers(nct: str, root: Path = REPO) -> tuple[list[dict], int | None] | None:
    path = root / "data" / "raw" / "registry" / f"{nct}.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    analyses = []
    for om in (data.get("resultsSection", {}).get("outcomeMeasuresModule", {}).get("outcomeMeasures") or []):
        for an in om.get("analyses") or []:
            analyses.append({"outcome": om.get("title", ""), "value": fnum(an.get("paramValue")),
                             "lo": fnum(an.get("ciLowerLimit")), "hi": fnum(an.get("ciUpperLimit"))})
    enrol = (data.get("protocolSection", {}).get("designModule", {}).get("enrollmentInfo", {}) or {}).get("count")
    return analyses, (int(enrol) if enrol is not None else None)


def close(a, b) -> bool:
    return a is not None and b is not None and abs(a - b) <= TOL


def trial_of_label(label: str, root: Path = REPO) -> str | None:
    """If a value's label names a trial ('DAPA-HF', 'EMPERIAL-Reduced'), return its NCT id, so the value is only
    compared with THAT trial's record (D05 fix: DAPA-HF's 0.82 from the FDA review was compared with DELIVER's 0.82)."""
    import yaml
    trials = yaml.safe_load((root / "configs" / "domain_terms.yaml").read_text(encoding="utf-8"))["trials"]
    lab = re.sub(r"[^a-z0-9]", "", label.lower())
    hits = [nct for nct, syns in trials.items() for s in syns if re.sub(r"[^a-z0-9]", "", s.lower()) and
            re.sub(r"[^a-z0-9]", "", s.lower()) == lab]
    return hits[0] if hits else None


def check_item(item: dict, root: Path = REPO) -> list[tuple[str, str, str]]:
    ncts = sorted({e["doc_id"].split(":")[1] for e in item.get("evidence", []) if e["doc_id"].startswith("registry:")})
    out = []
    if not ncts:
        return out
    regs = {n: registry_numbers(n, root) for n in ncts}
    for v in item.get("reference_values", []):
        status, where = "NOT_IN_REGISTRY", ""
        own = trial_of_label(v["label"], root)
        targets = {own: regs[own]} if own in regs else ({} if own else regs)
        if own and own not in regs:
            where = f"value belongs to {own}, whose registry record is not cited (from publication/FDA)"
        for nct, reg in targets.items():
            if reg is None:
                status, where = "NO_RAW_FILE", nct
                continue
            analyses, enrol = reg
            if v["ci_low"] is None and v["ci_high"] is None and enrol is not None and close(float(enrol), v["value"]):
                status, where = "MATCH", f"{nct} enrolment"
                break
            same_value = [a for a in analyses if close(a["value"], v["value"])]
            full = [a for a in same_value if (v["ci_low"] is None or close(a["lo"], v["ci_low"]))
                    and (v["ci_high"] is None or close(a["hi"], v["ci_high"]))]
            if full:
                status, where = "MATCH", f"{nct}: {full[0]['outcome'][:70]}"
                break
            if same_value and status != "MATCH":
                status, where = "MISMATCH", f"{nct}: value found, CI differs ({same_value[0]['lo']}..{same_value[0]['hi']})"
        out.append((v["label"], status, where))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["test", "dev", "all"], default="all")
    a = ap.parse_args()
    files = {"test": ["queries.jsonl"], "dev": ["dev_queries.jsonl"], "all": ["queries.jsonl", "dev_queries.jsonl"]}[a.split]
    lines = ["# Registry cross-check of reference values (raw JSON, independent of the pipeline)", "",
             "| item | value | status | where |", "|---|---|---|---|"]
    counts: dict[str, int] = {}
    for f in files:
        for row in (REPO / "eval" / f).read_text(encoding="utf-8").splitlines():
            item = json.loads(row)
            for label, status, where in check_item(item):
                counts[status] = counts.get(status, 0) + 1
                lines.append(f"| {item['id']} | {label} | {status} | {where} |")
    lines += ["", f"Totals: {counts}", "",
              "MATCH = registry agrees. NOT_IN_REGISTRY = the value comes from a publication/FDA review, or is derived (e.g. a sum): check by hand.",
              "MISMATCH = fix the item. NO_RAW_FILE = data/raw/registry is missing (fresh clone: run scripts.fetch_corpus)."]
    out = REPO / "results" / "eval" / "registry_crosscheck.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 1 if counts.get("MISMATCH") else 0


if __name__ == "__main__":
    sys.exit(main())
