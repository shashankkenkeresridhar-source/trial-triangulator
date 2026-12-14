# CLAUDE.md: standing rules for this repository

Read this file and `docs/NLP_Examination_WS2026.pdf` (the official exam brief) before any work.
Every requirement in brief Sections 4A–4G, 5 and 6 is mandatory. **The PDF overrides this file wherever the two disagree.**

## Context
- **TrialTriangulator**: an individual NLP exam project (WS2026, SRH Hochschule Heidelberg). Domain: healthcare research. It triangulates clinical-trial evidence across registry (JSON), publication (JATS XML) and regulator (PDF) sources.
- **Deadline: live examination Tuesday 10:00 (a ~40-hour sprint starting Sunday evening).** Prioritise a clean, working, fully evaluated MVP. Cut only corpus size and experiment-grid depth, never a mandatory requirement.
- The student mostly reads, runs and explains AI-written code (5–10 min live demo + Q&A). Code must be simple, modular and well-commented.
- **Development machine: university Data Lab server** (JupyterHub, Linux). **Only `~/vault` persists; the home folder is wiped on every restart.** The repo lives in `~/vault/trial-triangulator`; uv, Python, caches and Hugging Face models live in `~/vault/.uv` and `~/vault/.hf` (`source scripts/datalab_env.sh` every session). Two images are used:
  - "PyTorch (LLM Focus)": GPU node, NVIDIA A6000 48 GB, 32-core AMD EPYC, 256 GB RAM, 10 credits/hour
  - "Data Analysis (No GPU)": CPU only, 32-core AMD EPYC, 256 GB RAM, 5 credits/hour
  The project uses its own `.venv` (uv-managed Python 3.11, set up by `scripts/setup_datalab.sh`), never the image's preinstalled packages, so it runs on both images. torch uses CUDA when a GPU is present, CPU otherwise.
- **Backup demo machine:** MacBook Air M2, 8 GB, macOS (`requirements.txt`). Code must keep working there (CPU/MPS, extractive or Claude mode).
- English documents only. Any LLM allowed, including paid APIs.
- **Workflow:** code is written by Claude in the Claude app and delivered as files; the student uploads them to the server, runs the given commands and pastes the output back.
- Submission: accessible individual GitHub repo link via eCampus (source code + working app, dataset/access instructions, technical documentation + evaluation results, AI usage documentation, README with installation and execution instructions).

## Ground rules (non-negotiable)
1. **Never fabricate** data, metrics, models, licences or citations. Every report number comes from a script in this repo, saved in `results/` with a timestamp and config hash. Report failures honestly.
2. **Verify before use**: confirm that every model, dataset, API and library exists and check its licence/terms. Log it in `docs/REFERENCES.md` with the URL and date.
3. **Phase by phase.** After each phase stop and give: (a) what was built, (b) exact zsh commands + expected output, (c) what the student must check by eye, (d) deviations. Wait for OK.
4. **Living docs, updated every phase:** `AI_USAGE_LOG.md` (prompts, generated components, verification, corrections) and `docs/UNDERSTANDING.md` (plain-English explanation of each component and of the underlying operations of external frameworks used, e.g. FAISS Flat/HNSW, DeBERTa cross-encoder, MinHash/LSH, SQLite; rejected alternatives; weaknesses; 3–5 likely examiner Q&As).
5. **Strict eval separation**: test queries are never used for training, prompting or threshold tuning. Tune on `eval/dev_queries.jsonl` only. Never mark test entries as verified; only the student does.
6. **Personal data**: strip investigator/contact PII from registry JSON at ingestion. Publication authors only in citation metadata, never in indexed text. Document this in `data/DATASET_CARD.md`.
7. **Memory discipline**: free models after use; log peak RAM (psutil) and peak VRAM on GPU. 4G experiments are measured on the Data Lab with the hardware recorded per run. Keep the default configuration runnable on the 8 GB Mac backup.
8. **Reproducibility & zero-key examiner mode**: Python 3.11 venv; `requirements.in` → pinned `requirements.txt` (macOS arm64); `configs/default.yaml` (no magic numbers); shared logging (`src/utils/logging_setup.py`); fixed seeds. All LLM calls are cached on disk in `cache/llm/` (committed). Unseen examiner queries must work without an API key: `llm.provider: auto` falls back Claude → Ollama → extractive when `ANTHROPIC_API_KEY` is unset.
9. **Git**: commit after every phase. Never commit `.env`, raw downloads, model weights or `.venv`.
10. **Session & credits**: the server can be stopped at any time, so run long jobs with `nohup` or `tmux`, logging to `logs/`, and commit + push at every checkpoint. Credits reset weekly (Sunday midnight). Until Sunday 24:00: GPU-heavy work and pre-download all models. From Monday 00:00: 200 credits until Tuesday 10:00, so do one planned GPU window, use the CPU image otherwise, stop the server when idle, and keep ≥20 credits for the demo.

