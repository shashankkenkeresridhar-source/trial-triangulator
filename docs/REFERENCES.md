# References

Only resources checked to exist are listed, with how they are used and the date checked.
Papers are added in the phase where they are first used.

## Exam
- NLP Examination WS2026 brief, SRH Hochschule Heidelberg: `docs/NLP_Examination_WS2026.pdf`.

## Data sources (terms re-read and summarised in P1)
| Source | Use | URL | Checked |
|---|---|---|---|
| ClinicalTrials.gov API v2 | registry records + posted results (JSON) | https://clinicaltrials.gov/data-api/api | 2026-12-13 |
| PMC Open Access Subset | open-access trial publications (JATS XML), licence per article | https://pmc.ncbi.nlm.nih.gov/tools/openftlist/ | 2026-12-13 |
| PMC developer services (E-utilities, OA services) | the only permitted automated retrieval routes | https://pmc.ncbi.nlm.nih.gov/tools/developers/ | 2026-12-13 |
| Drugs@FDA application overview pages (used to verify which supplements have published reviews) | manual check of known gaps | https://www.accessdata.fda.gov/scripts/cder/daf/ | 2026-12-13 |
| openFDA (licence: CC0 unless noted) | drug label / Drugs@FDA metadata | https://open.fda.gov/license/ | 2026-12-13 |
| Drugs@FDA | approval-package review PDFs | https://open.fda.gov/data/drugsfda/ | 2026-12-13 |
| NLM MeSH (terms: acknowledge NLM as source) | outcome / drug synonym expansion | https://www.nlm.nih.gov/databases/download/terms_and_conditions_mesh.html | 2026-12-13 |

## Models
| Model | Use | URL | Licence | Checked |
|---|---|---|---|---|
| cross-encoder/nli-deberta-v3-small | NLI / contradiction (4C, 4E, 4F) | https://huggingface.co/cross-encoder/nli-deberta-v3-small | Apache-2.0 | 2026-12-13 |
| NeuML/pubmedbert-base-embeddings | biomedical dense retrieval + similarity | https://huggingface.co/NeuML/pubmedbert-base-embeddings | Apache-2.0 | 2026-12-13 |
| Qwen2.5 instruct 0.5B / 1.5B (Ollama tags) | local LLM, model-size experiment | https://ollama.com/library/qwen2.5/tags | – | 2026-12-13 |
| distilbert/distilbert-base-uncased | intent classifier fine-tune (P6) | https://huggingface.co/distilbert/distilbert-base-uncased | Apache-2.0 | 2026-12-13 (the legacy id `distilbert-base-uncased` returned 404 on the Data Lab) |
| sentence-transformers/all-MiniLM-L6-v2, BAAI/bge-small-en-v1.5 | general embeddings | *to be verified in P3 before use* | | |

## Software
Exact versions are pinned in `requirements.txt` (generated from `requirements.in` with `uv`, https://pypi.org/project/uv/). Each library's PyPI page: `https://pypi.org/project/<name>/`.

## Methods (papers)
| Method | Reference | Used in |
|---|---|---|
| BM25 | Robertson, S. & Zaragoza, H. (2009). The Probabilistic Relevance Framework: BM25 and Beyond. *Foundations and Trends in Information Retrieval* 3(4). | `src/retrieval/bm25.py` |
| Reciprocal Rank Fusion | Cormack, G. V., Clarke, C. L. A. & Büttcher, S. (2009). Reciprocal rank fusion outperforms Condorcet and individual rank learning methods. *SIGIR 2009*. | `src/retrieval/router.py` |
| HNSW | Malkov, Y. A. & Yashunin, D. A. (2020). Efficient and robust approximate nearest neighbor search using Hierarchical Navigable Small World graphs. *IEEE TPAMI* 42(4). | FAISS `IndexHNSWFlat` |
| FAISS | Johnson, J., Douze, M. & Jégou, H. (2021). Billion-scale similarity search with GPUs. *IEEE Transactions on Big Data* 7(3). | `src/retrieval/dense.py` |
| MinHash | Broder, A. Z. (1997). On the resemblance and containment of documents. *Compression and Complexity of Sequences*. | `src/ingest/dedup.py` |
| PICO-style frames | Evidence Frame slots follow the PICO convention (Population, Intervention, Comparator, Outcome) used in evidence-based medicine. | `src/ingest/frames.py` |

*The embedding models `sentence-transformers/all-MiniLM-L6-v2` and `BAAI/bge-small-en-v1.5` are confirmed to exist when `scripts/build_index.py --models all` downloads them; the download log is the check.*
