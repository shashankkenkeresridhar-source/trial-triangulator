"""P3c/P3d regression test on a tiny synthetic database (no models, no network; runs in a second).

Reproduces the three problems seen in the real P3 output (results/p3_retrieval/examples.md) and checks the fixes:
  1. a "Sources of Funding" / "Disclosures" chunk outranking real evidence  -> back-matter is not searchable
  2. the registry results chunk with the HR not found for "EMPEROR-Preserved ... hazard ratio",
     because the chunk never contains the trial name                           -> trial context header + trial focus
  3. a two-trial comparison returning evidence for only one trial            -> coverage guarantee
P3d (second real run) made the test harder, because the P3c version passed here but not on real data:
  2b. publications about the trial repeat "primary outcome ... hazard ratio" and outrank the registry chunk
      in BM25; the registry outcome is split in two chunks and the HR line sits in the second one
                                                                              -> Evidence Frame ranking
  3b. an FDA chunk that names BOTH trials must not count as "the DAPA-HF evidence"  -> trial-specific lists

    python -m pytest tests/test_p3c_retrieval.py -q      (or: python tests/test_p3c_retrieval.py)
All texts below are INVENTED for the test; they are not corpus content and not evaluation queries.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.retrieval.bm25 import BM25  # noqa: E402
from src.retrieval.engine import RetrievalEngine, is_backmatter  # noqa: E402
from src.storage.db import connect  # noqa: E402
from src.utils.config import load_config  # noqa: E402

LONG_TITLE = ("EMPagliflozin outcomE tRial in Patients With chrOnic heaRt Failure With Preserved Ejection Fraction "
              "and a long official registry title that goes on (EMPEROR-Preserved)")

DOCS = [  # doc_id, source_type, title, trial_ids, [(heading, text)]
    ("registry:NCT03057951", "registry", LONG_TITLE, "NCT03057951", [
        ("Study overview", "Trial: (NCT03057951). Phase 3 trial of empagliflozin versus placebo in heart failure."),
        ("Results: primary outcome: Time to First Event of Adjudicated CV Death or HHF",
         "Outcome measure (primary): time to first event of adjudicated cardiovascular death or adjudicated "
         "hospitalisation. Description: events were adjudicated by a committee. Number analysed: 2997 | 2991."),
        ("Results: primary outcome: Time to First Event of Adjudicated CV Death or HHF",
         "Empagliflozin: 415 | Placebo: 511. Statistical analysis (Empagliflozin vs Placebo): Hazard Ratio (HR) 0.79 "
         "(95% CI 0.69 to 0.90); p-value <0.001; method Regression, Cox."),
    ]),
    ("registry:NCT03036124", "registry", "Study to Evaluate the Effect of Dapagliflozin on the Incidence of Worsening "
     "Heart Failure or Cardiovascular Death in Patients With Chronic Heart Failure (DAPA-HF)", "NCT03036124", [
        ("Results: secondary outcome: Time to CV Death", "Outcome measure (secondary): cardiovascular death. Hazard Ratio 0.82."),
    ]),
    ("publication:PMC_A", "publication", "Quality of life and empagliflozin", "NCT03057951", [
        ("Article Information > Sources of Funding",
         "The EMPEROR-Preserved trial primary outcome hazard ratio analyses were funded by the sponsor. Dr Example reports fees."),
        ("Results > Effect on outcomes", "Empagliflozin reduced the primary outcome across baseline quality-of-life groups; "
         "the primary outcome hazard ratio was similar in every tertile, and the primary outcome hazard ratio "
         "per tertile is shown in Table 2 (primary outcome, hazard ratio)."),
        ("Methods > Outcomes", "The primary outcome was the composite primary outcome; hazard ratio estimates for the "
         "primary outcome came from Cox models (hazard ratio, primary outcome)."),
        ("Article Information > Disclosures", "Dr Example reports consulting fees from several companies."),
    ]),
    ("publication:PMC_B", "publication", "Outcomes in DELIVER", "NCT03619213", [
        ("Results > Outcomes", "In DELIVER, cardiovascular death occurred in fewer patients with dapagliflozin; "
                               "cardiovascular death hazard ratio 0.88."),
        ("Discussion", "DELIVER cardiovascular death findings are consistent; cardiovascular death was secondary."),
        ("Results > Subgroups", "DELIVER cardiovascular death in subgroups; cardiovascular death by age."),
    ]),
    ("fda:REVIEW", "fda", "Clinical review", "NCT03036124;NCT03619213", [
        ("14.4 Heart Failure", "DAPA-HF and DELIVER: cardiovascular death in DAPA-HF and DELIVER; compare cardiovascular "
                               "death across DAPA-HF and DELIVER (cardiovascular death table)."),
        ("18 Mechanism of Action", "Figure 3 Kaplan-Meier Curve ........ 37 Figure 4 Subgroups ........ 38 "
                                   "Figure 5 Forest plot ........ 39"),
    ]),
]
ENTITIES = [  # (doc_id, heading, label, canonical) — chunk-level trial mentions like the real NER produces
    ("publication:PMC_B", "Results > Outcomes", "TRIAL", "NCT03619213"),
    ("fda:REVIEW", "14.4 Heart Failure", "TRIAL", "NCT03036124"),
    ("fda:REVIEW", "14.4 Heart Failure", "TRIAL", "NCT03619213"),
]
FRAMES = [  # (doc_id, heading, chunk index within heading, trial, outcome_canonical, outcome_type, source)
    ("registry:NCT03057951", "Results: primary outcome: Time to First Event of Adjudicated CV Death or HHF", 0,
     "NCT03057951", "cv_death_or_hhf", "primary", "registry"),
    ("registry:NCT03036124", "Results: secondary outcome: Time to CV Death", 0, "NCT03036124", "cv_death", "secondary", "registry"),
]


def build(tmp: Path):
    cfg = load_config(overrides={"paths": {"sqlite_db": str(tmp / "t.sqlite"), "index_dir": str(tmp / "index")}})
    conn = connect(tmp / "t.sqlite")
    cid_by, all_by = {}, {}
    for doc_id, stype, title, trials, secs in DOCS:
        conn.execute("INSERT INTO documents (doc_id, source_type, title, trial_ids, meta_json) VALUES (?,?,?,?,?)",
                     (doc_id, stype, title, trials, "{}"))
        for i, (h, t) in enumerate(secs):
            cur = conn.execute("INSERT INTO chunks (doc_id, ord, text, heading) VALUES (?,?,?,?)", (doc_id, i, t, h))
            cid_by[(doc_id, h)] = cur.lastrowid          # last chunk of that heading
            all_by.setdefault((doc_id, h), []).append(cur.lastrowid)
    for doc_id, h, i, trial, oc, otype, src in FRAMES:   # like the pipeline: frame linked to the FIRST chunk
        conn.execute("INSERT INTO frames (trial_id, source_type, doc_id, chunk_id, outcome_canonical, outcome_type) "
                     "VALUES (?,?,?,?,?,?)", (trial, src, doc_id, all_by[(doc_id, h)][i], oc, otype))
    for doc_id, h, label, canon in ENTITIES:
        conn.execute("INSERT INTO entities (chunk_id, doc_id, label, canonical) VALUES (?,?,?,?)",
                     (cid_by[(doc_id, h)], doc_id, label, canon))
    conn.commit()
    eng = RetrievalEngine(cfg, load_dense=False)
    eng.bm25 = BM25(1.5, 0.75)
    eng.bm25.add_many(eng.searchable_chunks())
    return eng, cid_by


def run(tmp: Path) -> None:
    eng, cid = build(tmp)
    searchable = eng.searchable_ids()

    # 1. back-matter and tables of contents are not searchable
    assert cid[("publication:PMC_A", "Article Information > Sources of Funding")] not in searchable
    assert cid[("publication:PMC_A", "Article Information > Disclosures")] not in searchable
    assert cid[("fda:REVIEW", "18 Mechanism of Action")] not in searchable
    assert cid[("publication:PMC_A", "Results > Effect on outcomes")] in searchable
    assert is_backmatter("Results", "a ........ 1 b ........ 2 c ........ 3")
    assert is_backmatter("Article Information > Funding", "text")
    assert not is_backmatter("Results > Effect of funding cuts", "text")   # 'Funding' only as a whole heading segment
    print("1 ok: back-matter excluded")

    # 2. the HR chunk is found for the trial-name query (it never contains the name itself)
    hr = cid[("registry:NCT03057951", "Results: primary outcome: Time to First Event of Adjudicated CV Death or HHF")]
    text = dict(eng.searchable_chunks())[hr]
    assert text.startswith("[EMPEROR-Preserved NCT03057951]"), text[:60]
    q = "EMPEROR-Preserved primary outcome hazard ratio"
    bm = [r.chunk_id for r in eng.search(q, "bm25_expanded", 3)[0]]
    assert hr not in bm[:2], "test data too easy: BM25 alone should put the publications first"
    res, info = eng.search(q, "router", 3)
    assert info["router"]["focus_trials"] == ["NCT03057951"], info["router"]
    assert hr in [r.chunk_id for r in res[:2]], [(r.doc_id, r.heading, r.text[:40]) for r in res]
    print("2 ok: registry HR chunk (2nd chunk of the outcome) in router top 2; bm25 top 2:", bm[:2])

    # 3. a two-trial comparison shows evidence for BOTH trials, even though DELIVER chunks dominate BM25
    res, info = eng.search("compare DAPA-HF and DELIVER on cardiovascular death", "router", 3)
    assert info["router"]["intent"] == "multi_hop"
    assert set(info["router"]["coverage"].values()) == {"NCT03036124", "NCT03619213"}, info["router"]
    docs = {r.doc_id for r in res}
    assert "registry:NCT03036124" in docs and "publication:PMC_B" in docs, docs
    fda_both = cid[("fda:REVIEW", "14.4 Heart Failure")]
    assert fda_both not in info["router"]["coverage"], "a chunk naming both trials must not be the per-trial evidence"
    hres, _ = eng.search("compare DAPA-HF and DELIVER on cardiovascular death", "hybrid", 3)
    print("3 ok: coverage", info["router"]["coverage"], "| hybrid baseline docs:", [r.doc_id for r in hres])


def test_p3c(tmp_path):
    run(tmp_path)


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        run(Path(d))
    print("all P3c checks passed")


def test_explain_rank(tmp_path):
    from scripts.explain_rank import explain
    eng, _ = build(tmp_path)
    out = "\n".join(explain(eng, "EMPEROR-Preserved primary outcome hazard ratio", "registry:NCT03057951", "primary outcome", 3))
    assert "rank per list" in out and "frames" in out and "Hazard Ratio (HR) 0.79" in out
