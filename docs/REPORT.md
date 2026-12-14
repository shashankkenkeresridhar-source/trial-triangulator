# TrialTriangulator: technical report

**NLP Examination WS2026 · SRH Hochschule Heidelberg · individual submission**
Domain A (healthcare research). Repository: `https://github.com/shashankkenkeresridhar-source/trial-triangulator`

> **Status of the numbers.** All results below were measured on the final system (`results/`), but the evaluation
> set's reference answers were drafted with AI assistance and are verified item by item by the student
> (`eval/VERIFICATION_CHECKLIST.md`, `python -m eval.mark_verified`). Test-set numbers are final only for verified
> items; the number of verified items is printed in every evaluation output. **Status (2026-12-14): 33 of 53 test items
> verified by hand against the original sources** (T35–T53: all multi-hop, conflict and missing-information items; plus T01, T02, T04–T08, T10, T20–T22, T27, T31, T33, checked against ClinicalTrials.gov on 14 Dec). T03 and T09 were not marked because the check found errors (see eval/VERIFICATION_CHECKLIST.md). The evaluation results were computed before this second round, which changed no reference values.
> The other 34 (exact, semantic, temporal, relational) are drafted from the registry records and cross-checked
> automatically (`python -m eval.check_registry_answers`), but not yet verified by hand.

---

## 1. Problem and scope

Evidence about a drug is spread over three kinds of document that are written for different readers and often
*seem* to disagree: the **trial registry** (ClinicalTrials.gov), the **peer-reviewed publications** and the
**regulator's review** (FDA). A hazard ratio of 0.82 in one source and 0.83 in another is usually not a
contradiction: one is the full analysis set, the other a subpopulation. TrialTriangulator investigates questions
across these sources and says, for every apparent conflict, whether it is a **genuine contradiction** or a
difference in **scope, reporting period, entity, terminology or statistic**, with source references.

Scope: SGLT2 inhibitors (empagliflozin, dapagliflozin) in heart failure, 10 trials, 24 documents. The brief says a
plain chatbot or RAG pipeline is not enough; the system's core is therefore *structured*: Evidence Frames,
a contradiction engine, a multi-step planner and a verifier, with a small generator on top.

## 2. Dataset (details: `data/DATASET_CARD.md`)

| Source | Format | Documents | Access |
|---|---|---|---|
| ClinicalTrials.gov API v2 | JSON | 10 registry records | public API, no key |
| PubMed Central Open Access (NCBI E-utilities) | JATS XML | 12 publications | OA subset only; licence per article |
| Drugs@FDA review packages (via openFDA) | PDF | 2 reviews (DAPA-HF, DELIVER) | US government work |

Trials: EMPEROR-Reduced, EMPEROR-Preserved, DELIVER, EMPULSE, DETERMINE-Preserved/-Reduced,
EMPERIAL-Preserved/-Reduced, DAPA-HF, DAPA-MI. **Known gaps, kept on purpose and reported by the system:**
DAPA-MI has no open-access publication; EMPEROR-Reduced has no FDA review on Drugs@FDA; the EMPEROR-Preserved
review was downloaded, but only its cover pages have machine-readable text; the review body has no usable text
layer (text quality 0.03; even a browser search finds none of the visible body text) and is excluded rather than
indexed as gibberish. Raw data is not committed; `python -m scripts.fetch_corpus` rebuilds it from
`configs/corpus.yaml`. Personal data: registry contact fields are stripped; author lists, affiliations and
reference lists (back-matter) are not indexed and produce no entities or relations.

## 3. Architecture

```
upload / fetch ──► 4A ingestion ──► SQLite (documents, sections, chunks, entities, relations, frames)
                     loaders (JSON/XML/PDF/HTML/TXT) · section-aware chunking (256 words, 32 overlap)
                     doc + section classifier · SHA-256 + MinHash/LSH dedup · dictionary + spaCy NER
                     relations (knowledge graph) · Evidence Frames (PICO-T-S) · incremental BM25 + FAISS
query ──► 4C intent (fine-tuned DistilBERT) ──► 4D planner (decompose per trial) ──► 4B router
            (BM25 · synonym-expanded BM25 · dense · graph · temporal filter · per-trial lists · frame list → RRF)
      ──► frames of the retrieved chunks + structured lookup of the asked outcome
      ──► 4E contradiction engine (rules → NLI) ──► five sections: facts · conflicts (+ explained) ·
            inferences · missing information · uncertainty
      ──► 4F generator (template first, Qwen2.5-1.5B when the template has nothing) on numbered sources
      ──► verifier (citation · numbers · trial names · NLI advisory) ──► retry with larger k ──► answer / partial / abstain
```

The Streamlit app (`app/streamlit_app.py`) exposes every step: upload, investigate (answer + verification table +
the five sections + passages), compare retrievers, evidence inspector, triangulation view, corpus and evaluation.

## 4. Components and design rationale

### 4A Intelligent document processing
- **Formats:** registry JSON, JATS XML, PDF (pypdf with a pdfminer.six fallback and a text-quality score), HTML, TXT.
- **Chunking:** section-aware, 256 words with 32 overlap, ending on sentence boundaries. The size was chosen on dev (§6.6).
- **Classification:** document type and section type. Back-matter (disclosures, funding, author contributions,
  references, patient counselling information, …) is detected and excluded from retrieval and extraction.
