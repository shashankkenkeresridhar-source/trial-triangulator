# TrialTriangulator: Clinical-Trial Evidence Investigation System

NLP Examination WS2026, SRH Hochschule Heidelberg. Individual submission.

TrialTriangulator investigates questions about 10 clinical trials of SGLT2 inhibitors in heart failure across three
kinds of source:
- the **trial registry** (ClinicalTrials.gov, JSON);
- the **publications** (PubMed Central Open Access, JATS XML);
- the **regulator's review** (Drugs@FDA, PDF).

It extracts structured **Evidence Frames** and compares them rule by rule, to tell a **genuine contradiction** from a
difference in scope, reporting period, entity, terminology or statistic. Every answer separates supported facts,
conflicting evidence, inferences, missing information and uncertainty, with source references. A generated answer is
**verified sentence by sentence** against the sources it cites. Unsupported sentences are removed; if nothing is
supported, the system retrieves again and then abstains.

> Not medical advice: an academic NLP system.

**Documentation:**
- `docs/REPORT.md`: technical report (architecture, rationale, baselines, ablations, failure analysis, recommendations)
- `data/DATASET_CARD.md`: provenance, licences, limitations, how to re-download
- `docs/AI_USAGE_DECLARATION.md` and `AI_USAGE_LOG.md`: AI usage
- `docs/UNDERSTANDING.md`: design notes per phase
- `docs/CHEAT_SHEET.md`: short answers to likely exam questions
- `docs/DEMO_SCRIPT.md`: the demo
- `docs/REFERENCES.md`: references

## 1. Requirement mapping (brief section 4)

| Brief | Component | Location |
|---|---|---|
| 4A Document processing | loaders (JSON, JATS XML, PDF, HTML, TXT), section-aware chunking, document + section classification, SHA-256 + MinHash/LSH dedup, dictionary + spaCy NER, relations (knowledge graph), Evidence Frames, metadata, incremental indexing | `src/ingest/`, `src/storage/` |
| 4B Adaptive retrieval | BM25 (**from scratch**), synonym expansion, dense (sentence-transformers + FAISS), graph, temporal filter, RRF (**from scratch**), intent-driven router with per-trial and Evidence-Frame lists | `src/retrieval/` |
| 4C Transformer NLU | fine-tuned DistilBERT intent classifier vs rule router and TF-IDF + LR; DeBERTa-v3 NLI cross-encoder; NER/relation extraction | `src/nlu/`, `scripts/train_intent.py` |
| 4D Multi-step retrieval | planner: per-trial decomposition, structured lookup, combination; single vs decomposed ablation | `src/triangulate/planner.py` |
| 4E Contradictions | rule-ordered frame comparison (entity → measure/terminology → scope → period → reporting → consistent → genuine contradiction); five-section answers | `src/triangulate/contradiction.py`, `src/app/backend.py` |
| 4F Self-evaluating generation | template / local Qwen2.5 generator on numbered sources; verifier (citation, numbers, trial names, NLI advisory); retry with larger k; abstention; independent verifier evaluation | `src/llm/`, `src/verification/`, `scripts/eval_verifier.py` |
| 4G Resource-constrained optimisation | model size, chunk size, retrieval depth, embedding model, exact vs HNSW, context length, latency | `scripts/run_experiments.py`, `results/p9/` |
| 5 Evaluation | 53 test + 15 dev queries with reference answers and evidence; metrics, baselines, ablations, failure analysis | `eval/`, `results/`, `docs/REPORT.md` |
| 6 Application | Streamlit: upload, investigate (answer + verification + evidence), evidence inspector, compare retrievers, triangulation, corpus & evaluation | `app/streamlit_app.py` |

## 2. Quick start: run the app from the prepared data (macOS / Linux, Python 3.11)

The database, indexes and the fine-tuned intent model are build products, not committed. For the demo they come
as one archive, `demo_data.tgz`, made on the Data Lab (see §5). Without it, rebuild everything (§3).

```bash
git clone https://github.com/shashankkenkeresridhar-source/trial-triangulator.git
cd trial-triangulator
# uv (fast; recommended):
uv venv --python 3.11 && source .venv/bin/activate && uv pip install -r requirements.txt
# or plain venv:  python3.11 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
tar -xzf /path/to/demo_data.tgz          # -> data/processed/ and models/intent_distilbert/
python -m scripts.warmup                 # downloads/loads all models once, runs one query, prints READY
streamlit run app/streamlit_app.py       # opens http://localhost:8501
```
- `requirements.txt` is pinned for macOS arm64; on Linux, `requirements-linux.txt` + PyTorch (see `scripts/setup_datalab.sh`).
- **No API key is needed.** The generator is a local Qwen2.5-1.5B-Instruct, about 3 GB, downloaded on first use.
- Without the LLM, choose `template` in the sidebar, or run `python -m scripts.warmup --no-llm`.

