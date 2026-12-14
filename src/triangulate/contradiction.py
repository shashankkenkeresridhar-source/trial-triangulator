"""Contradiction engine (brief 4E): compare Evidence Frames and say WHY two numbers differ.

Two results for the same trial and outcome can differ for many reasons that are not contradictions. The brief asks
to distinguish genuine contradictions from differences in reporting period, entity, scope or terminology. Each pair
of frames gets exactly one category, checked in this order (the first that applies wins, and the reason is kept):

  entity              different trials: a comparison, never a contradiction
  different_measure   different statistics with different values (hazard ratio of the first event vs rate ratio of
                      all events): not comparable
  terminology         different statistic names, same number (registry "Rate Ratio" vs FDA "win ratio" 1.11)
  scope               different population / subgroup / analysis set (DELIVER full set 0.82 vs LVEF<60% 0.83)
  reporting_period    different time points (week 6 vs week 12; 8 months vs end of study)
  consistent          same measure, value and interval (rounding tolerance)
  reporting           same estimate, but p-value, interval or confidence level reported differently
                      (EMPULSE: win ratio 1.36 in both, p 0.0027 vs 0.0054)
  genuine_contradiction   same trial, outcome, measure, scope and time, and the results disagree on direction or
                      significance (one says "favours the drug, significant", the other "no effect / harm"); or the
                      NLI model judges the two evidence sentences contradictory with high confidence
  unexplained_difference  values differ and none of the above explains it: flagged for a human, not called a
                      contradiction (often an analysis detail the text does not state, or an extraction error)

The NLI model (cross-encoder/nli-deberta-v3-small, pretrained) is used only for the last decision and only on
evidence SENTENCES (text frames): it is weak on numbers, so numbers are compared by rules and NLI is a second signal.
"""
from __future__ import annotations

import re

RATIO_STATS = {"hazard_ratio", "odds_ratio", "relative_risk", "rate_ratio", "win_ratio", "geometric_mean_ratio"}
VALUE_TOL = 0.0051         # equal at two decimals (0.82 vs 0.83 is a real difference)
P_TOL_REL = 0.25           # p-values differing by more than 25 % (relative) count as reported differently
NLI_CONTRADICTION = 0.80

CATEGORY_LABEL = {
    "entity": "different trials (comparison)", "different_measure": "different measure, not comparable",
    "terminology": "same result, different name", "scope": "different population / subgroup / analysis set",
    "reporting_period": "different time point", "consistent": "consistent", "reporting": "same estimate, reported differently",
    "genuine_contradiction": "GENUINE CONTRADICTION", "unexplained_difference": "unexplained difference (needs review)"}
EXPLAINED = {"entity", "different_measure", "terminology", "scope", "reporting_period", "reporting"}


def null_value(stat: str) -> float:
    return 1.0 if stat in RATIO_STATS or stat.endswith("ratio") else 0.0


def significance(f: dict) -> str | None:
    """'favours' (interval entirely on the benefit side of the null for ratios <1 / differences >0 is not assumed),
    'harms', 'null' (interval contains the null) or None if no interval."""
    lo, hi, v = f.get("ci_low"), f.get("ci_high"), f.get("value")
    if lo is None or hi is None or v is None:
        return None
    n = null_value(f.get("statistic_type") or "")
    if lo <= n <= hi:
        return "null"
    return "below" if hi < n else "above"


def _p(x: str | None) -> float | None:
    m = re.search(r"(\d*\.\d+|\d+)", str(x or ""))
    return float(m.group(1)) if m else None


def _times(tp: str | None) -> set[str]:
    """Normalised time points: 'week 12', '12 weeks', 'Week 12' -> {'12w'}; '8 Months' -> {'8m'}."""
    out = set()
    for num, unit in re.findall(r"(\d+(?:\.\d+)?)\s*(week|month|day|year)s?\b", tp or "", re.I):
        out.add(f"{float(num):g}{unit[0].lower()}")
    for unit, num in re.findall(r"\b(week|month|day|year)s?\s+(\d+(?:\.\d+)?)", tp or "", re.I):
        out.add(f"{float(num):g}{unit[0].lower()}")
    return out


def _scope_key(f: dict) -> tuple[str, str]:
    return ((f.get("scope") or "overall").lower(), (f.get("population") or "").strip().lower()[:40])


