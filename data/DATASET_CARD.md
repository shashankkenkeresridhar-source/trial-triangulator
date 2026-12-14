# Dataset card: SGLT2 inhibitors in heart failure (TrialTriangulator corpus)

## Purpose
A small, lawfully reusable corpus for investigating whether different sources about the same clinical trial agree:
the trial **registry**, the **publications** and the **regulator's review**. It is built for evidence triangulation
and contradiction analysis, not for clinical decisions. **Not medical advice.**

## Contents (24 documents; 1,051 searchable chunks after deduplication and back-matter removal)
| Source | Format | Count | What it contributes |
|---|---|---|---|
| ClinicalTrials.gov API v2 | JSON | 10 registry records | design, eligibility, dates, sponsor, outcome definitions, posted results (structured) |
| PubMed Central Open Access subset (NCBI E-utilities) | JATS XML | 12 publications (PMC8599073, PMC8599078, PMC8763045, PMC9890225, PMC9800271, PMC9815819, PMC9311476, PMC8938265, PMC11472896, PMC6774309, PMC9508991, PMC10212584) | primary and secondary analyses, subgroups, prespecified and post-hoc analyses |
| Drugs@FDA review packages (located via openFDA) | PDF | 2 reviews: NDA 202293 Orig1s020 (DAPA-HF), Orig1s026 (DELIVER, with label text) | regulator's re-analyses, sensitivity analyses, label |

Trials (NCT → name, checked against the registry titles before every build by `scripts/check_trial_names.py`):
NCT03057977 EMPEROR-Reduced · NCT03057951 EMPEROR-Preserved · NCT03619213 DELIVER · NCT04157751 EMPULSE ·
NCT03877224 DETERMINE-Preserved · NCT03877237 DETERMINE-Reduced · NCT03448406 EMPERIAL-Preserved ·
NCT03448419 EMPERIAL-Reduced · NCT03036124 DAPA-HF · NCT04564742 DAPA-MI.

## Provenance and access (how to rebuild it)
The raw files are **not** in the repository. They are re-downloaded from the official APIs:
```
cp .env.example .env            # set NCBI_EMAIL (NCBI asks automated users for a contact address)
python -m scripts.fetch_corpus  # reads configs/corpus.yaml, writes data/raw/{registry,publications,fda}/
python -m scripts.build_corpus_db --rebuild && python -m scripts.build_index --rebuild --models all
```
- Registry: ClinicalTrials.gov API v2, one request per NCT id.
- Publications: PMC Open Access subset only, through the NCBI E-utilities / OA services, which are the permitted automated routes. Up to 2 per trial, chosen from a discovery list of publications linked to each NCT id (`scripts/discover_candidates.py`, `configs/corpus.yaml`).
- FDA: Drugs@FDA approval-package PDFs located through openFDA metadata. Each "no review" gap was checked by hand on the Drugs@FDA application page.
- The source URL, licence and ingestion time of every document are stored in the database (`documents` table: `url`, `licence`, `added_at`).

## Licences and terms
- **ClinicalTrials.gov:** US National Library of Medicine; public record; NLM is acknowledged as the source.
- **PMC Open Access:** reuse according to each article's own licence (Creative Commons variants, recorded per article in `documents.licence`). Only the OA subset is used. The texts are processed and cited, not redistributed in the repository.
- **FDA review PDFs:** US federal government works. openFDA metadata is CC0.
- **MeSH terms** (synonyms): NLM, used under its terms (source acknowledged).

## Personal data
- No patient-level data: trial results are aggregate.
- Registry contact names, e-mails and phone numbers are stripped at ingestion (checked: no e-mail or phone values remain).
- Author lists, affiliations, acknowledgements and reference lists are classified as back-matter. They are not indexed and produce no entities or relations.

## Scope and known limitations
- **10 trials and 2 drugs** in one indication. Results do not generalise to other domains without new dictionary terms.
- **Deliberate gaps** (the system must report them as missing information):
  - DAPA-MI has no open-access publication.
  - EMPEROR-Reduced has no FDA review on Drugs@FDA.
  - The EMPEROR-Preserved FDA review (NDA 204629 SUPPL-33) has machine-readable text only on its cover pages; the review body has no usable text layer (text quality 0.03 with pypdf and pdfminer.six). It is excluded rather than indexed as unreadable text; OCR would be needed.
- **Publication selection:** capped at 2 per trial. Secondary analyses (subgroups, regions, HRQoL, biomarkers) dominate, which is useful for scope conflicts but not a systematic review.
- **FDA label tables** mix several trials (e.g. DECLARE, DAPA-CKD) in one table. Numbers from those rows are deliberately not extracted.
- **Snapshot:** registry records change over time. The corpus reflects the download dates stored in the database.

## Evaluation data
`eval/queries.jsonl` (53 test) and `eval/dev_queries.jsonl` (15 dev). Each item has the query, its type, the reference
answer, reference values, verbatim evidence snippets with source links, the expected behaviour and its verification
status. The items were drafted with AI assistance from the corpus and verified by the student against the original
sources (`eval/VERIFICATION_CHECKLIST.md`).
