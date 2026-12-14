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
| Qwen/Qwen2.5-0.5B-Instruct, Qwen/Qwen2.5-1.5B-Instruct | generator (final: 1.5B), model-size experiment (via transformers, not Ollama) | https://huggingface.co/Qwen | Apache-2.0 (model cards, checked 2026-12-14) | 2026-12-14 |
| Qwen/Qwen2.5-3B-Instruct | model-size experiment only (not part of the final system) | https://huggingface.co/Qwen/Qwen2.5-3B-Instruct | `qwen-research` licence (model card, checked 2026-12-14): research use only | 2026-12-14 |
| distilbert/distilbert-base-uncased | intent classifier fine-tune (P6) | https://huggingface.co/distilbert/distilbert-base-uncased | Apache-2.0 | 2026-12-13 (the legacy id `distilbert-base-uncased` returned 404 on the Data Lab) |
| sentence-transformers/all-MiniLM-L6-v2 | dense retrieval (final) | https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2 | Apache-2.0 (model card, checked 2026-12-14) | 2026-12-14 |
| BAAI/bge-small-en-v1.5 | embedding comparison (4G) | https://huggingface.co/BAAI/bge-small-en-v1.5 | MIT (model card, checked 2026-12-14) | 2026-12-14 |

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
| DistilBERT | Sanh, V., Debut, L., Chaumond, J. & Wolf, T. (2019). DistilBERT, a distilled version of BERT: smaller, faster, cheaper and lighter. arXiv:1910.01108. https://arxiv.org/abs/1910.01108 (checked 2026-12-14) | `src/nlu/intent.py` |
| DeBERTa-v3 | He, P., Gao, J. & Chen, W. (2021). DeBERTaV3: Improving DeBERTa using ELECTRA-Style Pre-Training with Gradient-Disentangled Embedding Sharing. arXiv:2111.09543. https://arxiv.org/abs/2111.09543 (checked 2026-12-14) | `src/nlu/nli.py` |
| SNLI (NLI training data of the cross-encoder) | Bowman, S. R., Angeli, G., Potts, C. & Manning, C. D. (2015). A large annotated corpus for learning natural language inference. EMNLP 2015, pp. 632–642. https://aclanthology.org/D15-1075/ (checked 2026-12-14) | `src/nlu/nli.py` |
| MultiNLI (NLI training data of the cross-encoder) | Williams, A., Nangia, N. & Bowman, S. (2018). A Broad-Coverage Challenge Corpus for Sentence Understanding through Inference. NAACL-HLT 2018, pp. 1112–1122. https://aclanthology.org/N18-1101/ (checked 2026-12-14) | `src/nlu/nli.py` |
| Sentence-BERT | Reimers, N. & Gurevych, I. (2019). Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks. EMNLP-IJCNLP 2019, pp. 3982–3992. https://aclanthology.org/D19-1410/ (checked 2026-12-14) | `src/retrieval/dense.py` |
| MiniLM | Wang, W., Wei, F., Dong, L., Bao, H., Yang, N. & Zhou, M. (2020). MiniLM: Deep Self-Attention Distillation for Task-Agnostic Compression of Pre-Trained Transformers. NeurIPS 33. https://arxiv.org/abs/2002.10957 (checked 2026-12-14) | embedding model all-MiniLM-L6-v2 |
| BGE | Xiao, S. et al. (2023). C-Pack: Packed Resources For General Chinese Embeddings. arXiv:2309.07597. https://arxiv.org/abs/2309.07597 (checked 2026-12-14) | embedding comparison (bge-small-en-v1.5) |
| Qwen2.5 | Qwen Team: Yang, A. et al. (2024). Qwen2.5 Technical Report. arXiv:2412.15115. https://arxiv.org/abs/2412.15115 (checked 2026-12-14) | `src/llm/generate.py` |
| Bootstrap CIs | Efron, B. & Tibshirani, R. J. (1993). An Introduction to the Bootstrap. Monographs on Statistics and Applied Probability 57. New York: Chapman & Hall. ISBN 0412042312 (checked 2026-12-14) | `scripts/run_experiments.py` |
| PICO-style frames | Evidence Frame slots follow the PICO convention (Population, Intervention, Comparator, Outcome) used in evidence-based medicine. | `src/ingest/frames.py` |

*All papers and model cards above were opened and their titles, authors and licences compared on 2026-12-14.*