- **Deduplication:** exact (SHA-256) and near-duplicate (MinHash/LSH). A near-identical chunk about a *different*
  trial is kept (a "twin"), because the same sentence template with another trial's numbers is not a duplicate.
- **NER and relations:** a domain dictionary (trials, sponsor study numbers, drugs, outcomes, populations,
  analysis sets; `configs/domain_terms.yaml`) plus spaCy for dates and percentages. Relations (`tested_in`,
  `sponsored_by`, `enrolled`, `has_primary_outcome`, `reports_effect_on`, …) form the knowledge graph used by graph
  retrieval.
- **Evidence Frames:** trial, population, analysis set, intervention, comparator, outcome (canonical id), timepoint,
  statistic, value, CI, CI level, p-value and scope (overall / subpopulation / subgroup / sensitivity).
  - Registry frames come from the structured results.
  - Text frames come from an estimate pattern in each sentence. The outcome is read from the text between the previous estimate and this one.
  - Rules handle total-event analyses, primary-endpoint sentences, subgroup and sensitivity wording, and prognostic associations. Prognostic associations (e.g. "top vs bottom fifth of NT-proBNP") are not drug effects and are skipped.
- **Incremental indexing:** an uploaded document goes through the same pipeline. Only its new chunks are added to BM25 and FAISS, with no rebuild. The full corpus of 24 documents is ingested in 40 s.

### 4B Adaptive retrieval
- **Lexical:** BM25 implemented from scratch (`src/retrieval/bm25.py`, k1 = 1.5, b = 0.75). The score is
  score(q, d) = Σ_t IDF(t) · tf(t,d)(k1+1) / (tf(t,d) + k1(1 − b + b·|d|/avgdl)), with IDF(t) = ln(1 + (N − df + 0.5)/(df + 0.5)).
  The postings lists are updated incrementally.
- **Synonym expansion** from the domain dictionary, at weight 0.5.
- **Dense:** sentence-transformers embeddings with a FAISS index.
- **Graph:** one hop over the extracted relations.
- **Temporal:** date and timepoint parsing; a date filter plus a timepoint boost.
- **Fusion:** Reciprocal Rank Fusion, also from scratch: score(d) = Σ_r w_r / (60 + rank_r(d)).
- **Router:** the query's intent sets the weights of each ranking. When trials are named, it adds one BM25 list per trial and an Evidence-Frame list. For relational and multi-hop queries, a coverage step guarantees one chunk per named trial.

### 4C Transformer-based language understanding (three tasks)
1. **Intent classification (fine-tuned):** DistilBERT (66,958,086 parameters).
   - Training data: about 400 questions generated from 84 templates.
   - An overlap filter removed 27 generated questions that were too similar to evaluation queries (MiniLM or TF-IDF cosine > 0.85).
   - Validated on held-out *templates*, so the model can't score well by memorising template wording.
   - Training time 3.6 s on the GPU; inference 2.26 ms per query.
   - Baselines: the rule router and TF-IDF + logistic regression (§6.3).
2. **Natural language inference / contradiction detection:** `cross-encoder/nli-deberta-v3-small`, used
   - in the contradiction engine for text–text pairs that no rule explains;
   - in the verifier, where it is advisory (§6.4).
3. **Named-entity and relation extraction** (dictionary + spaCy), feeding frames and the graph.

**Why DistilBERT:** the task is short-text classification with six labels and little data. A distilled encoder
is 40% smaller and 60% faster than BERT while keeping 97% of its language understanding (Sanh et al., 2019), trains in seconds and needs no GPU at
inference.

### 4D Multi-step retrieval
- **Plan:** the planner decomposes a query that names two or more trials, or one classified as multi-hop. It runs one sub-query per trial, with the other trials' names removed.
- **Gather:** it collects the intermediate evidence and also looks up the asked outcome directly in each trial's registry frames.
- **Combine:** the contradiction engine compares the gathered evidence.
- **Ablation:** single vs decomposed retrieval (§6.5).

### 4E Contradiction and evidence intelligence
The engine compares every frame of a (trial, outcome) group with an **anchor**: the registry result for the overall
population if one exists; otherwise the overall result, preferring publication over FDA.

The rules run in this order:
1. entity (different trial)
2. different measure / terminology (same value and CI under another name = terminology)
3. scope (overall / subpopulation / subgroup / sensitivity)
4. reporting period (different timepoint)
5. same estimate reported differently (other CI or p-value)
6. consistent
7. **genuine contradiction**: opposite significant directions, or NLI contradiction ≥ 0.80 between text-only frames. NLI can't overrule two results that reach the same conclusion.
8. otherwise an **unexplained difference** (needs review)

The answer has separate sections for supported facts (with corroborating sources), conflicting evidence, explained
differences, rule-based inferences (significance from the CI, agreement across trials), missing information
(including known corpus gaps) and uncertainty (single source, text-only evidence, subgroup-only results).

