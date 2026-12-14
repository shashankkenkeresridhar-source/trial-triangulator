# AI Usage Log

One entry per phase, feeding the AI usage declaration required by brief Section 6.
Tools: Anthropic Claude (in the Claude app; later Claude Code in VS Code).

---

## P0: Project setup (2026-12-13)

**What I asked**
- Reviewed the exam brief with the AI and asked it to list ambiguities and ask me rather than assume.
- Rejected a friend's prompt (different domain, Windows setup) and asked for an original design. Chose the healthcare-research domain (clinical-trial evidence triangulation) from three options the AI proposed.
- Asked the AI to turn the agreed design into a phased build plan (P0–P10) and to execute P0.

**What the AI generated**
- Folder layout, `configs/default.yaml`, `src/utils/config.py` (config loading, overrides, config hash), `src/utils/logging_setup.py`, `scripts/check_env.py` (libraries, torch + MPS, faiss index types, spaCy, `.env` keys, optional Claude ping, Ollama, hardware → `results/hardware.json`).
- `requirements.in` and a pinned `requirements.txt` resolved with `uv` for macOS arm64 / Python 3.11, prebuilt wheels only.
- `CLAUDE.md`, `README.md` skeleton, `.gitignore`, `.env.example`, this log, `docs/UNDERSTANDING.md`, `docs/REFERENCES.md`.

**How it was verified**
- By the AI (Linux test environment, Python 3.11): the lock resolves for macOS arm64 from wheels only; config, logging and `check_env` ran; all non-torch libraries imported; spaCy NER ran; faiss exposes both index types. The torch / sentence-transformers / accelerate stack could **not** be test-run there (CPU-torch download blocked), so it is verified by `check_env` on my Mac.
- Data-source terms and model existence (ClinicalTrials.gov, PMC OA, openFDA, MeSH, NLI and embedding models, Qwen2.5 Ollama tags) were checked on the official pages on 2026-12-13; see `docs/REFERENCES.md`.
- By me: `python -m scripts.check_env` on my Mac (Apple M2, 8 GB RAM), 14 Dec 2026: 32 checks, 0 FAIL, 0 WARN. `HF_HUB_OFFLINE=1 python -m scripts.warmup` prints READY, so all models load from the local cache.

**What was corrected**
- On my Mac, check_env first crashed with `KeyError: 'ollama'` and `KeyError: 'claude'`: checks left over from before the switch to local Qwen. I made both skip when not configured and created `.env` (commit 90bc1fc).

---

## P0b: Move to the university Data Lab server (2026-12-13)

**What I asked**
- Moved development from my 8 GB MacBook to my university Data Lab (JupyterHub) because of memory limits and network access to the data sources. Asked the AI to plan the use of credits (weekly reset) and of GPU vs CPU images.
- Chose to have the AI write the code in the Claude app while I run it on the server and paste back the output.

**What the AI generated**
- `scripts/setup_datalab.sh`: installs uv, a Python 3.11 `.venv`, the PyTorch build matching the server's NVIDIA driver (CPU fallback), the pinned dependencies; saves `results/env_freeze_linux.txt`.
- `requirements-linux.txt` (pinned for Linux x86_64 / Python 3.11, torch excluded on purpose).
- `scripts/check_env.py` extended for NVIDIA CUDA (device name, VRAM) and Linux CPU detection.
- Updated `CLAUDE.md` (hardware, workflow, credit rules) and README (Data Lab setup).

**How it was verified**
- By the AI: the Linux lock resolves from prebuilt wheels; the setup script's steps 1–3 (system info, uv, Python 3.11 venv) ran in its test environment; step 4 (PyTorch download) could not be tested there because download.pytorch.org is blocked in its sandbox.
- By me: ran `setup_datalab.sh` and `check_env` on the Data Lab: 32 checks, 0 FAIL, 2 WARN (no Anthropic key, Ollama not installed); NVIDIA RTX A6000 active, torch 2.15.0+cu132 (2026-12-13).

**What was corrected**
- Nothing recorded. The 2 WARNs are expected: no Anthropic key and no Ollama, because neither is used.

---

## P1a: Candidate discovery (2026-12-13)

**What I asked**
- A script that measures, for several candidate evidence spaces, which trials have registry results, an open-access publication and an FDA review, so I can choose the trials from data.

**What the AI generated**
- `src/utils/http.py` (rate-limited, retrying, caching HTTP client), `configs/evidence_spaces.yaml` (3 candidate spaces + filters), `scripts/discover_candidates.py`.

**How it was verified**
- By the AI: an offline test with simulated API responses (filtering by phase/size/results, closed vs open-licensed article, FDA review before/after trial completion) produced the expected table. Real API behaviour is verified by running it on the Data Lab.
- By me: I ran discover_candidates on the Data Lab (13 Dec, 19:47) and read `results/p1_discovery/summary.md`. Trials with all three source types: SGLT2 heart failure 10 (of 12), GLP-1 weight management 9 (of 30), DOAC atrial fibrillation 7 (of 15).

**What was corrected**
- Licence display changed to show the licence URL instead of only its type.

---

## P1 decision + P1b: corpus download (2026-12-13)

**What I asked**
- Reviewed the P1a table with the AI. Chose the SGLT2 / heart-failure space: 10 of 12 trials had all three source types, the FDA reviews are recent text PDFs, and the space contains natural scope/entity/statistic differences. Approved 8 trials + DAPA-MI as a deliberate "missing publication" case, with a maximum of 2 papers per trial.
- Asked for a download script that strips personal data and confirms each FDA review mentions the trial.

**What the AI generated**
- `configs/corpus.yaml`, `scripts/fetch_corpus.py` (registry download + PII removal, publication scoring, FDA review discovery + text matching, manifest, dataset card, corpus report).

**How it was verified**
- By the AI: a simulated end-to-end run (fake records containing names/emails/phones; shared paper; FDA table-of-contents page; generated PDFs) confirmed that the PII was removed, the shared paper was stored once, and the review was matched via the sponsor study number while lowercase "deliver" was ignored.
- By me: I read `results/p1_corpus/corpus_report.md` (final run, 13 Dec): 10 trials, all with registry results; 24 documents (10 registry, 12 publications, 2 FDA reviews). DAPA-MI has no open-access publication (deliberate gap). All empagliflozin FDA PDFs were excluded: s033 needs OCR, the others name none of the corpus trials. I did not separately spot-check registry JSON files for personal data.

