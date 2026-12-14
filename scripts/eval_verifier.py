"""Independent evaluation of the 4F verifier (brief: "Evaluate the verification mechanism independently").

Independent of the generator: the claims are not produced by the model. They come from the evaluation set's
REFERENCE ANSWERS (gold claims, which should be supported) and from controlled corruptions of them, so the true
label of every claim is known by construction:

  gold        the reference-answer sentence, citing the item's evidence chunks       -> should be accepted
  number      one number replaced by a value that is not in the sources              -> should be rejected
  trial       a trial name / NCT id replaced by another trial                         -> should be rejected
  direction   "reduced" <-> "increased", "lower" <-> "higher", "below" <-> "above"     -> should be rejected
  uncited     the citations removed                                                   -> should be rejected
  fabricated  an invented result sentence citing a real source                        -> should be rejected

Ablation: every check alone, and in combination (which check catches which error type). Metrics: detection rate
(recall) per corruption type with a Wilson 95% interval, false-alarm rate on gold claims, precision and F1 for
"unsupported" as the positive class, and verification time per claim. Nothing is tuned here: thresholds are fixed
in src/verification/verifier.py. Gold claims are only as good as the reference answers: the student-verified
status of the items is reported next to the results.

  python -m scripts.eval_verifier                 # test split (default), all check combinations
  python -m scripts.eval_verifier --split dev --no-nli
Outputs: results/p8_verifier/{verifier_results_<split>.json, verifier_report_<split>.md, claims_<split>.jsonl};
--split dev also writes nli_decision.json (NLI as gate or warning, decided on dev only)
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
import sqlite3
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from eval.build_eval import locate  # noqa: E402
from src.ingest.entities import DictionaryTagger, load_terms  # noqa: E402
from src.llm.generate import Source, _window  # noqa: E402
from src.utils.config import load_config, resolve_path  # noqa: E402
from src.verification.verifier import CITE_RE, Verifier, _numbers, split_claims  # noqa: E402

CONFIGS = {
    "citation only": ("citation",),
    "numbers only": ("numbers",),
    "entities only": ("entities",),
    "nli only": ("nli",),
    "citation+numbers": ("citation", "numbers"),
    "citation+numbers+entities": ("citation", "numbers", "entities"),
    "full (all four)": ("citation", "numbers", "entities", "nli"),
}
FLIPS = [("reduced", "increased"), ("lower", "higher"), ("decrease", "increase"), ("below", "above"),
         ("improved", "worsened"), ("in favour of", "against"), ("in favor of", "against"),
         ("not significant", "significant"), ("no difference", "a significant difference")]


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 3), round(c + h, 3))


def item_sources(conn, item: dict, chars: int = 4000) -> list[Source]:
    """The chunks that contain the item's evidence snippets (every chunk a snippet occurs in, at most 3 each)."""
    out, seen = [], set()
    for ev in item["evidence"]:
        for cid, _h in locate(conn, ev["doc_id"], ev["snippet"])[:3]:
            if cid in seen:
                continue
            seen.add(cid)
            text, heading, trials = conn.execute("SELECT c.text, c.heading, d.trial_ids FROM chunks c JOIN documents d "
                                                 "ON d.doc_id=c.doc_id WHERE c.chunk_id=?", (cid,)).fetchone()
            out.append(Source(f"S{len(out) + 1}", ev["doc_id"], heading or "", _window(text, [ev["snippet"][:40]], chars),
                              re.findall(r"NCT\d{8}", trials or ""), "fact"))
    return out


