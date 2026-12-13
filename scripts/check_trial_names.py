"""Check that every trial id maps to the right trial NAME, using each registry record's own titles.

Why: until 2026-12-14 the DETERMINE and EMPERIAL pairs were swapped in configs (NCT03877224 is
DETERMINE-Preserved, not -Reduced; NCT03448406 is EMPERIAL-Preserved, not -Reduced). The mistake was in
hand-written config, so nothing downstream noticed. Every name mention in a publication was linked to the
wrong trial. This check compares configs/domain_terms.yaml and configs/corpus.yaml with the registry
records' acronym / brief title / official title, and it runs before every database build.

    python -m scripts.check_trial_names                 # report; exit code 1 if anything is wrong
    python -m scripts.check_trial_names --fix-reports   # also correct the trial table in the two
                                                        # generated reports written before the fix
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
SIDES = ("reduced", "preserved")
OLD_SWAP = {  # nct -> (wrong name, right name, wrong population, right population): only for --fix-reports
    "NCT03877224": ("DETERMINE-Reduced", "DETERMINE-Preserved", "HF with reduced EF", "HF with preserved EF"),
    "NCT03877237": ("DETERMINE-Preserved", "DETERMINE-Reduced", "HF with preserved EF", "HF with reduced EF"),
    "NCT03448406": ("EMPERIAL-Reduced", "EMPERIAL-Preserved", "HF with reduced EF", "HF with preserved EF"),
    "NCT03448419": ("EMPERIAL-Preserved", "EMPERIAL-Reduced", "HF with preserved EF", "HF with reduced EF"),
}


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def registry_titles(path: Path) -> str:
    ident = json.loads(path.read_text(encoding="utf-8")).get("protocolSection", {}).get("identificationModule", {})
    return " | ".join(ident.get(k, "") or "" for k in ("acronym", "briefTitle", "officialTitle"))


def check(root: Path = REPO_ROOT) -> list[str]:
    """Return a list of problems (empty = all good). Missing registry files are reported as warnings."""
    terms = yaml.safe_load((root / "configs" / "domain_terms.yaml").read_text(encoding="utf-8"))["trials"]
    corpus = {t["nct"]: t for t in yaml.safe_load((root / "configs" / "corpus.yaml").read_text(encoding="utf-8"))["trials"]}
    problems = []
    for nct, syns in terms.items():
        path = root / "data" / "raw" / "registry" / f"{nct}.json"
        if not path.exists():
            print(f"WARN  {nct}: no registry file ({path.relative_to(root)}), not checked")
            continue
        titles = registry_titles(path)
        t = norm(titles)
        names = {"domain_terms": syns[0] if syns else ""}
        if nct in corpus:
            names["corpus.yaml"] = corpus[nct]["name"]
        for where, name in names.items():
            n = norm(name)
            if n and n not in t:
                problems.append(f"{nct}: {where} says '{name}', registry titles say '{titles[:160]}'")
                continue
            for side in SIDES:     # the name says -Reduced: the registry must not be the -Preserved twin
                other = SIDES[1 - SIDES.index(side)]
                if side in n and norm(n.replace(side, other)) in t:
                    problems.append(f"{nct}: {where} says '{name}', but the registry names the {other} trial")
        if nct in corpus:
            pop, name = corpus[nct].get("population", "").lower(), corpus[nct]["name"].lower()
            for side in SIDES:
                if side in name and side not in pop:
                    problems.append(f"{nct}: corpus.yaml name '{corpus[nct]['name']}' but population '{corpus[nct]['population']}'")
        status = "FAIL" if any(p.startswith(nct) for p in problems) else "ok  "
        print(f"{status}  {nct}  {syns[0] if syns else '?':<22} registry: {titles[:90]}")
    return problems


def fix_reports(root: Path = REPO_ROOT) -> None:
    """Correct rows written before the fix: in lines that contain one of the four ids, swap name and population."""
    for rel in ("data/DATASET_CARD.md", "results/p1_corpus/corpus_report.md"):
        path = root / rel
        if not path.exists():
            continue
        lines, changed = path.read_text(encoding="utf-8").split("\n"), 0
        for i, line in enumerate(lines):
            for nct, (wrong, right, wpop, rpop) in OLD_SWAP.items():
                if nct in line and wrong in line:
                    lines[i] = line.replace(wrong, "\0").replace(wpop, "\1").replace("\0", right).replace("\1", rpop)
                    changed += 1
        path.write_text("\n".join(lines), encoding="utf-8")
        print(f"{rel}: {changed} line(s) corrected")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fix-reports", action="store_true")
    args = ap.parse_args()
    problems = check()
    if args.fix_reports:
        fix_reports()
    if problems:
        print("\nProblems:\n  " + "\n  ".join(problems))
        return 1
    print("\nAll trial ids match their registry titles.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