## Fixed decisions (change only with the student's approval)
| Area | Decision |
|---|---|
| Corpus | SGLT2 inhibitors in heart failure (approved 2026-12-13): EMPEROR-Reduced, EMPEROR-Preserved, DELIVER, EMPULSE, DETERMINE-Reduced/-Preserved, EMPERIAL-Reduced/-Preserved + DAPA-MI (deliberate missing-publication case). ≤2 OA papers per trial. See `configs/corpus.yaml`. |
| Sources / formats | ClinicalTrials.gov API v2 (JSON); PMC Open Access Subset via official NCBI services (JATS XML, licence per article); Drugs@FDA approval-package review PDFs. UI upload also accepts HTML/TXT. |
| Central structure | Evidence Frame: `trial_id \| population/analysis_set \| intervention (arm/dose) \| comparator \| outcome \| timepoint/cutoff \| statistic_type \| value \| CI \| p \| unit \| source_ref (doc, section/page, char offsets)` |
| Storage | SQLite (metadata, entities, relations, frames, claims) + files on disk + FAISS |
| From scratch | BM25 (incremental updates + full maths docstrings) and Reciprocal Rank Fusion |
| Fine-tuned (4C) | `distilbert/distilbert-base-uncased` query-intent classifier (exact, semantic, temporal, relational, multi_hop, unanswerable) on ~300–400 template-generated clinical queries, disjoint from eval (cosine overlap check > 0.85). Baseline: TF-IDF + Logistic Regression. |
| NLI | `cross-encoder/nli-deberta-v3-small` |
| LLM | Provider abstraction: Claude API · Ollama Qwen2.5 instruct 0.5B / 1.5B · extractive. Graceful fallback without a key. |
| UI | Streamlit |

## Phase status
| Phase | Content | Status |
|---|---|---|
| P0 | Setup: venv, pinned deps, config, logging, CLAUDE.md, .gitignore, .env.example, check_env → results/hardware.json | done |
| P0b | Data Lab setup: `scripts/setup_datalab.sh`, `requirements-linux.txt`, CUDA-aware check_env | done (0 FAIL on A6000 node) |
| P1 | Done: 24 documents (10 registry, 12 publications, 2 FDA reviews), DAPA-HF added; EMPEROR-Reduced FDA review verified as not published (known gap); EMPEROR-Preserved review (SUPPL-33) exists, re-checked with PDF fallback in P2 | done |
| P2 | Ingestion (4A) done on the real corpus (24 docs); P2.1 fixes (classifier masking, composite outcomes, GPE noise, trial fallback, overview section, s033 gap); P3b outcome map (14/14 primary outcomes correct) | done |
| P3 | Retrieval (4B): `src/retrieval/` (BM25 from scratch, dense+FAISS, graph, temporal, RRF, router), `scripts/build_index.py`, `scripts/compare_retrievers.py`; P3c: back-matter excluded, trial context header, per-trial focus + coverage; P3d: Evidence Frame ranking, trial-specific lists, graph doc membership, registry frame→chunk link fix, explain_rank | done (P3d run reviewed; tuning stops, P9 decides on dev set) |
| P3e | Trial id↔name swap fixed (DETERMINE, EMPERIAL pairs) + `scripts/check_trial_names.py` (runs before every DB build) | done (10/10 ok) |
| P3f | Cross-trial twins stay searchable; no entities/frames/relations from back-matter; Dapa/Empa synonyms | DB + index rebuild pending |
| P5 | 53 test + 15 dev queries drafted from the DB (`eval/draft_items.py` → `eval/build_eval.py`), checklist, raw-registry cross-check, `mark_verified` (student only) | drafted; **student verification pending** |
| P4 | Streamlit UI: `app/streamlit_app.py` + `src/app/backend.py` (Investigate, Compare, Evidence inspector, Upload with incremental indexing, Triangulation preview, Corpus & evaluation); `tests/test_app.py` | built, tested headless on the real DB (BM25+graph); Data Lab headless ok; runs on the Mac (Data Lab has no proxy: demo on the Mac). P4b: registry-only facts, sibling analyses, text frames as candidates |
| P6 | NLU (4C): intent data (`src/nlu/intent_data.py`, 84 templates, ~400 q), overlap check vs eval, template-held-out validation; rule router vs TF-IDF+LR vs fine-tuned DistilBERT (`scripts/train_intent.py`) | baselines run in sandbox; DistilBERT GPU run pending |
| P7 | Planner (4D, `src/triangulate/planner.py`), contradiction engine (4E, `src/triangulate/contradiction.py`), NLI (`src/nlu/nli.py`), frame fixes (direction, win ratio, CI level, scope, total-event outcomes, outcome per estimate, nearest trial), Investigate with 5 sections + Triangulation tab; `tests/test_contradiction.py`, `scripts/p7_check.py` (dev queries only) | done on the server (P7–P7f dev checks; P7g fixes ship with P8) |
| P8–P8c | Generator (`src/llm/generate.py`: template baseline + local Qwen2.5 0.5B/1.5B, cache/llm), verifier (`src/verification/verifier.py`: citation, numbers, trial names, NLI; retry with larger k; abstain), `backend.answer()`, Answer section in the app, independent verifier evaluation with ablation (`scripts/eval_verifier.py`), dev check (`scripts/p8_check.py`); P7g frame fixes | done; NLI advisory (decided on dev) |
| P9 | `scripts/run_experiments.py`: retrieval strategies + router ablations + embedding models + depth, exact vs HNSW, chunk size, decomposition ablation, generation (context grid on dev, model size template/0.5B/1.5B/3B on dev+test); results/p9/ | done on the server (results/p9/, 2026-12-14) |
| P10 | auto generator (dev-chosen), warmup script, REPORT.md, DATASET_CARD.md, AI_USAGE_DECLARATION.md, DEMO_SCRIPT.md, CHEAT_SHEET.md, README | written; student fills [TO FILL IN] parts, verifies eval items, fresh-clone test on the Mac, tag v1.0 |

## Conventions
- Run everything from the repo root as modules: `python -m scripts.<name>`, `python -m eval.run_all --config configs/default.yaml`.
- Every results file records a timestamp and `config_hash(config)` from `src/utils/config.py`.
