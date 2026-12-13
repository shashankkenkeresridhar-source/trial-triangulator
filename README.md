# TrialTriangulator: Clinical-Trial Evidence Investigation System

NLP Examination WS2026, SRH Hochschule Heidelberg. Individual submission.

TrialTriangulator investigates a small set of clinical trials by comparing three independent kinds of source for each one: the **trial registry** (ClinicalTrials.gov, JSON), the **scientific publication** (PMC Open Access, JATS XML) and the **regulator's review** (Drugs@FDA, PDF). It extracts structured *Evidence Frames* (population, intervention, comparator, outcome, timepoint, statistic, value, source) and compares them slot by slot. That way it can tell a **genuine contradiction** apart from a difference in reporting period, trial arm, analysis population, terminology or statistic type. Every answer separates supported facts, conflicting evidence, inferences, missing information and uncertainty, cites its sources, and is checked by a verifier before it is shown.

> **Status: P0 (project skeleton).** Sections marked *TBD* are filled in phase by phase.
> Not medical advice: this is an academic NLP system.

## 1. Requirement mapping (brief Section 4)

| Brief | Component | Location | Status |
|---|---|---|---|
| 4A Intelligent document processing | JSON/XML/PDF/HTML/TXT loaders, normalisation, section-aware chunking, doc & section classifier, SHA-256 + MinHash/LSH dedup, NER + relations, Evidence Frames, incremental indexing | `src/ingest/`, `src/storage/` | TBD (P2) |
| 4B Adaptive retrieval | BM25 (from scratch, incremental), dense + FAISS Flat/HNSW, graph retrieval, temporal parser, synonym expansion, RRF (from scratch), intent-driven router | `src/retrieval/` | TBD (P3, P6) |
| 4C Transformer NLU | fine-tuned DistilBERT intent classifier vs TF-IDF+LR, DeBERTa NLI cross-encoder, biomedical semantic similarity | `src/nlu/` | TBD (P6) |
| 4D Multi-step retrieval | query planner (Claude + rule fallback), intermediate evidence, Python arithmetic, single-pass vs multi-step ablation | `src/reasoning/planner.py` | TBD (P7) |
| 4E Contradiction & evidence intelligence | slot-by-slot frame comparison (terminology → period → entity → scope → statistic/unit), NLI, five-section answers | `src/reasoning/contradictions.py` | TBD (P7) |
| 4F Self-evaluating generation | claim splitting, numeric/NLI/citation/coverage checks, accept / re-retrieve / abstain, independent verifier evaluation | `src/verification/` | TBD (P8) |
| 4G Resource-constrained optimisation | chunk size, k, embedding model, Flat vs HNSW, context length, LLM size, per-stage latency, peak RAM | `experiments/`, `results/` | TBD (P9) |
| 5 Evaluation | 50+ verified test queries, dev set, retrieval + answer metrics, baselines, ablations, failure analysis | `eval/`, `results/` | TBD (P5, P9) |
| 6 Application | Streamlit: upload, investigate, evidence inspector, compare retrievers, triangulation view | `app/` | TBD (P4) |
| 6 AI usage declaration | | `AI_USAGE_LOG.md`, `docs/AI_USAGE_DECLARATION.md` | in progress |

## 2a. Setup on the Data Lab server (Linux; main development machine)

Use the **PyTorch (LLM Focus)** image for the first setup, so the CUDA build of PyTorch is installed. The same `.venv` then also works on the CPU image.

```bash
cd ~/trial-triangulator
bash scripts/setup_datalab.sh          # uv + Python 3.11 venv + matching torch + pinned deps
source .venv/bin/activate
cp .env.example .env                    # then edit .env in the JupyterLab editor
python -m scripts.check_env
```

## 2b. Setup on macOS (Apple Silicon, zsh; backup demo machine)

Requirements: **Python 3.11**, Git. Optional: [Ollama](https://ollama.com) (local LLM mode), an Anthropic API key (Claude mode). Without either, the system still runs in extractive mode.

```zsh
git clone <REPO_URL> trial-triangulator && cd trial-triangulator

python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt

cp .env.example .env
open -e .env          # set NCBI_EMAIL; optionally ANTHROPIC_API_KEY, NCBI_API_KEY, OPENFDA_API_KEY

# optional, for local-LLM mode and the model-size experiment
ollama pull qwen2.5:0.5b-instruct
ollama pull qwen2.5:1.5b-instruct

python -m scripts.check_env            # expect: 0 FAIL (writes results/hardware.json)
```

## 3. Reproduce the dataset
*TBD (P1):* fetch scripts rebuild `data/raw/` from `data/manifest.csv`. Details in `data/DATASET_CARD.md`.

## 4. Build the index
*TBD (P2/P3):* `python -m scripts.build_index --config configs/default.yaml`

## 5. Run the application
*TBD (P4):* `streamlit run app/streamlit_app.py`

## 6. Run the evaluation
*TBD (P9):* `python -m eval.run_all --config configs/default.yaml` writes all metrics, tables and plots to `results/`.

## 7. Zero-key examiner mode
With `llm.provider: auto` the system uses Claude if `ANTHROPIC_API_KEY` is set, otherwise Ollama, otherwise extractive answers. LLM responses produced during development are cached in `cache/llm/` (committed), so the reported results can be re-run without an API key.

## 8. Repository layout
```
configs/default.yaml   all settings          scripts/   check_env, fetch_*, build_index
data/                  DATASET_CARD, manifest src/       ingest, retrieval, nlu, reasoning, verification, llm, storage, utils
app/                   Streamlit UI          eval/      queries, dev queries, verifier set, metrics, run_all
experiments/           4G experiments        results/   CSVs, plots, hardware.json (committed)
cache/llm/             LLM response cache    docs/      brief PDF, UNDERSTANDING.md, REFERENCES.md, report/
```

## 9. AI usage
Developed with AI assistance (Anthropic Claude). Every phase is logged in `AI_USAGE_LOG.md`; the formal declaration is in `docs/AI_USAGE_DECLARATION.md` (P10).