### 4F Self-evaluating response generation
- **Sources:** the generator sees numbered sources only. Each fact source is a window of the *original chunk text* around the estimate and its own CI, not the extracted frame, so the verifier checks against the documents rather than against the extraction.
- **Verifier** (`src/verification/verifier.py`): splits the answer into sentences and checks each one against the sources it cites. Nothing asks the generator whether it is right.
  1. **citation:** the cited source id exists;
  2. **numbers:** every number occurs in a cited source;
  3. **trial names:** every trial named belongs to a cited source;
  4. **NLI:** advisory, decided on dev (§6.4).
- **Other sentences:**
  - A qualitative sentence must cite a source.
  - A sentence saying information is missing is accepted only if the missing-information check found that gap.
- **Decision:** unsupported sentences are removed and listed with their reason. If nothing is supported, or an asked trial/outcome has no evidence, the system retrieves again with k × 2 (up to 2 retries; it stops early when the larger k adds nothing). If still nothing is supported, it **abstains**.
- **Evaluation:** independent of the generator, on controlled corruptions of the reference answers (§6.4).

### 4G Resource-constrained optimisation
The brief names seven factors, and each one was measured; the results are in §6. The final configuration in §8
fits a laptop: models of 22–66 M parameters for retrieval and NLU, an optional 1.5 B generator, and the database
plus indexes are a few MB.

| Factor | Experiment |
|---|---|
| Model size | Qwen2.5 0.5B, 1.5B and 3B, against the template |
| Chunk size | 128, 256 and 512 words |
| Retrieval depth | k = 1 to 20 |
| Embedding model | MiniLM, bge-small, PubMedBERT |
| Exact vs approximate indexing | FAISS flat against 3 HNSW settings |
| Context length | 1, 3 or 6 passages × 300, 600 or 1200 characters |
| Generation latency | measured on every generator run |

## 5. Evaluation design

- **Evaluation set** (`eval/queries.jsonl`): **53 distinct test queries**, kept separate from **15 dev queries** that are used for every tuning choice. No test query was used for training, prompting or tuning. The intent classifier's generated training data was filtered against the evaluation queries.
- **Per test query:** a reference answer, reference values and the source evidence (verbatim snippets checked against the corpus), plus an expected behaviour (`answer`, `answer_with_scope_note`, `flag_scope`, `flag_terminology`, `flag_reporting`, `consistent`, `partial_missing`, `abstain`).
- **Query types:** exact 12, semantic 7, temporal 8, relational 7, multi-hop 9, conflict 6, unanswerable 4.
- **Checks on the reference answers:**
  - registry numbers are cross-checked against the raw registry JSON (`eval/check_registry_answers.py`: 51 match; 4 come from publications or are derived);
  - every item is verified by the student against the original source.
