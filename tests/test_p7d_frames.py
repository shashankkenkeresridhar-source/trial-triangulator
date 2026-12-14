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