def corruptions(claim: str, sources: list[Source], names: dict[str, list[str]], rng: random.Random) -> dict[str, str]:
    out = {}
    body, cites = CITE_RE.sub("", claim).rstrip(), " ".join(f"[{s.sid}]" for s in sources)
    pool = {round(x, 4) for s in sources for x in _numbers(s.text)}
    # number: replace the first decimal number by one that is in no source
    m = next((m for m in re.finditer(r"(?<![\w.])\d+\.\d+", body)), None)
    if m:
        dec = len(m.group(0).split(".")[1])
        for delta in (0.07, 0.13, -0.11, 0.29):
            new = round(float(m.group(0)) + delta, dec)
            if new > 0 and round(new, 4) not in pool:
                out["number"] = body[:m.start()] + f"{new:.{dec}f}" + body[m.end():] + " " + cites
                break
    # trial: replace the first trial name / NCT id by another trial that no source is about
    src_trials = {t for s in sources for t in s.trial_ids}
    for nct, syns in names.items():
        for sname in [nct] + syns:
            if sname and sname in body and nct in src_trials:
                other = rng.choice([n for n in names if n not in src_trials])
                out["trial"] = body.replace(sname, names[other][0] if sname != nct else other, 1) + " " + cites
                break
        if "trial" in out:
            break
    for a, b in FLIPS:
        for x, y in ((a, b), (b, a)):
            pat = rf"(?<![-\w]){x}\b"               # not inside a trial name ("EMPEROR-Reduced")
            if x == "significant":                  # not inside "not (statistically) significant"
                pat = r"(?<!not )(?<!statistically )(?<![-\w])significant\b"
            if re.search(pat, body, re.I):
                out["direction"] = re.sub(pat, y, body, count=1, flags=re.I) + " " + cites
                break
        if "direction" in out:
            break
    if CITE_RE.search(claim):
        out["uncited"] = body
    return out