**What was corrected**
- Trial-name matching changed to case-sensitive after the AI noticed that DELIVER and DETERMINE are ordinary English words.
- First real run (2026-12-13 21:05): 20 documents, but only 1 FDA review matched (DELIVER). Diagnosis with the AI: the script had selected the OLDEST review documents (openFDA document dates are posting dates, not approval dates) and included combination products (empagliflozin + metformin). Fix: single-ingredient applications only, efficacy supplements first, newest first, cap raised to 12 PDFs per drug; every considered submission is listed in the report.
- The first run showed that DAPA-HF (NCT03036124), the pivotal dapagliflozin trial, has posted results and 54 PubMed links but was missed by the P1a search. Added to the corpus; its open-access papers are now discovered directly from its registry record.
- Second run: DAPA-HF and DELIVER reached 3/3 (dapagliflozin reviews SUPPL-20 and SUPPL-26 matched via NCT id, sponsor study id and name). Empagliflozin still 0 matches. The AI checked the Drugs@FDA page for NDA 204629: the HFpEF supplement (SUPPL-33, 02/24/2022) has a review PDF, which our run had downloaded but not matched, so the text matching was at fault; the HFrEF supplement (SUPPL-26, 08/18/2021) has no published review at all. Fix: PDF text is normalised before matching (Unicode dashes, soft hyphens, names and study ids broken over lines), excluded PDFs now show diagnostic counts, and the EMPEROR-Reduced gap is recorded as a verified "known gap" in `configs/corpus.yaml`, the report and the dataset card.

---

## P2: Ingestion (2026-12-13)

**What I asked**
- The full ingestion pipeline for requirement 4A (loaders, chunking, classification, duplicates, NER/relations, Evidence Frames, incremental indexing). I also reported two problems from the Data Lab: the home folder is wiped on every restart (only `~/vault` persists), and `distilbert-base-uncased` returns 404 on the Hub.

**What the AI generated**
- `src/ingest/` (normalize, pdf_text, loaders, chunking, dedup, classify, entities, frames, pipeline), `src/storage/db.py`, `configs/domain_terms.yaml`, `scripts/build_corpus_db.py`.
- Vault-persistent setup: `scripts/datalab_env.sh` (source every session), `scripts/setup_datalab.sh` updated, README section 2a rewritten.
- Model id changed to `distilbert/distilbert-base-uncased`; `pdfminer.six` added as a fallback PDF extractor; both lock files regenerated.

**How it was verified**
- By the AI: a synthetic end-to-end corpus (2 registry records with results, 2 JATS articles with an author name and a reference list, 2 generated FDA-style PDFs, 1 byte-identical PDF copy) plus an uploaded TXT note. Checked: all formats parsed; the identical PDF and a repeated upload were skipped by the hash check; a re-run skipped all unchanged documents; near-duplicates were linked; the author name and reference list were not indexed; table row-text was correct; registry and text frames had the right trial, outcome, value and CI; classifiers were evaluated with documents held out.
- The AI also confirmed (via public press releases) that FDA approved empagliflozin for HF regardless of ejection fraction on 24 Feb 2022 based on EMPEROR-Preserved, i.e. NDA 204629 SUPPL-33 is the EMPEROR-Preserved review, so it is NOT a known gap; the earlier non-match is treated as a PDF text-extraction problem.
- By me: I ran P2 on the real corpus on the Data Lab; the report is `results/p2_ingestion/report.md`. I did not compare frames with the source documents by hand at this stage; frame errors were found later, in P5 and P7.

**What was corrected (found by the synthetic tests)**
- The odds-ratio abbreviation "OR" matched the word "or"; composite outcomes were reduced to one component; spaCy ORG/DATE noise; PDF line breaks were treated as sentence ends; header/footer removal deleted real sentences in short documents; cross-validation folds without a class; duplicate frames from duplicate chunks; MinHash reloading failed with datasketch 2.0 (scheme must be explicit).

---

## P2.1 fixes + P3: Retrieval (2026-12-13, late evening)

**What I asked**
- I ran P2 on the real corpus (24 documents; PII check: 10 registry files, no email/phone values) and asked the AI to review the report critically, fix what it found, and build P3 (retrieval).

**What the AI found in my real P2 report and fixed (P2.1)**
- Shortcut learning in the document-type classifier (top features "farxiga", "dapagliflozin") → masking of drug/trial names and numbers.
- DAPA-HF's primary outcome mislabelled `cv_death` → new synonyms ("hospitalization due to HF", "urgent HF visit") and composite rules.
- spaCy GPE noise ("kansas city" from the KCCQ name) → GPE dropped.
- FDA text frames without a trial → chunk-level trial fallback.
- 3-word registry chunks → merged "Study overview" section.
- EMPEROR-Preserved FDA review unreadable (text quality 0.03, both extractors) → recorded as a technical known gap.
- New report table: registry primary outcome → canonical id, for checking by eye.

**What the AI generated (P3)**
- `src/retrieval/`: `text.py` (tokeniser), `bm25.py` (BM25 from scratch, incremental, per-term explanations), `dense.py` (sentence-transformers + FAISS Flat/HNSW with id mapping), `graph.py` (entity/relation retrieval with one-hop expansion), `temporal.py` (calendar filter vs in-trial timepoints), `router.py` (RRF from scratch + rule-based router), `engine.py` (six strategies).
- `scripts/build_index.py` (incremental index build, timings, memory), `scripts/compare_retrievers.py` (side-by-side comparison, development examples only).

