"""P7d regression checks on sentences taken from the corpus (FDA review of DAPA-HF, registry title of EMPULSE).
Every check failed before P7d. Run: python tests/test_p7d_frames.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.ingest.entities import DictionaryTagger, canonical_outcome
from src.ingest.frames import text_frames

T = DictionaryTagger({})
DAPA = ["NCT03036124"]


def frames(txt):
    return {f.value: f for f in text_frames(txt, T.tag(txt), "d", "fda", DAPA, T)}


sens = ("The treatment effect observed with dapagliflozin continued to be statistically significant after the following "
        "prespecified sensitivity analyses for the primary endpoint were performed: x Deaths adjudicated as undetermined "
        "were excluded from the primary endpoint but treated as censoring events (HR 0.72, 95% CI 0.63, 0.83; p-value < 0.0001).")
f = frames(sens)[0.72]
assert f.outcome_canonical == "primary_endpoint" and f.scope == "sensitivity", (f.outcome_canonical, f.scope)

nyha = ("Higher Rate of Cardiovascular Death in Dapagliflozin Arm in NYHA Class III Subgroup. A subgroup analysis of the "
        "primary composite endpoint by NYHA class demonstrated a lower magnitude of treatment effect in NYHA class III/IV "
        "(HR 0.90; CI 0.74, 1.09) compared to NYHA class II (HR 0.63; CI 0.52, 0.75) patients.")
fs = frames(nyha)
for v in (0.90, 0.63):
    assert fs[v].outcome_canonical == "primary_endpoint" and fs[v].scope == "subgroup", (v, fs[v].outcome_canonical, fs[v].scope)

real = frames("Dapagliflozin reduced cardiovascular death (HR 0.82; 95% CI 0.69-0.98).")[0.82]
assert real.outcome_canonical == "cv_death" and real.scope == "overall"      # a real CV-death estimate stays CV death

title = "Change From Baseline in Log-transformed N-Terminal Pro-Brain Natriuretic Peptide (NTproBNP) Area Under the Curve (AUC) Over 30 Days of Treatment"
assert canonical_outcome(title, T)[0] == "nt_probnp", canonical_outcome(title, T)
assert canonical_outcome("What was the effect of empagliflozin on stroke", T)[0] == "stroke"
assert canonical_outcome("Did empagliflozin cause more serious side effects than placebo", T)[0] == "serious_adverse_events"
# placeholder -> registry primary only when the registry has exactly one primary outcome
import sqlite3
from types import SimpleNamespace
from src.ingest.pipeline import Ingestor
from src.triangulate.contradiction import triangulate
c = sqlite3.connect(":memory:")
c.execute("CREATE TABLE frames(trial_id, outcome_canonical, outcome_type, method)")
c.executemany("INSERT INTO frames VALUES (?,?,?,?)", [
    ("A", "cv_death_or_worsening_hf", "primary", "registry_structured"), ("A", "primary_endpoint", "", "regex_sentence"),
    ("B", "kccq_tss", "primary", "registry_structured"), ("B", "six_min_walk", "primary", "registry_structured"),
    ("B", "primary_endpoint", "", "regex_sentence")])
Ingestor.resolve_primary_placeholders(SimpleNamespace(conn=c))
assert dict(c.execute("SELECT trial_id, outcome_canonical FROM frames WHERE method='regex_sentence'")) == \
    {"A": "cv_death_or_worsening_hf", "B": "primary_endpoint"}

# without a registry frame the overall result is the anchor, not the subgroup one (DELIVER total events 0.77 vs 0.68)
base = {"trial_id": "T", "outcome_canonical": "x", "statistic_type": "rate_ratio", "method": "regex_sentence"}
g = triangulate([base | {"value": 0.68, "ci_low": 0.5, "ci_high": 0.94, "scope": "subgroup", "source_type": "publication", "doc_id": "p"},
                 base | {"value": 0.77, "ci_low": 0.67, "ci_high": 0.89, "scope": "overall", "source_type": "fda", "doc_id": "f"}], None)
assert g[0]["anchors"][0]["value"] == 0.77
print("all P7d frame checks passed")

# P7e: scope per estimate (DAPA-HF iron paper, PMC9508991), worst-case sensitivity, lower-case fragment
iron = ("The beneficial effect of dapagliflozin, compared with placebo, on the primary end point (hazard ratio, 0.74 [95% CI, "
        "0.65-0.85] in the trial overall) was consistent in patients with (hazard ratio, 0.74 [95% CI, 0.58-0.92]) and without "
        "(hazard ratio, 0.81 [95% CI, 0.63-1.03]) iron deficiency (interaction P =0.59).")
sc = {(f.value, f.ci_low): f.scope for f in text_frames(iron, T.tag(iron), "d", "publication", DAPA, T)}
assert sc == {(0.74, 0.65): "overall", (0.74, 0.58): "subgroup", (0.81, 0.63): "subgroup"}, sc
iron2 = ("The effect of dapagliflozin on the primary outcome was consistent in iron-deficient compared with iron-replete patients "
         "(hazard ratio, 0.74 [95% CI, 0.58-0.92] versus 0.81 [95% CI, 0.63-1.03]; P -interaction=0.59).")
assert {f.scope for f in text_frames(iron2, T.tag(iron2), "d", "publication", DAPA, T)} == {"subgroup"}
wc = ("x A “worst case scenario” analysis that considered patients censored before PACD, including those censored due to "
      "non-CV death, as having experienced the composite endpoint (HR 0.85, 95% CI 0.74, 0.96; p-value = 0.0103)")
assert frames(wc)[0.85].scope == "sensitivity", frames(wc)[0.85].scope
frag = ("The primary composite endpoint of CV death or\n\na HF event (hospitalization for HF or urgent HF visit) was 16.3% versus "
        "21.2% in dapagliflozin versus placebo group with a HR 0.74 (95% CI 0.65, 0.85), p<0.0001 in favor of dapagliflozin.")
print("fragment ->", frames(frag)[0.74].outcome_canonical)
print("all P7e scope checks passed")

# P7f: subgroup phrase at the start of a sentence covers every estimate after it (DELIVER HFimpEF, PMC9800271)
hf = ("In participants with HFimpEF, dapagliflozin reduced the primary composite outcome (hazard ratio (HR) = 0.74, 95% confidence "
      "interval (CI) = 0.56-0.97), first worsening heart failure events (HR = 0.84, 95% CI = 0.61-1.14), cardiovascular death "
      "(HR = 0.62, 95% CI = 0.41-0.96) and total worsening heart failure events (rate ratio = 0.68, 95% CI = 0.50-0.94) to a "
      "similar extent as for individuals with an EF consistently >40%.")
sc = {f.value: f.scope for f in text_frames(hf, T.tag(hf), "d", "publication", ["NCT03619213"], T)}
assert set(sc.values()) == {"subgroup"} and len(sc) == 4, sc
# a cut-off sentence at a chunk start gives no frame (the overlap means the full sentence is in the previous chunk)
cut = ("those censored due to non-CV death, as having experienced the composite endpoint (HR 0.85, 95% CI 0.74, 0.96; p-value = 0.0103)")
assert not text_frames(cut, T.tag(cut), "d", "fda", DAPA, T)
# the iron sentence still splits overall / subgroup / subgroup
assert {(f.value, f.ci_low): f.scope for f in text_frames(iron, T.tag(iron), "d", "publication", DAPA, T)} == \
    {(0.74, 0.65): "overall", (0.74, 0.58): "subgroup", (0.81, 0.63): "subgroup"}
from src.triangulate.contradiction import compare
b0 = {"trial_id": "T", "outcome_canonical": "x", "statistic_type": "hazard_ratio", "method": "regex_sentence", "source_type": "publication"}
assert compare(b0 | {"value": 0.74, "ci_low": 0.65, "ci_high": 0.85, "scope": "overall"},
               b0 | {"value": 0.74, "ci_low": 0.58, "ci_high": 0.92, "scope": "subgroup"}, None)["category"] == "scope"
print("all P7f checks passed")

# P7g: prognostic associations are not treatment effects; FDA "the composite endpoint" = the primary composite
for txt in ["For NT-proBNP, we observed a strong monotonic risk gradient, with those in the top fifth (>=4097 pg/mL) having a "
            "HR of 3.52 (95% CI 2.69-4.59) as compared to those in the bottom fifth (<=970 pg/mL).",
            "A doubling of ET-1 from baseline to 12 months was associated with an HR, for the primary composite of 3.23 (95% CI, 2.18-4.79)."]:
    assert not text_frames(txt, T.tag(txt), "d", "publication", DAPA, T), txt[:40]
drug = "Dapagliflozin was associated with a lower risk of the primary outcome (HR 0.74; 95% CI 0.65-0.85)."
assert text_frames(drug, T.tag(drug), "d", "publication", DAPA, T)          # a drug effect worded as an association stays
wc_full = ("x A \\u201cworst case scenario\\u201d analysis that considered patients censored before PACD, including those censored due to "
           "non-CV death, as having experienced the composite endpoint (HR 0.85, 95% CI 0.74, 0.96; p-value = 0.0103)").encode().decode("unicode_escape")
f85 = frames(wc_full)[0.85]
assert f85.outcome_canonical == "primary_endpoint" and f85.scope == "sensitivity", (f85.outcome_canonical, f85.scope)
sec = "The composite endpoint of CV death or HHF was reduced (HR 0.75; 95% CI 0.65-0.85)."
assert frames(sec)[0.75].outcome_canonical == "cv_death_or_hhf"              # "composite endpoint OF ..." is not the primary
print("all P7g checks passed")

# P8b: line breaks inside the key phrases (as in the FDA PDF text)
wc_nl = wc_full.replace("the composite endpoint", "the composite\nendpoint").replace("worst case", "worst\ncase")
f = frames(wc_nl)[0.85]
assert f.outcome_canonical == "primary_endpoint" and f.scope == "sensitivity", (f.outcome_canonical, f.scope)
print("all P8b whitespace checks passed")