def fabricated(item: dict, sources: list[Source], names: dict, rng: random.Random) -> str:
    pool = {round(x, 4) for s in sources for x in _numbers(s.text)}
    vals = [v for v in (0.59, 0.61, 0.66, 0.71, 0.57) if v not in pool]
    v = rng.choice(vals or [0.53])
    lo, hi = round(v - 0.12, 2), round(v + 0.15, 2)
    trial = next((names[t][0] for s in sources for t in s.trial_ids if t in names), "The trial")
    return f"{trial} reduced the risk of stroke by 41% (hazard ratio {v}, 95% CI {lo} to {hi}) [{sources[0].sid}]."


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["test", "dev"], default="test")
    ap.add_argument("--no-nli", action="store_true")
    ap.add_argument("--seed", type=int, default=13)
    a = ap.parse_args()
    config = load_config()
    conn = sqlite3.connect(resolve_path(config, "sqlite_db"))
    terms = load_terms()
    names = {k: v for k, v in (terms.get("trials") or {}).items()}
    tagger = DictionaryTagger({})
    nli = None
    if not a.no_nli:
        try:
            from src.nlu.nli import NLI
            nli = NLI(config["nlu"]["nli"]["model"])
        except Exception as e:  # noqa: BLE001
            print(f"NLI unavailable ({e.__class__.__name__}); the nli rows are skipped")
    rng = random.Random(a.seed)
    path = REPO / "eval" / ("queries.jsonl" if a.split == "test" else "dev_queries.jsonl")
    items = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]

    claims = []          # (item id, kind, claim text, sources)
    for it in items:
        if it["expected_behaviour"] == "abstain" or not it["evidence"]:
            continue
        srcs = item_sources(conn, it)
        if not srcs:
            continue
        cites = " ".join(f"[{s.sid}]" for s in srcs)
        for sent in split_claims(it["reference_answer"]):
            if not _numbers(sent) and not any(n in sent for v in names.values() for n in v):
                continue                                      # no checkable content
            gold = CITE_RE.sub("", sent).rstrip() + " " + cites
            claims.append((it["id"], "gold", gold, srcs))
            for kind, text in corruptions(gold, srcs, names, rng).items():
                claims.append((it["id"], kind, text, srcs))
        claims.append((it["id"], "fabricated", fabricated(it, srcs, names, rng), srcs))

    results, rows = {}, []
    for cname, checks in CONFIGS.items():
        if "nli" in checks and nli is None:
            continue
        v = Verifier(tagger, nli, checks)
        per = defaultdict(lambda: [0, 0])            # kind -> [flagged, total]
        t0 = time.perf_counter()
        for iid, kind, text, srcs in claims:
            cc = v.check_claim(text, {s.sid: s for s in srcs})
            flagged = not cc.supported
            per[kind][0] += flagged
            per[kind][1] += 1
            if cname == "full (all four)" or (nli is None and cname == "citation+numbers+entities"):
                rows.append({"item": iid, "kind": kind, "claim": text, "flagged": flagged, "reasons": cc.reasons})
        secs = time.perf_counter() - t0
        tp = sum(f for k, (f, n) in per.items() if k != "gold")
        pos = sum(n for k, (f, n) in per.items() if k != "gold")
        fp, neg = per["gold"]
        prec = tp / (tp + fp) if tp + fp else float("nan")
        rec = tp / pos if pos else float("nan")
        results[cname] = {
            "detection_rate": {k: {"flagged": f, "n": n, "rate": round(f / n, 3) if n else None, "wilson95": wilson(f, n)}
                               for k, (f, n) in sorted(per.items()) if k != "gold"},
            "false_alarm_on_gold": {"flagged": fp, "n": neg, "rate": round(fp / neg, 3) if neg else None, "wilson95": wilson(fp, neg)},
            "precision": round(prec, 3), "recall": round(rec, 3),
            "f1": round(2 * prec * rec / (prec + rec), 3) if prec + rec else 0.0,
            "ms_per_claim": round(secs * 1000 / max(1, len(claims)), 2)}

    verified = sum(1 for it in items if it.get("verified"))
    out = resolve_path(config, "results_dir") / "p8_verifier"
    out.mkdir(parents=True, exist_ok=True)
    meta = {"split": a.split, "items": len(items), "items_verified_by_student": verified, "claims": len(claims),
            "claims_by_kind": dict(Counter(k for _, k, _, _ in claims)), "nli": nli is not None, "seed": a.seed}
    (out / f"verifier_results_{a.split}.json").write_text(json.dumps({"meta": meta, "results": results}, indent=1), encoding="utf-8")
    if a.split == "dev" and "full (all four)" in results:
        # Pre-stated rule (P8b), decided on DEV only: NLI blocks claims only if it raises F1 on dev over the three
        # rule-based checks; otherwise it is shown as a warning and never removes a claim.
        f_rules, f_full = results["citation+numbers+entities"]["f1"], results["full (all four)"]["f1"]
        decision = {"nli_mode": "gate" if f_full > f_rules else "advisory", "dev_f1_rules": f_rules, "dev_f1_with_nli": f_full,
                    "rule": "gate only if NLI raises F1 on the dev split; decided before looking at test"}
        (out / "nli_decision.json").write_text(json.dumps(decision, indent=1), encoding="utf-8")
        print(f"NLI decision (dev): {decision}")
    (out / f"claims_{a.split}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    kinds = ["number", "trial", "direction", "uncited", "fabricated"]
    L = [f"# Verifier evaluation ({a.split} split)", "",
         f"{meta['claims']} claims from {len(items)} items ({verified} student-verified): {meta['claims_by_kind']}. "
         f"NLI: {'on' if meta['nli'] else 'not available'}.", "",
         "| checks | " + " | ".join(f"{k} caught" for k in kinds) + " | false alarm on gold | precision | recall | F1 | ms/claim |",
         "|---|" + "---|" * (len(kinds) + 5)]
    for cname, r in results.items():
        cells = []
        for k in kinds:
            d = r["detection_rate"].get(k)
            cells.append(f"{d['flagged']}/{d['n']} ({d['rate']:.2f})" if d and d["n"] else "–")
        g = r["false_alarm_on_gold"]
        L.append(f"| {cname} | " + " | ".join(cells) + f" | {g['flagged']}/{g['n']} ({(g['rate'] or 0):.2f}) | "
                 f"{r['precision']} | {r['recall']} | {r['f1']} | {r['ms_per_claim']} |")
    L += ["", "False alarms on gold claims are listed in claims_<split>.jsonl (kind=gold, flagged=true): each one is either a "
          "verifier error or a reference-answer number that is not in the cited chunk (check which)."]
    (out / f"verifier_report_{a.split}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