**How it was verified**
- By the AI: all six strategies ran on a synthetic database (with a hashing stand-in encoder, because PyTorch can't be installed in its sandbox). Graph expansion (drug → trials, population → trials), the router decisions and reasons, the date filter and an incremental BM25 update were checked. The BM25 worked example was computed by hand and reproduced exactly by the code (1.797 / 0.974 / 0).
- By me: I ran build_index and compare_retrievers on the Data Lab and sent the results for review (see the next section). Outputs: `results/p3_retrieval/index_build.json` and `examples.md`.

**What was corrected**
- See the P2.1 list above.

---

## P3b: Outcome-mapping fixes from the real registry titles (2026-12-13, 23:40)

**What I asked**
- Checked the new "registry primary outcome → canonical id" table on the real corpus together with the AI. 5 of 14 rows were wrong.

**What was wrong and why**
- EMPEROR-Reduced/-Preserved → `hhf` instead of `cv_death_or_hhf`: "Cardiovascular (CV) Death", the bracketed abbreviation broke the phrase.
- DAPA-HF, DELIVER → `cv_death_or_hhf` instead of `cv_death_or_worsening_hf`: "…or Urgent Visit" was not in the term map.
- EMPERIAL-Reduced → none: "Distance Walked in 6 Minutes" missing.
- DETERMINE KCCQ-PLS → none: "Kansas-City … Questionnaire-Physical Limitation", words glued with hyphens.
- DAPA-MI → none: "Hierarchical Primary Composite", an extra word in the phrase.

**Fix**
- Term map extended. KCCQ split into subscales (TSS, PLS, CSS, OSS), because different subscales are different outcomes (a scope difference, not a contradiction).
- Outcome canonicalisation matches three versions of a title (original, without bracketed abbreviations, with hyphens as spaces) and combines them. Tested on all real titles: 11/11 correct.
- A database `--rebuild` now also deletes the retrieval indexes (chunk ids change). Noisy HTTP logging silenced; a deprecated sentence-transformers call fixed.

**Still to handle (P7):** DELIVER has two primary-outcome analyses (HR 0.82 and 0.83), most likely full population vs a subgroup: a scope difference.

**By me:** I rebuilt the database and indexes on the Data Lab and re-ran the comparison; the final table is in `results/p3_retrieval/examples.md`.

---

## P3c: Retrieval fixes after reviewing the real P3 output (2026-12-14, 00:00)

**What I asked**
- Uploaded `results/p3_retrieval/examples.md` (5 development queries × 6 strategies, real corpus) and asked the AI to review it.

**What the review found**
- Back-matter ranked #1: "Sources of Funding" for the EMPEROR-Preserved HR query; "Disclosures" and an FDA reviewer roster for the HFpEF paraphrase. Disclosures contain author names, which conflicts with the project's privacy claim.
- The EMPEROR-Preserved registry results chunk (the one with the HR) was never retrieved: the trial name was not in the indexed text (title cut at 150 characters before the acronym).
- Multi-trial questions: "compare DAPA-HF and DELIVER" was dominated by one FDA label section; "which trials tested dapagliflozin" listed mostly DETERMINE chunks.
- The lay-language HFpEF query failed for every strategy.

**Fix (AI-written code, reviewed by me)**
- Back-matter and table-of-contents chunks excluded from search (`is_backmatter` in `src/retrieval/engine.py`).
- Trial context header "[name NCT]" added to the indexed text of registry chunks and single/two-trial publications.
- Router only: one trial-restricted BM25 ranking per named trial in the RRF; coverage guarantee (one chunk per trial first) for relational / multi-hop queries. Config: `retrieval.router.trial_filter_weight`, `max_focus_trials`.
- `compare_retrievers --dense-models all` shows dense results of all three embedding models.
- Regression test on invented data: `tests/test_p3c_retrieval.py`.
- Deliberately NOT fixed: the lay-language query (would be fitting one dev query). Kept as a documented failure for P9.

**By me:** I re-ran `build_index --rebuild` and compare_retrievers; the result is in `results/p3_retrieval/examples.md`. The lay-language query still fails, as documented.

---

## P3d: Second review of real retrieval output (2026-12-14, 00:15)

**What I asked**
- Uploaded the new `results/p3_retrieval/examples.md` after P3c and asked for a review.

**What the review found**
- Worked: back-matter gone from all top 5; relational query now shows all 5 dapagliflozin trials; bge-small finds the EMPEROR-Preserved summary for the lay-language query.
- Did not work: the EMPEROR-Preserved registry HR chunk still not in the top 5 (the publications have the same trial header and repeat the query words more often); the DAPA-HF vs DELIVER comparison was "covered" by FDA chunks naming both trials, so the router top 5 was 5 FDA chunks.
- The AI's P3c synthetic test had passed because its data was too easy. The AI rebuilt the test so it fails without the fix (checked by switching the fixes off).

**Fix (AI-written code, reviewed by me)**
- Evidence Frame ranking added to the router (uses the P2 frames); trial-specific per-trial lists; graph counts document membership, not only text mentions.
- Ingestion bug: registry frames were linked to the first chunk of a split outcome, not the chunk with the HR line. Fixed; needs a DB rebuild.
- New failure-analysis script `scripts/explain_rank.py`.

**By me:** I rebuilt the database and ran explain_rank on the EMPEROR-Preserved primary-outcome query; output in `results/p3_retrieval/explain_emperor_preserved_primary_outcome_hazard_ratio.md`.

---

## P3e: Third retrieval review, and a swapped trial-id mapping (2026-12-14, 00:10)

**What I asked**
- Uploaded examples.md and explain_rank output after P3d.

**What the review found**
- P3d worked: the EMPEROR-Preserved registry primary-outcome chunk is now rank 2 (frame: HR 0.79, 95% CI 0.69–0.90); the DAPA-HF vs DELIVER comparison now starts with the DELIVER registry CV-death result.
- Open for P7: rank 1 is a secondary-paper chunk with HR 0.83, very likely a subgroup estimate. Text frames need subgroup/scope information.
- Decision: no more retrieval tuning on 5 development queries; P9 decides on the dev set with metrics.
- **Data bug:** DETERMINE and EMPERIAL ids were swapped in configs/domain_terms.yaml and configs/corpus.yaml. Evidence: the registry overview "(NCT03877237). DETERMINE-reduced", its participant flow 313 = "313 in DETERMINE-Reduced" in the pooled paper; the EMPERIAL design paper lists NCT03448406 as EMPERIAL-Preserved. The AI had written these mappings in P1 without checking them against the registry.

**Fix**
- Both configs corrected. New `scripts/check_trial_names.py` checks every id against its registry acronym/titles; `build_corpus_db` refuses to build on a mismatch. `--fix-reports` corrects DATASET_CARD.md and corpus_report.md.

**By me:** The configs were corrected and the database rebuilt; `build_corpus_db` refuses to build on an id/title mismatch, so the successful rebuild confirms the mapping. On my Mac, check_trial_names cannot check anything, because the raw registry files are only on the Data Lab.

---

## P3f: Review of the P3e rebuild report (2026-12-14, 00:15)

**What I asked**
- Sent screenshots of check_trial_names (10/10 ok), the ingestion report and build_index.

**What the review found**
- The swap fix worked; outcome table correct under the right names.
- Twin trials' identical registry text (DETERMINE arms, EMPERIAL planned outcomes) was marked as duplicate and hidden from search, so a question about one trial could only find its twin's chunk.
- A disclosure sentence still produced a relation (DAPA-HF, mentions_drug, empagliflozin): back-matter was excluded from search but not from extraction.
- Document classifier used "dapa" (registry arm label) as a shortcut feature.

**Fix (AI-written, reviewed by me)**
- Duplicate only if both documents share a trial; cross-trial twins are reported but stay searchable.
- `src/ingest/backmatter.py` shared by ingestion and retrieval; no entities/frames/relations from back-matter.
- "Dapa"/"Empa" added as case-sensitive drug synonyms. Report prints plain labels.

**By me:** I rebuilt the database and re-ran the P2 report (`results/p2_ingestion/report.md`).

---

## P4: Streamlit application (2026-12-14, 00:30)

**What I asked**
- "What about P4 then": build the UI the brief requires (upload, unseen queries, inspect evidence, compare strategies).

**What the AI produced**
- `app/streamlit_app.py` (drawing only) and `src/app/backend.py` (all logic, testable): tabs Investigate, Compare retrievers, Evidence inspector, Upload (incremental indexing), Triangulation (preview), Corpus & evaluation. Extractive mode, no LLM yet; the UI states what comes in P7/P8.
- `tests/test_app.py`: runs the real app headless (Streamlit AppTest) on the database I uploaded.
- SQLite connection now allows cross-thread use (Streamlit threads), guarded by one lock.

**What the AI checked**
- Headless app test passes on my real database (BM25 + graph; no dense models in the AI's sandbox).
- Upload path tested on a copy of the database with an invented TXT note: ingested, linked to DELIVER, frame extracted, searchable at once, re-upload detected as exact duplicate.
- Found while testing: text-extracted FDA frames show wrong outcome labels and no trial, so the triangulation preview shows registry frames by default and text frames only on request (to fix in P7).

**By me:** I ran the app on my Mac; my screenshots of the Compare-retrievers and Investigate tabs were reviewed in P4c and P7b.

---

## P4b: First real use of the app (2026-12-14, 10:00)

**What I did**
- Ran the app on my Mac (Data Lab has no proxy for app ports: 404). Query "the DELIVER hazard ratio one". A second, separate Claude chat reviewed my screenshots and listed four issues: a frame with trial "?", HFimpEF subgroup results tagged as the primary outcome, a total-events rate ratio tagged as the primary composite, and "no gaps detected". It also asked whether the registry 0.83 vs the published 0.82 is a registry/publication difference.

**What the AI found (checked in my database)**
- 0.82 vs 0.83 is not a contradiction: the registry has two primary analyses (full set 0.82; "LVEF <60% Subpopulation" 0.83). Only the 0.83 chunk was retrieved, so it looked like the only result.
- Text-extracted frames mislabel subgroups and outcomes; 16 of 113 have no trial.

**Fix (AI-written, reviewed by me)**
- Investigate tab: only registry frames are "supported facts"; other registry analyses of the same outcome are added and marked "not retrieved"; warnings for several estimates of one outcome and for text-extracted estimates; text frames shown separately as candidates with their sentence. Real extraction fix in P7.

**By me:** I reviewed this fix; the underlying text-frame extraction was fixed later, in P7.

---

## P5: Evaluation set drafted from the corpus database (2026-12-14, 00:40)

**What I asked**
- Uploaded `data/processed/triangulator.sqlite` and asked the AI to draft the evaluation set from my real extracted data, not from memory.

**What the AI produced**
- 53 test + 15 dev queries (`eval/draft_items.py`), each with a reference answer, required numbers, expected behaviour (answer / scope note / flag conflict type / partial / abstain) and verbatim evidence snippets with source links.
- `eval/build_eval.py`: refuses to write unless every snippet exists verbatim in the named document, ids are unique, test and dev queries are distinct, and there are ≥ 50 test items. Writes `eval/queries.jsonl`, `eval/dev_queries.jsonl`, `eval/VERIFICATION_CHECKLIST.md`.
- `eval/check_registry_answers.py`: cross-checks registry numbers against the raw registry JSON (independent of the pipeline).
- `eval/mark_verified.py`: only I run it, after checking an item against the source. (The AI tried to run it once as a test; the tool's safety check blocked that, correctly.)

**Corrections during drafting**
- 8 snippets failed the check (registry uses "95.04% CI"); fixed. One test query too similar to a dev query; rephrased.
- D13 drafted as "unanswerable" was wrong: the safety table lists ischaemic stroke counts. Changed to partial_missing.
- Found 5 extraction problems in the frames (effect direction from group order, rate vs win ratio label, two composite mappings, CI level); logged for P7.

**By me:** I verified 19 of 53 test items by hand (T35–T53) against the original sources, corrected the reference wording, explained the EMPULSE KCCQ item (commit abeca7f) and extended the T44 evidence (cf3b272). The registry cross-check (`results/eval/registry_crosscheck.md`) matches every registry value; the two NOT_IN_REGISTRY rows (T37 total, T45 SBP paper) are publication values, so that is expected.

---

## P6: Fine-tuned intent classifier (brief 4C) (2026-12-14, 10:10)

**What I asked**
- Build P6 while I verify the evaluation set.

**What the AI produced**
- `src/nlu/intent_data.py`: 84 question templates (14 per intent) filled from the domain term map; ~400 questions.
- `scripts/train_intent.py`: removes training questions too similar to any evaluation query (embedding + TF-IDF cosine > 0.85), validates on held-out TEMPLATES, compares rule router vs TF-IDF + LR vs fine-tuned DistilBERT on held-out templates and on the separately written evaluation queries. Excludes conflict items (no intent label) and corpus-gap items (verifier's job), and says so in the report.
- `src/nlu/intent.py`: classifier wrapper and baseline; architecture rationale in the docstring and UNDERSTANDING.md.

**What the AI checked (sandbox, no GPU/transformers)**
- Data generation, overlap check (TF-IDF part; 3 of 402 removed), template split, both baselines run on my database. DistilBERT training not run by the AI.

**By me:** I ran the DistilBERT training on the Data Lab GPU. Result (report §6.3): 0.641 / 0.82 / 0.77, beating both baselines on unseen templates and on the real evaluation queries, at 2.26 ms per query.

---

## P4c: Gap check extended (2026-12-14, 10:15)

**What I reported** (from a second Claude chat reviewing my Mac screenshots): for "which trials used a win ratio", "Missing information" said no gaps although DAPA-MI has no publication; EMPULSE registry vs paper p-values differ (already eval item T47); DELIVER 1.11 appeared only as an FDA estimate (the registry has it labelled "Rate Ratio", eval item T46, fixed in P7).

**Fix (AI-written):** Investigate shows source coverage per trial in the evidence (registry / publications / FDA reviews) and the curated known gaps from configs/corpus.yaml. Tested on my database: the query now shows DAPA-MI with 0 publications and its known-gap note.

**By me:** I reported these gaps from my Mac screenshots (reviewed with a second Claude chat). The fix was tested on my database: DAPA-MI now shows 0 publications with its known-gap note.

---

## P7: Multi-step planner (4D) and contradiction engine (4E) (2026-12-14, 11:00)

**What I asked**: "P7". API decision for P8: use Claude API + local model + cache (AI recommendation, my choice).

**What the AI produced**
- `src/triangulate/planner.py`: decomposes multi-trial / multi-hop questions into one retrieval per trial, combines the frames, and reports coverage of one undecomposed retrieval vs the plan.
- `src/triangulate/contradiction.py`: rule-based categories (entity, different measure, terminology, scope, reporting period, consistent, reporting, genuine contradiction, unexplained difference) + NLI (`src/nlu/nli.py`) as second signal.
- Frame extraction fixes from P5/P4b (direction, win ratio, CI level, scope, total-event outcomes, outcome per estimate, nearest trial). Checked on all 67 registry outcome titles: 6 secondary mappings changed (correct), 14 primary unchanged.
- Investigate tab rebuilt into the five sections of 4E; Triangulation tab uses the engine.
- `tests/test_contradiction.py` (real conflict cases), `scripts/p7_check.py` (dev queries only).

**Decisions the AI flagged**: FDA label table rows not extracted (they mix trials outside the corpus → misattribution); T45 (0.79 vs 0.80) left as a failure instead of adding a case-specific rule.

**AI mistake caught during the work**: a regex written through a Python string turned `\b` into a backspace character; found by testing, and the whole repo was checked for the same error.

**By me:** I rebuilt the database and ran the dev check on the server; the HFimpEF rows are now classified as scope (see P7c, What worked).

**P7b (same session):** a second Claude chat reviewing my Compare-retrievers screenshots found FDA "Patient Counseling Information" text crowding out results for a lay question. These label sections (patient counselling, medication guide, instructions for use) are now excluded from search like other back-matter (kept in the database). Note: the line above about the API decision was written by the AI before I decided; my actual decision: no paid LLM API. Everything runs locally (Qwen2.5 via transformers, with the template generator as baseline), so the system works offline, needs no API key or budget, and the results can be reproduced on a laptop.

---

## P7c: Fixes from the first real P7 dev check (2026-12-14, 11:00)

**What I sent**: rebuild output + `results/p7_triangulation/dev_check.md` (dev queries only).
**What worked**: scope classification of DELIVER 0.82/0.83, HRQoL tertile 0.83, HFimpEF results; EMPULSE reporting difference; DELIVER CV death corroborated by FDA; 14 primary outcomes unchanged; eval rebuilt 53/15.
**What the review found**: a false fact (FDA total-events rate ratio 0.75 shown as DAPA-HF CV death, significant), duplicate conflicts, NT-proBNP result missed for D07, number noise on list questions, a misleading out-of-scope warning (DistilBERT error on D14).
**Fix (AI-written)**: total-events rule for text frames (needs DB rebuild), frame de-duplication, structured registry lookup step for the asked outcome, graph-only answers for list questions, stricter out-of-scope warning. All decided on dev queries.
**By me:** I ran the rebuild and dev check on the server and sent `dev_check.md` for review. I accepted the fixes; my re-run after them is the input for P7d (commit 0bc7da9).

---

## P7d: Fixes from the second dev check (2026-12-14, 11:30)

**What I sent**: `dev_check.md` after P7c (commit 0bc7da9).
**What worked**: D05's false total-events fact is gone; D12 has no duplicate conflicts; the win-ratio list question shows graph links.
**What the review found** (checked against the source sentences in the database): DAPA-HF "CV death" facts HR 0.72 / 0.90 / 0.63 were really a sensitivity analysis and an NYHA subgroup of the *primary composite*; EMPULSE NT-proBNP still missing (registry title spelled "NTproBNP"); stroke / serious-adverse-event questions showed unrelated outcomes; no missing-result line for "compare X and Y on Z"; a subgroup result anchored over the overall one; no graph path for sponsors.
**Fix (AI-written)**: primary-endpoint placeholder resolved from the registry (only if unique), `sensitivity` scope, vocabulary additions, no fall-back to unrelated outcomes, missing check for asked outcomes, anchor ordering, sponsor paths, passages in the check output. Regression test `tests/test_p7d_frames.py` uses the real sentences. Decided on dev queries only.
**By me:** I re-ran the dev check after the P7c fixes and sent it for review. I accepted these fixes; my re-run is the input for P7e (commit 9b11660).

---

## P7e: Fixes from the third dev check (2026-12-14, 11:15)

**What I sent**: `dev_check.md` after P7d (commit 9b11660).
**What worked**: D05 now reports DAPA-HF has no CV-death result; D07 NT-proBNP 0.90 (0.82–0.98); D10 lists the 5 AstraZeneca trials from the graph; D13 reports stroke as missing; the 0.72 sensitivity analysis is explained as scope.
**What the review found** (checked against the stored sentences): DAPA-HF "CV death HR 0.85" is a worst-case sensitivity analysis; D14 shows the iron-deficient subgroup HR as the overall primary-endpoint fact (scope decided per sentence); a sentence fragment labelled the primary composite as worsening HF; D12 never says which result each asked number is.
**Fix (AI-written)**: scope per estimate (overall marker, subgroup wording, P for interaction, sensitivity), fragment joining, number-to-result note, cross-trial inference with text anchors. Regression tests on the real sentences. Dev queries only.
**By me:** I re-ran the dev check after P7d and sent it for review. I accepted these fixes; my re-run is the input for P7f.

---

## P5b: Rebuilding the eval set no longer erases verification (2026-12-14, 11:20)

**What I asked**: was anything in P5 skipped or simplified, and what exactly do I verify?
**What the AI found**: `eval.build_eval` wrote every item back with `verified: false`, and it was in every run sequence since P5. Nothing had been marked yet, so nothing was lost.
**Fix (AI-written)**: marks are kept across rebuilds while the item (query, reference answer, values, behaviour, evidence) is unchanged; a changed item becomes unverified again and is listed. The checklist shows [x] for verified items.
**Disclosed limits of P5 (AI-drafted eval set)**: see docs/UNDERSTANDING.md, "Eval set: what is and is not checked".
**By me:** I asked the question that exposed this bug. My verification marks (T35–T53) are kept in `eval/queries.jsonl` across rebuilds and ticked in the checklist.

---

## P7f: Fourth dev check: a regression from P7e (2026-12-14, 11:30)

**What I sent**: `dev_check.md` after P7e.
**What worked**: D14 now shows DAPA-HF's overall primary result 0.74 (0.65–0.85) as the fact and the iron-deficient 0.74 (0.58–0.92) as a subgroup; D12 states which result each asked number belongs to.
**What the review found**: P7e's per-estimate scope lost the subgroup for later estimates in a sentence → "the DELIVER hazard ratio one" showed a false GENUINE CONTRADICTION (HFimpEF total events 0.68 vs overall 0.77, NLI 0.949) and an unexplained CV-death conflict. The remaining false DAPA-HF facts (CV death 0.85, worsening HF 0.74) came from sentences cut at a chunk start.
**Fix (AI-written)**: subgroup phrase anywhere earlier in the sentence applies; cut-off chunk-start sentences give no frame; same estimate in another population = scope; NLI cannot overrule two results with the same conclusion. Regression tests on the real sentences.
**By me:** I re-ran the dev check after this fix; P8 started once P7 was clean.

---

## P8: Generated answers + verification (4F) (2026-12-14, 12:00)

**What I asked**: P8 after P7 was clean. Decision on the LLM: the AI first recommended "extractive only"; after re-reading the brief (4F "self-evaluating response generation"; 4G "model size, context length, generation latency") it corrected this to a small LOCAL model. **My decision:** local Qwen2.5 (0.5B / 1.5B), no API key; template generator as baseline. Confirmed: I chose a small local model instead of an API because the brief asks for self-evaluating response generation and for reporting model size, context length and latency, which I can only measure for a model I run myself. The template stays as the baseline and as the fallback.
**What the AI generated**: `src/llm/generate.py` (sources from original chunk text, prompt, template baseline, transformers generator, cache), `src/verification/verifier.py` (citation / numbers / trial / NLI checks, absence claims, answer-level decision), `backend.answer()` (retry with larger k, abstain), Answer section in the app, `scripts/eval_verifier.py` (independent evaluation with corrupted reference claims + ablation), `scripts/p8_check.py`, `tests/test_verifier.py`; P7g frame fixes (association estimates, "the composite endpoint", subgroup-only facts).
**Verification by the AI (sandbox, old DB, no NLI, no model)**: unit tests; template answers on dev queries; verifier evaluation found and fixed its own bugs (direction corruption flipped "Reduced" inside "EMPEROR-Reduced"; "6" of "6MWD" read as a number; snippets located in only the first matching chunk).
**Results to check on the server**: `results/p8_verifier/verifier_report.md` (with NLI), `results/p8_answers/dev_answers.md` (template vs Qwen 0.5B).
**By me:** I ran P8 on the server and sent `verifier_report.md` and `dev_answers.md` for review (see P8b).

---

## P8b: Fixes from the first P8 server run (2026-12-14, 12:15)

**What I sent**: verifier table with NLI (test), `dev_answers.md` (template vs Qwen2.5-0.5B).
**What the review found**: NLI as a hard gate raised false alarms on correct sentences from 4/55 to 19/55 (F1 0.965 → 0.935) while catching 3/9 direction flips; Qwen 0.5B abstained on every dev query and used invented citation tags; template answers exposed two source-window bugs; the "composite endpoint" rule never matched the real text (line break).
**Fix (AI-written)**: sentence-level NLI premise; NLI gate vs warning decided on the DEV split by a rule stated in advance; stricter prompt with a worked example; Qwen 1.5B/3B added; source windows anchored on value + CI, one per estimate; whitespace-tolerant frame patterns. Tests added.
**By me:** I ran the second P8 run on the server and sent the dev NLI decision, the test verifier table and the dev answers for template / Qwen 0.5B / 1.5B (see P8c).

---

## P8c + P9: Second P8 run and the experiment script (2026-12-14, 12:30)

**What I sent**: dev NLI decision (advisory: rules F1 0.98 vs 0.914 with NLI), test verifier table, dev answers for template / Qwen 0.5B / 1.5B.
**P8c fixes (AI-written, from DEV outputs only)**: qualitative sentences without a citation are now unsupported (D02 "Yes, the drug helped…" passed unchecked); graph links merged into one source (D03 was rejected although correct).
**P9 (AI-written)**: `scripts/run_experiments.py` for all 4G experiments and section-5 metrics; every choice on dev, test only reported; system frozen before reading test results.
**Seen in the sandbox preview, not fixed on purpose (test items)**: T51/T52 should abstain but get unrelated, correctly cited facts → the verifier checks support, not relevance. Also: T50 (partial_missing) and T51 (abstain) ask structurally the same thing (a source type that is missing for a trial) but have different expected behaviours → *[TO CHECK when verifying T50/T51]*.
**By me:** I ran `scripts/run_experiments.py` on the server. Choices were fixed on dev before I read the test results.

---

## P8c + P9: Second P8 run and the experiment script (2026-12-14, 12:30)

**What I sent**: dev NLI decision (advisory: rules F1 0.98 vs 0.914 with NLI), test verifier table, dev answers for template / Qwen 0.5B / 1.5B.
**P8c fixes (AI-written, from DEV outputs only)**: qualitative sentences without a citation are now unsupported (D02 "Yes, the drug helped…" passed unchecked); graph links merged into one source (D03 was rejected although correct).
**P9 (AI-written)**: `scripts/run_experiments.py` for all 4G experiments and section-5 metrics; every choice on dev, test only reported; system frozen before reading test results.
**Seen in the sandbox preview, not fixed on purpose (test items)**: T51/T52 should abstain but get unrelated, correctly cited facts → the verifier checks support, not relevance. Also: T50 (partial_missing) and T51 (abstain) ask structurally the same thing (a source type that is missing for a trial) but have different expected behaviours → *[TO CHECK when verifying T50/T51]*.
**By me:** I ran `scripts/run_experiments.py` on the server. Choices were fixed on dev before I read the test results.

---

## P10: Final configuration, report, documentation (2026-12-14, 13:30)

**What I sent**: `p9_results.zip` (all P9 reports and per-item results).
**Decisions made on DEV by the AI's pre-stated rules, checked by me**: generator = template first, Qwen 1.5B when the template has nothing (dev value accuracy 0.545 vs 0.455 template); context 3 passages × 300 chars; chunk size 256; MiniLM kept; flat index. I agree. One later change: after the P10e rerun, the same pre-specified dev tie-break chose 6 passages × 1200 characters instead of 3 × 300, and I followed the rule rather than overriding it (see P10g). The generator choice (template first, then Qwen 1.5B) is unchanged.
**What the AI generated**: `auto:` generator with a template fallback when no model can be loaded; float16 on Apple Silicon; `scripts/warmup.py`; `docs/REPORT.md` (all numbers from results/), `data/DATASET_CARD.md`, `docs/AI_USAGE_DECLARATION.md`, `docs/DEMO_SCRIPT.md`, `docs/CHEAT_SHEET.md`, new README; references completed (Qwen licences, DistilBERT, DeBERTa-v3, SBERT, MiniLM, BGE, Qwen2.5 report).
**Corrections during writing**: removed report statements not backed by measurements (parameter totals, index sizes, the content of the T52 answer).
**By me:** Verification status: 19 of 53 test items verified by hand (T35–T53); see P10i.

---

## P10: Final configuration, report, documentation (2026-12-14, 13:30–15:15)

**What I sent**: the P9 results (`6ebdda1`), later a second complete run (`03062cb`, official).
**Decisions made on DEV by rules stated in advance, checked by me**: generator = template first, Qwen 1.5B when the template has nothing (dev value accuracy 0.545 vs 0.455 template); context 3 passages × 300 characters; chunk size 256; MiniLM kept; flat index. I agree. One later change: after the P10e rerun, the same pre-specified dev tie-break chose 6 passages × 1200 characters instead of 3 × 300, and I followed the rule rather than overriding it (see P10g). The generator choice (template first, then Qwen 1.5B) is unchanged.
**What the AI generated**:
- `auto:` generator (template fallback when no model can be loaded); float16 on Apple Silicon; `scripts/warmup.py`;
- `docs/REPORT.md`, `data/DATASET_CARD.md`, `docs/AI_USAGE_DECLARATION.md`, `docs/DEMO_SCRIPT.md`, `docs/CHEAT_SHEET.md`, new README;
- answer-level 4D ablation (`planner.decompose` / `planner.structured_lookup` switches; full plan vs one retrieval vs top-1 passage).

**Checks and corrections**:
- I asked whether everything up to P9 met the brief. The AI listed one unmet requirement (verified reference answers: my task) and four weak points (4D answer dependence, thin answer-quality metric, unchecked references, no fresh-clone test).
- Every added reference and licence was opened and compared on 2026-12-14. Corrected: the BGE paper title ("C-Pack: Packed Resources For General Chinese Embeddings") and the DistilBERT claim ("40% smaller, 60% faster, keeps 97%").
- Removed report statements not backed by measurements (parameter totals, index sizes, the content of the T52 answer).
- Two P9 runs with identical code differed slightly. Cause: Python's per-process string-hash randomisation changes tie order (named trials kept in a set). `03062cb` is the official run; the variance is documented in report §6.4b.

**By me:** I asked for this check against the brief. The unmet requirement (verified reference answers) I did myself: 19 of 53 test items, T35–T53, checked by hand.

---

## P10d: Answer-level 4D result in the report (2026-12-14, 15:00)

**What I sent**: the output of `python -m scripts.run_experiments decomposition` at commit `d57a416`.
**Result**: on 7 multi-trial test questions, every named trial had a supported sentence in the verified answer:
full plan 7/7 (value accuracy 1.0), one retrieval 5/7 (0.75), one passage 4/7 (0.25). On dev (4 questions), full =
one retrieval, and one passage was worse.
**What the AI changed**: report §6.5 and the cheat sheet, with the small-sample caveat. (The sandbox preview had suggested value accuracy might be *lower* with the full plan; the server run did not confirm this.)
**By me:** I ran `python -m scripts.run_experiments decomposition` at commit d57a416 on the server and sent the output; report §6.5 uses these numbers.

---

## P10e: Answer-type check and the Mac default (2026-12-14, 15:30)

**What I found myself on the Mac**: Qwen 1.5B/3B crash (segmentation fault) when loading; cached answers work; the template works. Dev query D06 "How many participants were randomised in NCT03036124?" got four hazard ratios: all "supported", none relevant. I asked whether the template should abstain when no frame matches the asked quantity, and asked for the template as the Mac default.
**What the AI changed**:
- `answer_type()`: count and date questions are not answered with effect estimates; the missing-information section says why.
- On macOS the default generator is the template and no model is loaded on a cache miss (`TT_GENERATOR`, `TT_ALLOW_LLM=1` override).
- Tests added. The first pattern also matched "enrolment" and caught T34 (a threshold question), which was visible in the list of affected eval items. It was narrowed and the change is reported (report §7.3).
**Needs**: one server rerun of `run_experiments generation` and `decomposition` so the report matches the code.
**By me:** I found the Qwen 1.5B/3B segfault and the D06 problem myself on the Mac and asked for the template as the Mac default. The server rerun of generation and decomposition was done afterwards (P10g).

## P10f (2026-12-14): T44 evidence extended after manual verification
- **By me:** verified T44 on ClinicalTrials.gov (NCT03619213): HR 0.82 (0.73–0.92), p 0.0008, full analysis set, 3131 + 3132; HR 0.83 (0.73–0.95), p 0.0085, LVEF < 60%, 2200 + 2172; Baseline Characteristics total 6263. Marked T44 verified.
- **By Claude:** added the results lines (chunks 55, 56) and the enrolment line (chunk 45) to T44's evidence, plus a note that 4372 is a sum. Answer text and values unchanged. REPORT §6 verifier bullet and §7.7 updated. The earlier retrieval, generation and verifier numbers were computed with the original evidence list and are not rerun.

## P10g (2026-12-14): generation numbers from the P10e rerun
- **Run (by me, Data Lab):** `run_experiments generation` and `decomposition` after P10e; no errors in `logs_p10e.txt`. Retrieval, indexing, chunk and decomposition results unchanged from 03062cb.
- **What changed:** the dev context grid. 6 × 1200 and 3 × 300 tie on value accuracy (0.364) and open questions answered (1.0); the fixed tie-break (fewer unsupported sentences, 0.222 vs 0.238) now picks 6 × 1200, where 03062cb picked 3 × 300. Cause: the P10e answer-type check changes the prompts of D06/D14, plus the run-to-run variance of §6.4b.
- **Decision:** the pre-specified dev rule is followed (config changed to 6 passages × 1200 chars), not overridden after seeing the result. Generator choice unchanged (template → 1.5B; computed per item from generation.json, the same computation reproduces the 03062cb values 0.545 / 0.61 / 0.075).
- **By Claude:** REPORT §6.4b, §6.7 table and text, §7.3 measured effect of P10e (template abstains on D06, D14, T03, T25, T37; the 1.5B then answers D06/T03 with a wrong value), §8 config row; CHEAT_SHEET, UNDERSTANDING, DEMO_SCRIPT numbers; configs/default.yaml.
- **By me:** On 14 Dec I compared report §6.7 with `results/p9/report_generation.md` on my Mac (Claude helped compare the screenshots). The context grid and all four generator rows on test match, apart from rounding. The final Template → Qwen 1.5B row (0.634) comes from `generation.json` and is not in that file.

## P10h (2026-12-14): T45 verified, answer made precise
- **By me:** checked T45 on ClinicalTrials.gov (NCT03057951, outcome 1: HR 0.79, 95.03% CI 0.69 to 0.90, p 0.0003, randomised set, 2991 + 2997) and in PMC9890225 (Table 3 "Landmark analysis": 0.80 (0.70, 0.92), 390/2912 vs 468/2881; footnote: only patients with a week-4 SBP measurement and no event before it).
- **By Claude:** T45 answer now names the week-4 landmark analysis; evidence extended (registry numbers analysed, enrolment 5988, paper Table 3 row and footnote). Values unchanged. REPORT §6 verifier bullet and §7.7 updated.

## P10i (2026-12-14): manual verification of T35–T53, reference corrections
- **By me:** verified T35–T53 (19 test items: all multi-hop, conflict and missing-information items) against ClinicalTrials.gov, the PMC papers, the FDA review PDFs and the Drugs@FDA listing for NDA 204629. Decided the labels T50 `partial_missing`, T51 `abstain`, T52 `abstain`. Found: T47 registry p is one-sided; T48 11000 = to be enrolled for ~6100 randomised; T49 adjusted interaction P = 0.031; T53 review body has no text layer although it is not a scan (browser search finds 0 hits for visible body text).
- **By Claude:** reworded T47, T48, T49, T53 (values unchanged) and extended their evidence (all snippets located in the database); T45 as in P10h. Found while checking: the EMPULSE KCCQ "unexplained difference" (1.522 vs 0.67) is two different outcomes (≥10-point improvement vs ≥5-point deterioration) mapped to one outcome key; documented in REPORT §7 and §9, not fixed (seen on test). REPORT status note (19 of 53 verified), §7.7 resolution, dataset card / demo script / understanding notes: "scanned" corrected.
- Numbers in the report were computed before these corrections and are not rerun.


## P10j (2026-12-14, evening): manual verification of 14 more test items

- **By me:** verified T01, T02, T04, T05, T06, T07, T08, T10, T20, T21, T22, T27, T31, T33 against ClinicalTrials.gov (overview and results tabs), checking value, CI level and bounds, p-value, outcome and timepoint, analysis population and direction. Total now 33 of 53. Found two errors and did not fix them, because the test set is frozen: T09's reference says 95% CI but the registry gives 95.03% (values and p correct); T03's query uses sponsor ID D169CE00001, but DELIVER's is D169CC00001, and the wrong ID comes from `configs/domain_terms.yaml` line 12. Both are noted in the checklist. T30 not verified (it would need every trial's primary outcome checked).
- **By Claude (separate chat):** told me what to check on each registry page, compared my screenshots with the reference answers, and wrote the commands for marking items and adding checklist comments. I opened every source page myself and made each tick decision.