def compare(a: dict, b: dict, nli=None) -> dict:
    """Classify the difference between two frames. Returns {category, label, reasons, nli}."""
    reasons, nli_score = [], None
    def out(cat):
        return {"category": cat, "label": CATEGORY_LABEL[cat], "reasons": reasons, "nli_contradiction": nli_score}
    va, vb = a.get("value"), b.get("value")
    same_value = va is not None and vb is not None and abs(va - vb) <= VALUE_TOL
    if a.get("trial_id") and b.get("trial_id") and a["trial_id"] != b["trial_id"]:
        reasons.append(f"{a['trial_id']} vs {b['trial_id']}")
        return out("entity")
    sa, sb = a.get("statistic_type") or "", b.get("statistic_type") or ""
    if sa and sb and sa != sb:
        reasons.append(f"{sa} vs {sb}")
        same_ci = all(x is not None and y is not None and abs(x - y) <= VALUE_TOL
                      for x, y in ((a.get("ci_low"), b.get("ci_low")), (a.get("ci_high"), b.get("ci_high"))))
        # same number AND same interval under two names = one result, two labels. Same number by coincidence
        # (DAPA-HF: HR 0.75 (0.65-0.85) first event vs rate ratio 0.75 (0.65-0.88) all events) = different measures.
        return out("terminology" if same_value and same_ci else "different_measure")
    ka, kb = _scope_key(a), _scope_key(b)
    if ka[0] != kb[0] or (ka[1] and kb[1] and ka[1] != kb[1]):
        reasons.append(f"scope {ka[0]}{' (' + ka[1] + ')' if ka[1] else ''} vs {kb[0]}{' (' + kb[1] + ')' if kb[1] else ''}")
        ci_same_s = all(x is None or y is None or abs(x - y) <= VALUE_TOL
                        for x, y in ((a.get("ci_low"), b.get("ci_low")), (a.get("ci_high"), b.get("ci_high"))))
        if not same_value or not ci_same_s:   # P7f: same point estimate in another population is still a scope difference
            return out("scope")
    ta, tb = _times(a.get("timepoint")), _times(b.get("timepoint"))
    if ta and tb and not (ta & tb):
        reasons.append(f"time {sorted(ta)} vs {sorted(tb)}")
        if not same_value:
            return out("reporting_period")
    if same_value:
        ci_same = all(x is None or y is None or abs(x - y) <= VALUE_TOL
                      for x, y in ((a.get("ci_low"), b.get("ci_low")), (a.get("ci_high"), b.get("ci_high"))))
        pa, pb = _p(a.get("p_value")), _p(b.get("p_value"))
        if not ci_same:
            reasons.append("same estimate, different interval")
            return out("reporting")
        if pa and pb and abs(pa - pb) / max(pa, pb) > P_TOL_REL:
            reasons.append(f"same estimate, p {a.get('p_value')} vs {b.get('p_value')}")
            return out("reporting")
        if a.get("ci_level") and b.get("ci_level") and abs(a["ci_level"] - b["ci_level"]) > 0.001:
            reasons.append(f"confidence level {a['ci_level']}% vs {b['ci_level']}%")
            return out("reporting")
        return out("consistent")
    ga, gb = significance(a), significance(b)
    if ga and gb and ga != gb and "null" not in (ga, gb):
        reasons.append(f"opposite significant directions ({ga} vs {gb} the null)")
        return out("genuine_contradiction")
    # P7f: two results that reach the SAME conclusion (both significantly below 1) cannot contradict each other, however
    # the sentences read: NLI said 0.949 "contradiction" for DELIVER total events 0.68 (HFimpEF) vs 0.77 (overall).
    if nli is not None and not (ga and gb and ga == gb) and a.get("method") != "registry_structured" and b.get("method") != "registry_structured":
        try:
            nli_score = round(float(nli.contradiction(a.get("evidence") or "", b.get("evidence") or "")), 3)
        except Exception:  # noqa: BLE001
            nli_score = None
        if nli_score is not None and nli_score >= NLI_CONTRADICTION:
            reasons.append(f"NLI contradiction {nli_score}")
            return out("genuine_contradiction")
    if ga and gb and ga != gb:
        reasons.append(f"significance differs ({ga} vs {gb}); values {va} vs {vb}")
    else:
        reasons.append(f"values {va} vs {vb}, same measure/scope/time as far as extracted")
    return out("unexplained_difference")


def triangulate(frames: list[dict], nli=None) -> list[dict]:
    """Group frames by (trial, outcome); in each group compare every frame with the anchor (registry overall frame
    with the same statistic if possible, else the first registry frame, else the first frame)."""
    groups: dict[tuple[str, str], list[dict]] = {}
    for f in frames:
        if f.get("trial_id") and f.get("outcome_canonical"):
            groups.setdefault((f["trial_id"], f["outcome_canonical"]), []).append(f)
    out = []
    for (trial, outcome), fs in sorted(groups.items()):
        reg = [f for f in fs if f.get("method") == "registry_structured"]
        # P7d: with no registry frame the anchor was simply the first frame, so a subgroup result (DELIVER HFimpEF
        # rate ratio 0.68) could become the fact and the overall FDA result (0.77) the 'explained' one.
        rank = {"publication": 0, "fda": 1}
        rest = sorted(fs, key=lambda f: ((f.get("scope") or "overall") != "overall", rank.get(f.get("source_type"), 2)))
        anchors = [f for f in reg if (f.get("scope") or "overall") == "overall"] or reg or rest[:1]
        comps = []
        for f in fs:
            if f in anchors:
                continue
            same_stat = [x for x in anchors if x.get("statistic_type") == f.get("statistic_type")] or anchors
            anchor = same_stat[0]
            comps.append({"frame": f, "anchor": anchor, **compare(anchor, f, nli)})
        for i, a in enumerate(anchors):           # anchors among themselves (e.g. two registry analyses)
            for b in anchors[i + 1:]:
                comps.append({"frame": b, "anchor": a, **compare(a, b, nli)})
        out.append({"trial_id": trial, "outcome": outcome, "anchors": anchors, "comparisons": comps})
    return out