- **Retrieval metrics:** hit@k (a relevant chunk in the top k), evidence recall@k (share of the item's snippets found), MRR, with 95% bootstrap intervals (1000 resamples). Each item lists only 1–2 relevant snippets, so these are **lower bounds**.
- **Answer metrics:**
  - *value accuracy*: the first reference value appears in the **verified** answer;
  - correct abstention on `abstain` items;
  - answered rate on open questions (their content needs a manual check);
  - share of unsupported sentences in the raw generator output.
- **Protocol:** every configuration was chosen on dev; the system was frozen before the test results were read. Test failures are analysed (§7), not fixed.

## 6. Results

### 6.1 Retrieval strategies and baselines (`results/p9/report_retrieval.md`)

Test split (51 items with evidence):

| Strategy | hit@1 | hit@5 | hit@10 | evid. recall@5 | MRR [95% CI] | median ms |
|---|---|---|---|---|---|---|
| BM25 (baseline) | 0.176 | 0.490 | 0.588 | 0.417 | 0.327 [0.234, 0.428] | 1.8 |
| BM25 + synonym expansion | 0.216 | 0.490 | 0.569 | 0.432 | 0.349 [0.248, 0.460] | 2.1 |
| Graph | 0.412 | 0.549 | 0.549 | 0.464 | 0.475 [0.358, 0.601] | 3.4 |
| Dense (MiniLM) | 0.039 | 0.235 | 0.392 | 0.186 | 0.146 [0.086, 0.215] | 3.4 |
| Hybrid RRF, fixed weights | 0.196 | 0.490 | 0.588 | 0.403 | 0.318 [0.214, 0.419] | 9.4 |
| **Router (full system)** | **0.412** | **0.608** | **0.686** | **0.539** | **0.509 [0.396, 0.622]** | 15.4 |

- **The router is the best system overall.** On test, its MRR of 0.509 is far above BM25 (0.327) and the fixed hybrid (0.318). On dev, its hit@5 was 0.60, against 0.13 for BM25 and 0.40 for the hybrid.
- **The graph is a strong single retriever** here (MRR 0.475), because many questions name trials and outcomes that the knowledge graph links directly.
- **Dense retrieval alone is weak** (hit@5 0.235). The questions hinge on trial names, outcome terms and numbers, where lexical and graph matching win.
- **Fixed-weight fusion doesn't beat BM25 here.** The gain comes from *query-dependent* weights and the frame and per-trial lists.
- **By query type (test, router hit@5):**
  - relational 0.857, exact 0.75, conflict 0.667, temporal 0.625: good;
  - multi-hop 0.556: middling;
  - semantic 0.286: worst (§7).

### 6.2 Ablation: which router component matters (test; dev in the result file)

| Variant | hit@1 | hit@5 | MRR |
|---|---|---|---|
| Router (full) | 0.412 | 0.608 | 0.509 |
| − per-trial BM25 lists | 0.412 | 0.588 | 0.501 |
| − Evidence-Frame list | **0.235** | 0.588 | **0.376** |
| − dense | 0.412 | 0.608 | 0.508 |

- **The Evidence-Frame list is the component that matters.** Without it, hit@1 drops from 0.41 to 0.24 and MRR from 0.51 to 0.38; the same direction on dev (MRR 0.411 → 0.314). Ranking chunks that contain an extracted result for the asked trial and outcome puts the answer first.
- **Per-trial lists** have a small effect at k = 5.
- **Dense** helps on dev (hit@5 0.60 vs 0.533) but not on test (MRR 0.509 vs 0.508). The effect is inside the confidence intervals, so it is reported as "no measurable contribution of dense retrieval in the router on this corpus". It is kept because it is the only signal for lay-language questions: dense alone and the fixed hybrid are the best strategies on semantic test questions (0.429 each).

### 6.3 Intent classification (4C, `results/p6_intent/`)

| Model | Template-held-out val. accuracy | Eval-query accuracy | Eval macro-F1 |
|---|---|---|---|
| Rule router (baseline) | 0.37 | 0.56 | 0.44 |
| TF-IDF + logistic regression (baseline) | 0.37 | 0.67 | 0.62 |
| **DistilBERT, fine-tuned** | **0.641** | **0.82** | **0.77** |

- The fine-tuned model beats both baselines on unseen templates and on the real evaluation queries, at 2.26 ms per query.
- Its errors are informative:
  - conflict queries are predicted as multi-hop (6 of 7), because no conflict label exists in the taxonomy;
  - "How many DAPA-HF patients were iron deficient?" was predicted as unanswerable.
- For the second error, the out-of-scope warning was restricted to confident predictions (≥ 0.9) that name no known trial or outcome.

### 6.4 Verifier (4F), evaluated independently (`results/p8_verifier/`)

**Setup:** claims are the reference answers' sentences (should pass) and controlled corruptions of them (should fail):
- changed number
- swapped trial
- flipped direction
- citation removed
- invented result

**Test split, 242 claims:**

| Checks | number | trial | direction | uncited | invented | false alarm on correct | precision | recall | F1 |
|---|---|---|---|---|---|---|---|---|---|
| citation only | 0/34 | 0/38 | 0/9 | 55/55 | 0/51 | 0/55 | 1.0 | 0.294 | 0.455 |
| numbers only | 34/34 | 2/38 | 0/9 | 4/55 | 51/51 | 4/55 | 0.958 | 0.487 | 0.645 |
| NLI only | 23/34 | 14/38 | 3/9 | 22/55 | 8/51 | 22/55 | 0.761 | 0.374 | 0.502 |
| citation + numbers + trials | 34/34 | 38/38 | 0/9 | 55/55 | 51/51 | **4/55** | 0.978 | 0.952 | **0.965** |
| all four (NLI as a gate) | 34/34 | 38/38 | 3/9 | 55/55 | 51/51 | 23/55 | 0.887 | 0.968 | 0.926 |

- **The three rules catch every corrupted number, trial, citation and invented result**, with 4 false alarms on 55 correct sentences.
- **The four false alarms are explainable:**
  - T37 is a sum (3730 + 5988): the verifier has no arithmetic.
  - T44 and T45 quote participant counts that were not in their evidence chunks at the time of this run. In both cases this was a gap in the evidence list, not in the answer: after manual verification (2026-12-14) the evidence was extended to the results and enrolment lines (T44: 6263 = 3131 + 3132; 4372 = 2200 + 2172 is a sum. T45: 5988 = 2991 + 2997; the paper's 2912 + 2881 are the patients at risk in its week-4 landmark analysis). The numbers in this table were computed with the original evidence list.
  - T53 quotes a number from a corpus-gap note.
- **No rule detects a flipped direction.** NLI catches only 3 of 9, and as a gate it rejects 22 correct sentences, because on registry-style text ("Hazard Ratio (HR) 0.74 (95% CI …)") the model is unreliable.
- **Decision rule, fixed before running it, applied on DEV:** NLI may remove claims only if it raises dev F1. Dev F1 was 0.98 without NLI and 0.914 with it, so **NLI is advisory**: it is shown as a warning and never removes a sentence. Test confirms the direction (0.965 vs 0.926).
- **Known weakness:** direction errors in wording. Mitigation: numbers and the significance inference come from the extraction, not from the generator.

### 6.4b Run-to-run variance (two complete P9 runs: `6ebdda1` and the official `03062cb`)
The code, data, indexes and configuration were identical in both runs (`git diff 6ebdda1 03062cb -- src data configs` is
empty); the official numbers in this report are from `03062cb`.
- **Unchanged:** every retrieval metric of every strategy except one ablation row; every value accuracy, the
  correct-abstention rates and every dev choice (context, generator); chunk-size and decomposition results; HNSW recall.
- **Changed:**
  - "router − dense" on test: hit@1 0.431 → 0.412, MRR 0.518 → 0.508;
  - the Qwen runs' abstain and unsupported rates by up to 0.02 (one test item, T42, went from "partial" to "abstain");
  - every timing column.
- **Cause:** the knowledge-graph step stores the named trials in a Python `set` of strings. Python randomises string
  hashing per process, so the order of the per-trial ranking lists, and with it the order of tied RRF scores and of
  the sources in the prompt, can differ between runs. Different prompts gave 19 new cached model answers. Without
  dense retrieval there are more exact ties, which is why only that ablation row moved.
- **Consequence:** differences of about ±0.01–0.02 between runs are noise, well inside every confidence interval.
  The fix is a deterministic tie-break (sort by score, then chunk id; ordered trial lists). It was not applied, so
  that the reported run matches the submitted code (§9).
- **After P10e** only the generation experiment was rerun (retrieval, indexing, chunk and decomposition results are identical to `03062cb`). Because the answer-type check changes the prompts of D06/D14, the dev context grid changed, and the selection rule now picks 6 × 1200 instead of 3 × 300 (§6.7). The generation numbers in §6.7 are from this rerun.

### 6.5 Multi-step retrieval (4D ablation, `results/p9/report_decomposition.md`)

**Retrieval level.** Queries naming two or more trials (test: 7 queries, 21 trial mentions):
- Coverage of the named trials in the top 5 rose from **0.952 with one retrieval to 1.0 with the decomposed plan**. One query improved; none got worse.
- On dev, coverage was already 1.0 for both (4 queries).

**Answer level: does the final answer depend on the combined evidence?** The same multi-trial questions were answered
three ways, with the deterministic template generator, so no LLM affects the comparison:
- **full:** one retrieval per trial, plus a lookup of the asked outcome in each trial's registry results, plus retries;
- **one retrieval:** no decomposition, no lookup, no retries;
- **one passage:** only the top-1 retrieved passage.

Score = share of the named trials that have at least one *supported* sentence in the verified answer. Run at commit
`d57a416`; same code as the official run plus the two switches, which default to the old behaviour.

| Split | Condition | Queries | Named trials covered | Queries with every trial answered | Value accuracy | Abstained |
|---|---|---|---|---|---|---|
| test | **full** (decomposed + lookup) | 7 | **1.0** | **7/7** | **1.0** | 0 |
| test | one retrieval | 7 | 0.81 | 5/7 | 0.75 | 1 |
| test | one passage (top-1) | 7 | 0.762 | 4/7 | 0.25 | 1 |
| dev | full | 4 | 0.929 | 3/4 | 0.5 | 0 |
| dev | one retrieval | 4 | 0.929 | 3/4 | 0.5 | 0 |
| dev | one passage (top-1) | 4 | 0.857 | 2/4 | 0.0 | 0 |

- **The final answers depend on the combined evidence.** On test, only the full plan answers every named trial in all 7 questions. A single retrieval leaves 2 of 7 questions incomplete; a single passage leaves 3 of 7. Value accuracy falls from 1.0 to 0.75 and 0.25.
- **On dev**, decomposition adds nothing over one retrieval: the router's per-trial lists and coverage step already reach every trial. But one passage is again clearly worse.
- **Caveat:** these are small samples (7 and 4 questions), so the effect is indicative, not a precise estimate.
- **Most of the gain comes from the structured lookup and the retries**, not from splitting the query alone. That matches the retrieval-level result (coverage 0.952 → 1.0).

### 6.6 Chunk size, embedding model, exact vs approximate indexing

**Chunk size** (plain BM25 and dense, no router; chosen on dev):

| Words | Chunks | dev BM25 hit@5 | dev dense hit@5 | test BM25 hit@5 | test dense hit@5 |
|---|---|---|---|---|---|
| 128 | 1835 | 0.133 | 0.067 | 0.275 | 0.196 |
| **256** | 1095 | **0.200** | **0.200** | **0.373** | 0.333 |
| 512 | 802 | 0.200 | 0.133 | 0.353 | **0.353** |

256 words is best or tied on dev for both retrievers and is kept. 128-word chunks lose context (numbers separated from
their outcome names). 512-word chunks hold several results, so one chunk matches too many queries, and MiniLM truncates
inputs at 256 sub-tokens anyway.

**Embedding model (dense alone):**

| Model | Params | dev hit@5 | test hit@5 | test MRR | ms/query |
|---|---|---|---|---|---|
| **all-MiniLM-L6-v2** | 22.7 M | 0.133 | 0.235 | 0.146 | 3.5 |
| bge-small-en-v1.5 | 33.4 M | 0.200 | 0.314 | 0.220 | 5.5 |
| PubMedBERT embeddings | 109.5 M | 0.067 | 0.314 | 0.194 | 5.5 |

- bge-small is better on both splits, but on dev the difference is a single query (0.133 vs 0.200 of 15), and the test intervals overlap.
- Inside the router, dense retrieval has no measurable effect (§6.2).
- **MiniLM was kept as the smallest and fastest model.** Switching to bge-small is a one-line change and the first recommendation in §9.
- The domain model (PubMedBERT, 5× larger) does not help: the queries' difficulty is trial names and numbers, not medical vocabulary.

**Exact vs approximate (FAISS), 1,095 vectors:**

| Index | recall@10 vs exact (MiniLM / bge / PubMedBERT) | Build | Query |
|---|---|---|---|
| Flat (exact) | 1.0 / 1.0 / 1.0 | ≈ 1 ms | 0.002–0.004 ms |
| HNSW M=16, ef=16 | 0.973 / 0.945 / 0.963 | 69–87 ms | 0.001–0.003 ms |
| HNSW M=32, ef=64 | 0.996 / 0.998 / 0.994 | 69–84 ms | 0.002–0.003 ms |

At this corpus size exact search is already far below a millisecond. HNSW costs 70–80× more build time and loses up
to 5.5% recall for no useful speed-up. **The flat index is kept.** HNSW would pay off at around 10⁶ vectors; the
setting M=32, ef=64 keeps more than 99% of the exact results if the corpus grows.

### 6.7 Generation: context length, model size, latency (`results/p9/report_generation.md`)

**Context length:** a 9-setting grid on dev with Qwen2.5-1.5B (passages × characters per source). Selection rule, fixed in the script before any run: highest value accuracy + share of open questions answered; ties → fewer unsupported sentences, then faster.
- Official run (after the P10e answer-type change, which changes the prompts for D06/D14): **6 passages × 1200 characters** (median prompt 2015 tokens) was chosen: value accuracy 0.364, all open questions answered, 0.222 unsupported sentences.
- **The choice is not robust.** 3 × 300 (781 tokens) has the same accuracy and the same answered share, and lost only on the tie-break (0.238 unsupported, about one sentence). In the previous official run (`03062cb`) the same rule picked 3 × 300. With 11 dev value questions, context length has no measurable effect between the top settings; the rule's result is used anyway, because changing it after seeing the result would be a post-hoc choice.

**Model size and generator** (test numbers at the chosen 6 × 1200):

| Generator | Params | dev value acc. | test value acc. [95% CI] | test: unsupported sentences (raw) | test abstain rate | test: abstains when it should | tokens/s | median generation s |
|---|---|---|---|---|---|---|---|---|
| Template (no model) | – | 0.455 | 0.610 [0.463, 0.756] | **0.013** | 0.264 | 1/2 | – | ≈ 0 |
| Qwen2.5-0.5B-Instruct | 0.49 B | 0.182 | 0.171 [0.073, 0.293] | 0.823 | 0.792 | 1/2 | 69.1 | 0.61 |
| Qwen2.5-1.5B-Instruct | 1.54 B | 0.364 | 0.195 [0.073, 0.317] | 0.570 | 0.377 | 0/2 | 56.0 | 1.04 |
| Qwen2.5-3B-Instruct | 3.09 B | 0.455 | 0.512 [0.366, 0.683] | 0.239 | 0.283 | 2/2 | 42.5 | 1.31 |
| **Template → Qwen 1.5B (final)** | – | 0.455 | **0.634** [0.488, 0.780] | 0.100 | 0.132 | 0/2 | – | – |

The final row is computed per item from the template and 1.5B rows of `results/p9/generation.json` (template answer if it does not abstain, otherwise the 1.5B answer), exactly as the generator works; the same computation reproduces the previous run's published values.

- **Accuracy grows with model size** (test 0.17 → 0.20 → 0.51), and throughput falls (69 → 56 → 43 tokens/s on the GPU).
- **No model reaches the template.** The 1.5B model is worse at the long 6 × 1200 context than it was at 3 × 300 in the previous run (test 0.195 vs 0.317); the 3B model is slightly better (0.512 vs 0.488). Between 24% and 82% of the models' raw sentences are unsupported; the verifier removes them before anything is shown, which is the measured case for verification.
- **The final generator was chosen on dev:** template first, Qwen 1.5B only when the template has nothing.
  - On dev it ties with the template and the 3B model on value accuracy (0.455) and is the only one that answers every open question (template 0.5, 3B 0.75), so the rule picks it. Template → 3B would give the same dev accuracy but answer only 0.75 of open questions.
  - On test (reported only): value accuracy 0.634 (template alone 0.61: one more item, T50, correct), 60% of open questions answered (template 60%), abstain rate 0.132.
  - **Its cost on test:** it no longer abstains on the two `abstain` items (§7), and it answers the count questions the template now declines (T03; D06 on dev) with a wrong value (§7.3).
- **Latency:**
  - End to end, a median of 0.06 s with the template and about 1 s when the LLM runs, on the GPU.
  - On a laptop CPU the 1.5B model is slower; the app shows the measured time.
  - Ingesting the corpus takes 40 s for 24 documents.

## 7. Failure analysis (test split, frozen system)

1. **Questions that aggregate over all trials' metadata.** Examples:
   - T23 "which trials first posted results before 2021"
   - T24 "which trials started in 2019"
   - T26 "latest primary completion"
   - T37 total randomised, T38 largest dapagliflozin trial

   The answer needs a comparison across all registry records; no single chunk contains it. These 5 queries are among the 13 that miss even at k = 20. The data is in the database (registry metadata); the right fix is a structured query route (SQL over registry fields) for counting, sorting and date questions, which the router does not have.
2. **Lay-language semantic questions on publications:**
   - T13 "frailer patients": the papers say "frailty"
   - T15 "starting empagliflozin in hospital": "in-hospital initiation"
   - T18 "which parts of the world": "region"
   - T19 "ejection fraction has recovered above 40%": "HFimpEF"

   The router's hit@5 on semantic questions is 0.286. Dense alone and the fixed hybrid do better on them (0.429), but the semantic weights do not give it enough influence, and the general-domain MiniLM rarely ranks the right paragraph first. Fixes: a stronger embedding model (bge-small: +0.08 hit@5 overall), query rewriting into domain terms, or higher dense weights for the semantic intent (to be tuned on dev).
3. **The verifier checks support, not relevance.** T51 asks for the FDA review of EMPEROR-Reduced, which the corpus does not contain; T52 asks about sotagliflozin / SOLOIST-WHF, which are not in the corpus. Both should abstain. Instead:
   - the template answered T51 with EMPEROR-Reduced's registry result;
   - the final generator (template → Qwen 1.5B) also answered T52 instead of abstaining (per-item output in `results/p9/generation.json`).

   Every sentence was correctly cited, so the verifier accepted them. A relevance check is missing: are the question's trial, drug and source type present in the evidence? It was not added after seeing these test items, to avoid tuning on test.

   **Partial fix, decided on a DEV query (P10e).** D06 "How many participants were randomised in NCT03036124?" was answered with four hazard ratios, all supported and none relevant. The template now checks the *kind* of answer asked for:
   - A count ("how many …", "number of participants …") or a date ("when did …", "which year …") cannot be an Evidence Frame.
   - So the template states that this kind of answer was not extracted, instead of listing effect estimates; the server configuration then hands the question to the LLM with the passages.

   **Measured effect (official generation run):** the template now abstains on D06, D14, T03, T25 and T37. With the final generator the 1.5B model then answers D06 and T03, with a verified but wrong value; D14, T25 and T37 end in abstention. The partial fix therefore removes irrelevant answers but does not yet produce correct counts; recommendation 2 (§9) is the real fix.

   The pattern first also matched "enrolment", which wrongly caught "What LVEF threshold was required for enrolment …" (T34). It was narrowed when the list of affected evaluation queries was printed. That list contains test items, so this is reported here. Affected items: D06, D14, T03, T25, T37. The relevance check for trials, drugs and source types (T51/T52) is still missing.
4. **Direction errors in wording** are not caught by rules, and NLI is unreliable on registry text (§6.4).
5. **Text-frame extraction** was the main source of wrong facts during development (all on dev queries, fixed before the test run):
   - a total-events rate ratio read as cardiovascular death;
   - sensitivity analyses and NYHA subgroups read as overall results;
   - sentences cut at chunk boundaries;
   - prognostic associations read as drug effects.

   What remains: estimates in FDA label tables, whose rows mix several trials, are deliberately not extracted. The EMPULSE KCCQ odds ratios (registry 1.522 vs publication 0.67) are flagged as an "unexplained difference". Checked by hand after the test run: they are **different outcomes**. 1.522 (0.927–2.501) is the odds of a ≥10-point *improvement* in KCCQ-TSS (registry; also Table 2 of PMC8938265), while 0.67 (0.35–1.30) in PMC9311476 is the odds of a ≥5-point *deterioration*. Both are mapped to the same canonical outcome `kccq_tss`, so the measure rule cannot separate them; the system's "unexplained" label is cautious rather than wrong, but the right label is a measure difference. The fix is responder-direction and threshold in the outcome key (§9, recommendation 7); it was not applied after seeing the test set.
6. **Small models:**
   - Qwen 0.5B abstains on 77% of test questions and invents numbers, citation formats and swapped trial results (e.g. DELIVER's numbers presented as DAPA-HF's).
   - The verifier rejected those sentences in every inspected case. The system abstained instead of stating them.
7. **Reference-answer gaps** found by the verifier evaluation: T44 and T45 quote participant counts that were not in their evidence chunks. T44 was checked against ClinicalTrials.gov on 2026-12-14: the answer is correct (0.82 (0.73–0.92) full analysis set, 6263 randomised; 0.83 (0.73–0.95) LVEF < 60% subpopulation, 2200 + 2172 = 4372); only the evidence list was incomplete, and it now includes the results and enrolment lines. T45 was checked the same day: registry 0.79 (95.03% CI 0.69–0.90, randomised set, 2991 + 2997) and the paper's 0.80 (0.70, 0.92) from Table 3, a week-4 landmark analysis restricted to patients with a week-4 SBP measurement and no earlier event (2912 + 2881). The answer now names the landmark analysis, and the evidence includes the table footnote. The retrieval, generation and verifier numbers in this report were computed before this change (T44 evidence then pointed only to the outcome descriptions). T50 (`partial_missing`) and T51 (`abstain`) ask structurally the same thing but have different expected behaviours. **Resolution after verification (2026-12-14):** both labels kept. For T50 a partial answer exists (DAPA-MI registry result, win ratio 1.34 (1.20–1.50), verified), so `partial_missing` is right; for T51 nothing answers "what did the FDA conclude" (Drugs@FDA lists label and letter for NDA 204629 SUPPL-26, but no review), so `abstain` is right.

   Manual verification of T35–T53 also corrected the wording (not the values) of five reference answers: T47 (the registry p = 0.0027 is one-sided, the paper's 0.0054 two-sided, 2 × 0.0027), T48 (11000 is the number to be enrolled/screened for a target of ~6100 randomised; 6263 were randomised), T49 (the paper also reports an adjusted region interaction P = 0.031, so "not significant" was too strong), T53 ("scanned" was wrong: the review body has no usable text layer) and T45 (landmark analysis). Their evidence lists were extended with the sentences that support the new wording. All reported numbers were computed before these corrections.

Unexpected results, explained:
- Dense retrieval and the domain embedding model help less than expected: the questions turn on names and numbers.
- Fixed-weight hybrid fusion is no better than BM25: the gain comes from routing.
- A longer context made small models worse, not better: they abstain on long prompts.
- High retrieval and value scores alone would hide the relevance failure in point 3. It shows up only in the abstention metric (0.0 for the final generator on the two `abstain` items).

## 8. Final configuration (`configs/default.yaml`)

Every setting was chosen on dev or by a measured trade-off:

| Setting | Value | Why |
|---|---|---|
| Chunks | 256 words, 32 overlap | §6.6 |
| Retrieval | router (BM25 + synonyms + MiniLM dense + graph + per-trial lists + frame list, RRF k = 60), k = 5 for the evidence sections | §6.1 |
| Dense index | FAISS flat (exact) | §6.6 |
| Intent | fine-tuned DistilBERT, rule router as fallback | §6.3 |
| NLI | contradiction engine (≥ 0.80, only when no rule applies); advisory in the verifier | §6.4 |
| Generator | template, Qwen2.5-1.5B-Instruct when the template has nothing; 6 passages × 1200 characters (dev rule; 3 × 300 is equivalent within noise) | §6.7 |
| Demo laptop (macOS) | template only; cached Qwen answers are replayed, no model is loaded | Qwen 1.5B/3B crash the process (segmentation fault) when loading on the demo Mac, so loading is disabled there (`TT_ALLOW_LLM=1` overrides). This is the 4G hardware constraint in practice: the template needs no model and was the most accurate generator on test. |
| Verifier | citation + numbers + trial names, up to 2 retries with k × 2, abstention | §4F |

Hardware footprint:
- Retrieval and NLU use three small encoders: MiniLM (23 M parameters), DistilBERT (67 M) and the DeBERTa-v3-small NLI cross-encoder.
- The generator is 1.5 B parameters (about 3 GB). It is optional; without it the template answers alone.
- The SQLite database is about 6 MB; each dense index is 1.6–3.2 MB.
- Development ran on the Data Lab (NVIDIA A6000); the demo runs on a laptop CPU or Apple Silicon.

## 9. Recommendations

1. **Complete the relevance check.** The answer-type part (counts, dates) exists (§7.3). The trial, drug and source-type part does not: before answering, the question's named trial, drug and source type must occur in the evidence; otherwise abstain or answer partially.
2. **Add a structured route for counts, dates and aggregates** (enrolment, earliest/latest dates, largest trial) over the registry metadata. The answer-type check currently abstains on these questions (§7.1, §7.3).
3. **Improve semantic questions:**
   - switch the dense model to bge-small;
   - re-tune the semantic router weights on dev;
   - consider domain query rewriting (§7.2).
4. **Make retrieval fully deterministic:** sort tied RRF scores by chunk id and keep named trials in a fixed order (§6.4b).
5. **Finish verifying the reference set** (34 exact/semantic/temporal/relational items remain), then rerun the evaluation once and report numbers on verified items only.
6. **Prefer the template generator where correctness matters most.** A bigger LLM is not automatically better here; any generator should keep the verifier in front of the user.
7. **Put responder direction and threshold into the outcome key** (≥10-point improvement vs ≥5-point deterioration), so the measure rule can explain differences like the EMPULSE KCCQ odds ratios (§7.5).

## 10. AI usage

The system was developed with AI assistance (Anthropic Claude). The phase-by-phase log is `AI_USAGE_LOG.md`, and the formal
declaration is `docs/AI_USAGE_DECLARATION.md`. The declaration records:
- the significant prompts;
- what the AI generated;
- how it was verified;
- the corrections made after errors were found, among them a swapped trial-name mapping, a checker bug, Python-version issues and several false facts found on dev queries.

## 11. References
`docs/REFERENCES.md` (BM25, RRF, DistilBERT, DeBERTa-v3 NLI, sentence-transformers, FAISS/HNSW, Qwen2.5, data sources).
