"""Build eval/queries.jsonl, eval/dev_queries.jsonl and eval/VERIFICATION_CHECKLIST.md from eval/draft_items.py.

    python -m eval.build_eval                 # uses data/processed/triangulator.sqlite
    python -m eval.build_eval --db path.sqlite

Checks before writing (the build fails if any check fails):
  * every evidence snippet occurs verbatim (whitespace-normalised) in a chunk of the named document;
  * ids are unique; test and dev queries are distinct (no shared query text, word-overlap Jaccard < 0.6);
  * at least 50 test queries.
Each item is written with verified=false. Only the student sets verified=true, after checking the item against
the original source (see the checklist). chunk ids are only a hint (they change on a rebuild); evaluation matches
evidence by snippet (rapidfuzz partial_ratio >= eval.snippet_match_min_ratio).
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from eval.draft_items import DEV, TEST  # noqa: E402

SOURCE_URL = {
    "registry": lambda d: f"https://clinicaltrials.gov/study/{d.split(':')[1]}",
    "publication": lambda d: f"https://pmc.ncbi.nlm.nih.gov/articles/{d.split(':')[1]}/",
    "fda": lambda d: "https://www.accessdata.fda.gov/scripts/cder/daf/index.cfm?event=overview.process&ApplNo=202293",
}


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("\\", "")).strip().lower()


def words(s: str) -> set[str]:
    return set(re.findall(r"[a-z0-9.\-]+", s.lower()))


def locate(conn, doc_id: str, snippet: str) -> list[tuple[int, str]]:
    n = norm(snippet)
    return [(cid, h) for cid, h, t in conn.execute(
        "SELECT chunk_id, heading, text FROM chunks WHERE doc_id=? ORDER BY chunk_id", (doc_id,)) if n in norm(t)]


def build(db: Path, out_dir: Path) -> int:
    conn = sqlite3.connect(db)
    problems, records = [], {"test": [], "dev": []}
    ids = Counter(x["id"] for x in TEST + DEV)
    problems += [f"duplicate id {i}" for i, n in ids.items() if n > 1]
    for split, items in (("test", TEST), ("dev", DEV)):
        for it in items:
            ev = []
            for doc_id, snip in it.get("evidence", []):
                hits = locate(conn, doc_id, snip)
                if not hits:
                    problems.append(f"{it['id']}: snippet not found in {doc_id}: {snip[:70]!r}")
                    continue
                ev.append({"doc_id": doc_id, "snippet": snip, "chunk_id_at_draft": hits[0][0], "heading": hits[0][1][:120],
                           "source_url": SOURCE_URL[doc_id.split(":")[0]](doc_id)})
            records[split].append({
                "id": it["id"], "split": split, "query": it["query"], "type": it["type"], "expected_behaviour": it["behaviour"],
                "reference_answer": it["answer"],
                "reference_values": [{"label": l, "value": v, "ci_low": lo, "ci_high": hi} for l, v, lo, hi in it.get("values", [])],
                "evidence": ev, "note": it.get("note", ""),
                "drafted_by": "AI (Claude) from the corpus database; snippets verbatim", "verified": False, "verified_by": None,
            })
    dev_q = {norm(x["query"]) for x in DEV}
    for t in TEST:
        if norm(t["query"]) in dev_q:
            problems.append(f"{t['id']}: identical to a dev query")
        for d in DEV:
            a, b = words(t["query"]), words(d["query"])
            if a and b and len(a & b) / len(a | b) >= 0.6:
                problems.append(f"{t['id']} too similar to {d['id']} (Jaccard {len(a & b) / len(a | b):.2f})")
    if len(TEST) < 50:
        problems.append(f"only {len(TEST)} test queries (brief: at least 50)")
    if problems:
        print("NOT written. Problems:\n  " + "\n  ".join(problems))
        return 1
    out_dir.mkdir(parents=True, exist_ok=True)
    # Keep the student's verification marks across rebuilds, but ONLY while the item is unchanged: if the query,
    # reference answer, values or behaviour changed, the old check no longer applies and the item is unverified again.
    def sig(r):
        return json.dumps([r["query"], r["reference_answer"], r["reference_values"], r["expected_behaviour"],
                           [(e["doc_id"], e["snippet"]) for e in r["evidence"]]], sort_keys=True)
    kept = reset = 0
    for split, name in (("test", "queries.jsonl"), ("dev", "dev_queries.jsonl")):
        old_path = out_dir / name
        old = {}
        if old_path.exists():
            old = {o["id"]: o for o in map(json.loads, old_path.read_text(encoding="utf-8").splitlines()) if o.get("verified")}
        for r in records[split]:
            o = old.get(r["id"])
            if o and sig(o) == sig(r):
                r.update(verified=True, verified_by=o.get("verified_by"), verified_on=o.get("verified_on"))
                kept += 1
            elif o:
                reset += 1
                print(f"  {r['id']}: item changed since you verified it -> unverified again, check it once more")
    for split, name in (("test", "queries.jsonl"), ("dev", "dev_queries.jsonl")):
        (out_dir / name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records[split]), encoding="utf-8")
    (out_dir / "VERIFICATION_CHECKLIST.md").write_text(checklist(records), encoding="utf-8")
    c = Counter(r["type"] for r in records["test"])
    print(f"written: {len(records['test'])} test, {len(records['dev'])} dev queries; test types: {dict(c)}; "
          f"verification marks kept: {kept}, reset because the item changed: {reset}")
    return 0


def checklist(records: dict) -> str:
    L = ["# Evaluation set verification checklist (for the student)", "",
         "The AI drafted every item from the corpus database. **Nothing counts as verified until you tick it.** The brief requires",
         "\"independently verified reference answers\": check each item against the ORIGINAL source (the link), not against this",
         "project's output. Budget: ~3 minutes per item.", "",
         "Sources: registry links open ClinicalTrials.gov (Results tab). FDA links open the Drugs@FDA page for NDA 202293:",
         "open the review named by the doc id (Orig1s026 = DELIVER supplement, Orig1s020 = DAPA-HF supplement), or the local",
         "PDF in data/raw/fda/. Publications open on PMC. Ctrl+F the quoted snippet (numbers are the fastest anchor).", "",
         "For each item:",
         "1. Open the source link(s) and find the quoted snippet. Is it really there, for the right trial (check the NCT id and trial name)?",
         "2. Does the reference answer say only what the sources say? Numbers, CI, p-value, direction (drug vs placebo), population/analysis set?",
         "3. Is the query answerable as the type says? For `unanswerable`: search the corpus folder yourself to confirm the information is absent.",
         "4. Tick the box, or write the correction under the item. Then set `\"verified\": true, \"verified_by\": \"<your name>\"` for that id in",
         "   `eval/queries.jsonl`, or run `python -m eval.mark_verified --by \"<your name>\" T01 T02 ...` (only you run this).", "",
         "Behaviour codes: `answer`; `answer_with_scope_note` (answer + say why numbers are not directly comparable); `flag_scope`,",
         "`flag_terminology`, `flag_reporting` (apparent conflict that is NOT a genuine contradiction: say which kind); `consistent`",
         "(sources agree); `partial_missing` (give what exists, say what is missing); `abstain` (say it is not in the corpus).", "",
         "Also check the automatic registry cross-check: `python -m eval.check_registry_answers` re-reads the raw registry JSON",
         "(independently of the ingestion pipeline) and compares every registry number in the reference answers.", ""]
    for split in ("test", "dev"):
        L += [f"## {'Test set (never used for tuning)' if split == 'test' else 'Dev set (may be used for tuning)'}", ""]
        for r in records[split]:
            L += [f"### - [{'x' if r.get('verified') else ' '}] {r['id']} · {r['type']} · expected: `{r['expected_behaviour']}`", "",
                  f"**Query:** {r['query']}", "", f"**Reference answer:** {r['reference_answer']}", ""]
            for e in r["evidence"]:
                L.append(f"- `{e['doc_id']}` · {e['heading'][:70]} · [{e['source_url']}]({e['source_url']})  \n  > {e['snippet']}")
            if not r["evidence"]:
                L.append("- (no evidence by design: confirm the information is absent from the corpus)")
            if r["note"]:
                L.append(f"- note: {r['note']}")
            L += ["", "Correction / comment: ", ""]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(REPO / "data" / "processed" / "triangulator.sqlite"))
    ap.add_argument("--out", default=str(REPO / "eval"))
    a = ap.parse_args()
    sys.exit(build(Path(a.db), Path(a.out)))
