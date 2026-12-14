"""P8 verifier unit checks (no model needed). Run: python tests/test_verifier.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.ingest.entities import DictionaryTagger
from src.llm.generate import Source
from src.verification.verifier import Verifier, split_claims

T = DictionaryTagger({})
S = {"S1": Source("S1", "registry:NCT03036124", "Results: primary outcome",
                  "Hazard Ratio (HR) 0.74 (95% CI 0.65 to 0.85); p-value <0.0001. Dapagliflozin reduced the risk.",
                  ["NCT03036124"], "fact"),
     "S2": Source("S2", "registry:NCT03619213", "Results: primary outcome", "Hazard Ratio (HR) 0.82 (95% CI 0.73 to 0.92)",
                  ["NCT03619213"], "fact")}
v = Verifier(T, None)
ok = v.check_claim("In DAPA-HF the primary outcome HR was 0.74 (95% CI 0.65-0.85) [S1].", S)
assert ok.supported and ok.checks == {"citation": True, "numbers": True, "entities": True}, ok
assert not v.check_claim("In DAPA-HF the primary outcome HR was 0.71 (0.65-0.85) [S1].", S).supported           # number
assert not v.check_claim("In DELIVER the primary outcome HR was 0.74 (0.65-0.85) [S1].", S).supported           # trial
assert not v.check_claim("In DAPA-HF the primary outcome HR was 0.74 (0.65-0.85).", S).supported                # uncited
assert not v.check_claim("In DAPA-HF the HR was 0.74 [S9].", S).supported                                      # unknown id
assert v.check_claim("DELIVER: HR 0.82 (0.73 to 0.92) [S2].", S).supported
assert v.check_claim("The 6MWD did not change [S1].", S).kind == "connective"                                   # "6" of 6MWD is no number
# absence claims: accepted only if the missing check found the gap
assert v.check_claim("No result was found for DAPA-HF on stroke.", S, missing_text="No extracted result for DAPA-HF (NCT03036124) on stroke.").supported
assert not v.check_claim("No result was found for DELIVER on stroke.", S, missing_text="No extracted result for DAPA-HF (NCT03036124) on stroke.").supported
res = v.verify_answer("DAPA-HF: HR 0.74 (0.65 to 0.85) [S1]. DELIVER: HR 0.90 (0.73 to 0.92) [S2].", list(S.values()), [])
assert res["n_supported"] == 1 and res["n_unsupported"] == 1 and "0.90" not in res["shown_answer"]
assert split_claims("DAPA-HF HR was 0.74 [S1]. DELIVER HR was 0.82. [S2] The rest is context.") == \
    ["DAPA-HF HR was 0.74 [S1].", "DELIVER HR was 0.82. [S2]", "The rest is context."]
print("all verifier checks passed")
# P8c: qualitative statements need a citation
q = v.check_claim("Yes, the drug helped people whose heart still pumped normally.", S)
assert q.kind == "qualitative" and not q.supported
assert v.check_claim("Dapagliflozin reduced the risk in this trial population overall [S1].", S).supported
print("all P8c verifier checks passed")
# P10e: count/date questions are not answered with effect estimates
from src.llm.generate import answer_type, template_answer
assert answer_type("How many participants were randomised in NCT03036124?") == "count"
assert answer_type("When did DELIVER complete?") == "date"
assert answer_type("What LVEF threshold was required for enrolment in EMPEROR-Reduced?") is None
assert answer_type("EMPULSE NT-proBNP change at day 30") is None
inv = {"query": "How many participants were randomised in NCT03036124?", "missing": ["No extracted participant or event count for DAPA-HF."],
       "facts": [{"_sid": "S1", "trial": "DAPA-HF", "outcome id": "egfr", "estimate": "hazard ratio 0.71", "scope": "overall"}]}
assert "hazard ratio" not in template_answer(inv, []) and template_answer(inv, []).startswith("The sources do not contain")
print("all P10e answer-type checks passed")
