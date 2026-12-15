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
- **Architecture:** section 1 below
- `docs/REPORT.md`: technical report (architecture, rationale, baselines, ablations, failure analysis, recommendations)
- `data/DATASET_CARD.md`: provenance, licences, limitations, how to re-download
- `docs/AI_USAGE_DECLARATION.md` and `AI_USAGE_LOG.md`: AI usage
- `docs/UNDERSTANDING.md`: design notes per phase
- `docs/CHEAT_SHEET.md`: short answers to likely exam questions
- `docs/DEMO_SCRIPT.md`: the demo
- `docs/REFERENCES.md`: references

## 1. Architecture

### 1.1 Overview

```mermaid
flowchart LR
    subgraph SRC["Sources (24 documents)"]
        R["Registry records<br/>ClinicalTrials.gov JSON (10)"]
        Pub["Publications<br/>PMC Open Access XML (12)"]
        F["FDA reviews<br/>Drugs@FDA PDF (2)"]
    end

    subgraph A["A · Document processing (offline, incremental)"]
        L["Load + normalise<br/>JSON / XML / PDF"] --> CL["Section classification<br/>back-matter removal"]
        CL --> CH["Chunking<br/>256 words, overlap 32"]
        CH --> DD["Deduplication<br/>SHA-256 + MinHash/LSH"]
        DD --> NER["Entities + relations<br/>dictionary + spaCy"]
        NER --> FR["Evidence Frames<br/>PICO + time + statistic"]
    end

    subgraph ST["Storage"]
        DB[("SQLite<br/>documents, chunks,<br/>entities, frames")]
        IDX[("BM25 index<br/>FAISS flat (MiniLM)")]
        KG[("Knowledge graph<br/>trial–drug–sponsor–outcome")]
    end

    subgraph Q["Query time"]
        IN["C · Intent<br/>fine-tuned DistilBERT"] --> RT["B · Router<br/>BM25 + dense + graph +<br/>per-trial + frame lists → RRF"]
        RT --> PL["D · Planner<br/>one sub-query per trial"]
        PL --> TR["E · Triangulation<br/>ordered rules + NLI"]
        TR --> GEN["F · Generator<br/>template → Qwen2.5"]
        GEN --> VER["F · Verifier<br/>citation · numbers · trials"]
        VER -->|"nothing supported:<br/>retry k×2, then abstain"| RT
    end

    UI["Streamlit app<br/>investigate · compare · upload · inspect"]

    R & Pub & F --> L
    FR --> DB
    CH --> IDX
    NER --> KG
    UI -->|question| IN
    DB & IDX & KG --> RT
    VER -->|"verified answer +<br/>facts · conflicts · inferences ·<br/>missing · uncertainty"| UI
    UI -->|"upload (incremental)"| L
```

### 1.2 Components

| Stage (brief §4) | What it does | Code |
|---|---|---|
| **A** Document processing | Loads 3 formats, classifies sections, removes back-matter, chunks, removes exact and near duplicates, extracts entities, relations, metadata and Evidence Frames; new documents are added incrementally (no rebuild) | `src/ingest/` (`loaders`, `pdf_text`, `classify`, `backmatter`, `chunking`, `dedup`, `entities`, `frames`, `pipeline`), `src/storage/db.py` |
| **B** Retrieval | BM25 and reciprocal rank fusion (both written from scratch), dense retrieval (MiniLM + FAISS flat), knowledge graph, temporal filter; a router chooses the weights from the question's intent and adds per-trial and Evidence-Frame lists | `src/retrieval/` (`bm25`, `dense`, `graph`, `temporal`, `router`, `engine`) |
| **C** Language understanding | Intent classification (fine-tuned DistilBERT, baselines: rules and TF-IDF + LR), NLI contradiction detection (DeBERTa-v3-small), NER + relation extraction | `src/nlu/` (`intent`, `intent_data`, `nli`), `src/ingest/entities.py` |
| **D** Multi-step reasoning | Splits a question naming several trials into one sub-question per trial, gathers evidence per trial (incl. structured registry lookup), then combines | `src/triangulate/planner.py`, `src/app/backend.py` |
| **E** Triangulation | Compares Evidence Frames with ordered rules: entity → measure/terminology → scope → reporting period → reported differently → consistent → genuine contradiction → unexplained; output in five sections with source references | `src/triangulate/contradiction.py` |
| **F** Generation + verification | Template generator (default) or local Qwen2.5 (0.5B/1.5B/3B) on numbered sources; the verifier checks every sentence against the cited **original** text (citation, numbers, trial names; NLI advisory); retry with larger k, then abstain | `src/llm/generate.py`, `src/verification/verifier.py` |
| **G** Resource experiments | Model size, chunk size, retrieval depth, embedding model, exact vs HNSW, context length, latency; every choice made on dev | `scripts/run_experiments.py`, `results/p9/` |
| Application | Streamlit UI over the same backend | `app/streamlit_app.py`, `src/app/backend.py` |
| Evaluation | 53 test + 15 dev queries with reference answers and evidence; verifier evaluation on corrupted claims | `eval/`, `scripts/eval_verifier.py` |

### 1.3 One question through the system

1. **Intent:** DistilBERT labels the question (exact, semantic, temporal, relational, multi-hop, …).
2. **Retrieve:** the router weights BM25, dense and graph results, adds one list per named trial and an
   Evidence-Frame list, and fuses them with RRF.
3. **Plan:** a question naming two or more trials is split into one sub-question per trial.
4. **Triangulate:** the Evidence Frames found are compared rule by rule, so that, for example, DELIVER HR 0.82
   (full analysis set) vs 0.83 (LVEF < 60 % subpopulation) is labelled a scope difference, not a contradiction.
5. **Generate and verify:** the answer is written from numbered sources; each sentence is checked against the cited
   original text. Unsupported sentences are removed; if none is supported, retrieval is repeated with k × 2
   (up to two times), then the system abstains and lists what is missing.

Configuration: `configs/default.yaml` (chunking, retrieval weights, verifier, generator, planner). Design rationale,
measured results and failure analysis: `docs/REPORT.md`.

## 2. Requirement mapping (brief section 4)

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

## 3. Quick start: run the app from the prepared data (macOS / Linux, Python 3.11)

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

## 4. Rebuild everything from the original sources

```bash
cp .env.example .env                                   # set NCBI_EMAIL (required by NCBI for automated access)
python -m scripts.fetch_corpus                         # registry JSON, PMC OA XML, FDA PDFs -> data/raw/ (not committed)
python -m scripts.build_corpus_db --rebuild            # 4A pipeline -> data/processed/triangulator.sqlite (+ report)
python -m scripts.build_index --rebuild --models all   # BM25 + dense indexes (MiniLM, bge-small, PubMedBERT)
python -m scripts.train_intent                         # 4C: fine-tune DistilBERT + baselines -> models/, results/p6_intent/
python -m eval.build_eval                              # evaluation set (snippets checked against the DB)
```
Data provenance, licences and known gaps: `data/DATASET_CARD.md`.

## 5. Evaluation and experiments (all results committed under `results/`)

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

## 6. Development on the Data Lab server (JupyterHub)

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

## 7. Repository layout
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

## 8. AI usage
Developed with AI assistance (Anthropic Claude). Phase log: `AI_USAGE_LOG.md`. Declaration:
`docs/AI_USAGE_DECLARATION.md`.