## 3. Rebuild everything from the original sources

```bash
cp .env.example .env                                   # set NCBI_EMAIL (required by NCBI for automated access)
python -m scripts.fetch_corpus                         # registry JSON, PMC OA XML, FDA PDFs -> data/raw/ (not committed)
python -m scripts.build_corpus_db --rebuild            # 4A pipeline -> data/processed/triangulator.sqlite (+ report)
python -m scripts.build_index --rebuild --models all   # BM25 + dense indexes (MiniLM, bge-small, PubMedBERT)
python -m scripts.train_intent                         # 4C: fine-tune DistilBERT + baselines -> models/, results/p6_intent/
python -m eval.build_eval                              # evaluation set (snippets checked against the DB)
```
Data provenance, licences and known gaps: `data/DATASET_CARD.md`.

## 4. Evaluation and experiments (all results committed under `results/`)

```bash
python -m eval.check_registry_answers                  # reference registry numbers vs the raw registry JSON
python -m scripts.eval_verifier --split dev            # verifier on corrupted claims; decides NLI gate vs advisory (dev)
python -m scripts.eval_verifier --split test           # reported only
python -m scripts.run_experiments all                  # 4G + section 5: retrieval, indexing, chunks, decomposition, generation
python -m scripts.p7_check && python -m scripts.p8_check --generators template hf:Qwen/Qwen2.5-1.5B-Instruct   # dev checks
```

| Output | Contents |
|---|---|
| `results/p9/report_retrieval.md` | strategies, router ablations, embedding models, depth, CIs |
| `results/p9/report_generation.md` | context grid, model size, latency |
| `results/p9/report_indexing.md`, `report_chunks.md`, `report_decomposition.md` | indexing, chunk size, decomposition |
| `results/p8_verifier/` | verifier evaluation + `nli_decision.json` |
| `results/p6_intent/` | intent classifier vs baselines |

**Protocol:** test queries are never used for training, prompting or tuning; every choice is made on the dev split.

**Verifying the reference answers (student):** `eval/VERIFICATION_CHECKLIST.md`, then
`python -m eval.mark_verified --by "Name" T01 …`. Rebuilds keep the marks unless the item changed.

**Tests:**
```bash
python tests/test_p3c_retrieval.py
python tests/test_contradiction.py
python tests/test_p7d_frames.py
python tests/test_verifier.py
python tests/test_app.py
```

## 5. Development on the Data Lab server (JupyterHub)

The home folder is wiped at every server restart; only `~/vault` persists. Repository, venv, uv and the Hugging Face
cache therefore live in `~/vault`.
```bash
cd ~/vault && git clone <repo> && cd trial-triangulator
bash scripts/setup_datalab.sh            # first time: uv, Python 3.11, torch for the server's GPU, pinned deps
source scripts/datalab_env.sh            # every session: env vars, HF_HOME=~/vault/.hf, venv
```
- Use the GPU image ("PyTorch (LLM Focus)") for training and generation experiments.
- The app can't be opened through the Jupyter proxy on this server, so the demo runs on a laptop.
- Archive for the laptop: `tar -czf demo_data.tgz data/processed models/intent_distilbert results/p8_verifier/nli_decision.json`

## 6. Repository layout
```
app/                Streamlit app                       configs/   default.yaml, corpus.yaml, domain_terms.yaml
src/ingest/         4A loaders, chunking, dedup, NER, frames   src/retrieval/  4B BM25, dense, graph, temporal, router
src/nlu/            4C intent, NLI                      src/triangulate/   4D planner, 4E contradiction engine
src/llm/            4F generator + cache                src/verification/  4F verifier
src/app/            app back end (testable)             scripts/   fetch, build, train, experiments, checks, warmup
eval/               evaluation set + tools              results/   all measured results (committed)
cache/llm/          generator response cache (committed) docs/     report, cards, declaration, notes
data/               DATASET_CARD.md (raw/processed not committed)  tests/  regression and app tests
```

## 7. AI usage
Developed with AI assistance (Anthropic Claude). Phase log: `AI_USAGE_LOG.md`. Declaration:
`docs/AI_USAGE_DECLARATION.md`.
