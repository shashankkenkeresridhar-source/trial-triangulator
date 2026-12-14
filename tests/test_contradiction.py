"""P7: the contradiction engine on the real conflict cases of the evaluation set (values copied from the corpus).

    python tests/test_contradiction.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.triangulate.contradiction import compare, triangulate  # noqa: E402

R = "registry_structured"


def f(**kw):
    base = {"trial_id": "NCT03619213", "outcome_canonical": "x", "statistic_type": "hazard_ratio", "scope": "overall",
            "population": "", "timepoint": "", "p_value": "", "ci_level": 95.0, "method": R, "evidence": ""}
    return {**base, **kw}


CASES = [  # (name, a, b, expected) : T44-T49, D12 of eval/queries.jsonl + controls
    ("T44 DELIVER full vs LVEF<60%", f(value=0.82, ci_low=0.73, ci_high=0.92),
     f(value=0.83, ci_low=0.73, ci_high=0.95, scope="subpopulation"), "scope"),
    ("T46 rate ratio vs win ratio 1.11", f(statistic_type="rate_ratio", value=1.11, ci_low=1.03, ci_high=1.21),
     f(statistic_type="win_ratio", value=1.11, ci_low=1.03, ci_high=1.21, method="regex_sentence"), "terminology"),
    ("T47 EMPULSE same WR, p differs", f(trial_id="NCT04157751", statistic_type="win_ratio", value=1.36, ci_low=1.09, ci_high=1.68, p_value="0.0027"),
     f(trial_id="NCT04157751", statistic_type="win_ratio", value=1.36, ci_low=1.09, ci_high=1.68, p_value="0.0054", method="regex_sentence"), "reporting"),
    ("T49 overall vs Europe subgroup", f(trial_id="NCT03057977", value=0.75, ci_low=0.65, ci_high=0.86),
     f(trial_id="NCT03057977", value=0.94, ci_low=None, ci_high=None, scope="subgroup", population="europe", method="regex_sentence"), "scope"),
    ("DAPA-HF first-event HR vs total-events RR, same 0.75 by coincidence", f(trial_id="NCT03036124", value=0.75, ci_low=0.65, ci_high=0.85),
     f(trial_id="NCT03036124", statistic_type="rate_ratio", value=0.75, ci_low=0.65, ci_high=0.88), "different_measure"),
    ("different trials", f(trial_id="NCT03036124", value=0.74, ci_low=0.65, ci_high=0.85), f(value=0.82, ci_low=0.73, ci_high=0.92), "entity"),
    ("week 6 vs week 12", f(value=0.0, ci_low=-9.0, ci_high=9.0, statistic_type="median_difference", timepoint="Week 6"),
     f(value=-4.0, ci_low=-16.0, ci_high=6.0, statistic_type="median_difference", timepoint="Week 12"), "reporting_period"),
    ("registry vs FDA, identical", f(value=0.88, ci_low=0.74, ci_high=1.05),
     f(value=0.88, ci_low=0.74, ci_high=1.05, method="regex_sentence"), "consistent"),
    ("opposite significant directions", f(value=0.70, ci_low=0.60, ci_high=0.80), f(value=1.30, ci_low=1.10, ci_high=1.50, method="regex_sentence"), "genuine_contradiction"),
    ("T45 0.79 vs 0.80 same scope", f(trial_id="NCT03057951", value=0.79, ci_low=0.69, ci_high=0.90),
     f(trial_id="NCT03057951", value=0.80, ci_low=0.70, ci_high=0.92, method="regex_sentence"), "unexplained_difference"),
]


def run():
    bad = []
    for name, a, b, want in CASES:
        got = compare(a, b)["category"]
        print(f"{'ok ' if got == want else 'BAD'} {name}: {got}" + ("" if got == want else f" (expected {want})"))
        if got != want:
            bad.append(name)
    groups = triangulate([CASES[0][1], CASES[0][2]])
    assert groups[0]["comparisons"][0]["category"] == "scope"
    assert not bad, bad
    print("all contradiction checks passed")


def test_contradiction():
    run()


if __name__ == "__main__":
    run()
