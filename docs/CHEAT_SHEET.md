# Exam cheat sheet: likely questions, short answers

## Concept
- **Why not "just RAG"?** RAG retrieves text and lets a model write. This system extracts *structured* results
  (Evidence Frames), compares them with explicit rules (scope, time, terminology, measure), plans per trial, and
  verifies every generated sentence against its source. The generator is the least important part.
- **What is an Evidence Frame?** One result as a record: trial, population, analysis set, intervention,
  comparator, outcome (canonical id), timepoint, statistic, value, CI, p-value, scope, source chunk. PICO plus
  time and statistic.

## 4A
- **Duplicates:** exact duplicates by SHA-256; near-duplicates by MinHash signatures + LSH buckets (Jaccard of word
  shingles). A near-identical chunk about a different trial is kept, because the same sentence template with other
  numbers is not a duplicate.
- **Incremental:** BM25 keeps postings and document lengths, so `add()` updates df, N and avgdl. FAISS gets
  `add_with_ids` for new chunks only. Nothing is rebuilt.
- **Back-matter:** disclosures, funding, acknowledgements, references and patient counselling text are detected by
  heading/content rules and excluded from indexing and extraction. They produced false relations and personal names.

## 4B
- **BM25:** for each query term, IDF(t) · tf·(k1+1) / (tf + k1·(1 − b + b·|d|/avgdl)), summed over the terms.
  - IDF = ln(1 + (N − df + 0.5)/(df + 0.5)): rare terms count more.
  - k1 = 1.5: term-frequency saturation.
  - b = 0.75: length normalisation.
  - Written from scratch in `src/retrieval/bm25.py`.
- **RRF:** score(d) = Σ over rankings of w / (60 + rank). It uses ranks only, so BM25 and cosine scores need no
  normalisation. k = 60 is from Cormack et al. (2009).
- **Router:** intent → weights.
  - exact: BM25 0.7 / dense 0.2 / graph 0.1
  - semantic: 0.2 / 0.7 / 0.1
  - relational: graph 0.5
  - Named trials → one BM25 list per trial + an Evidence-Frame list.
  - Relational / multi-hop: one chunk per trial guaranteed.
  - Temporal: date filter + timepoint boost.
- **Best result (test, 51 items):** router MRR 0.509 [0.40, 0.62], vs BM25 0.327 and fixed hybrid 0.318. The
  Evidence-Frame list matters most: without it MRR falls to 0.376.
- **Why is dense alone weak (hit@5 0.235)?** The questions turn on trial names, outcome names and numbers, where
  lexical and graph matching are better. Dense is only the best on lay-language questions.

## 4C
- **Three tasks:** intent classification (fine-tuned DistilBERT), NLI / contradiction detection (DeBERTa-v3-small
  cross-encoder), NER + relation extraction (dictionary + spaCy).
- **Fine-tuning:** about 400 generated questions from 84 templates. An overlap filter (cosine > 0.85) removed 27
  that were too close to evaluation queries. Validation uses held-out *templates*, so memorised wording doesn't
  count.
- **Results (eval queries):**

  | Model | Accuracy | Macro-F1 |
  |---|---|---|
  | rules | 0.56 | 0.44 |
  | TF-IDF + logistic regression | 0.67 | 0.62 |
  | **DistilBERT** | **0.82** | **0.77** |

  DistilBERT has 67 M parameters, runs at 2.26 ms per query and trained in 3.6 s.
- **Why DistilBERT:** a short-text, 6-class task with little data. It is 40 % smaller and 60 % faster than BERT
  and keeps 97 % of its language understanding (Sanh et al., 2019); a bigger model would overfit the templates.

## 4D
- **Plan:** queries naming two or more trials (or classified multi-hop) are decomposed into one sub-query per
  trial, with the other trial names removed.
- **Gather and combine:** a structured lookup of the asked outcome in each trial's registry results, then the
  contradiction engine combines the evidence.
- **Ablation, retrieval level:** coverage of the named trials rose from 0.952 to 1.0 on test (7 queries, 1
  improved).
- **Ablation, answer level (this is the brief's "depends on combined evidence"):** on 7 multi-trial test questions,
  every named trial gets a supported sentence in the verified answer:
  - full plan: 7/7 (value accuracy 1.0)
  - one retrieval: 5/7 (0.75)
  - one passage: 4/7 (0.25)

  On dev, full = one retrieval (the router already covers the trials). Small samples, so indicative only.

## 4E
- **Rule order:**
  1. entity
  2. measure / terminology
  3. scope
  4. reporting period
  5. reported differently
  6. consistent
  7. genuine contradiction
  8. unexplained
- **Genuine contradiction:** opposite *significant* directions, or NLI ≥ 0.80 between text-only frames when no rule
  explains the difference. NLI can't override two results with the same conclusion.
- **Example:** DELIVER 0.82 (full set) vs 0.83 (LVEF < 60 % subpopulation) = scope, not a contradiction. DAPA-HF
  HR 0.75 (time to first event) vs rate ratio 0.75 (all events) = different measures, even though the value is the
  same.
- **The five sections:** facts / conflicts (+ explained) / inferences / missing / uncertainty, each with source
  references.

## 4F
- **Verifier (no LLM self-check):** checks each sentence of the answer for
  - a valid citation;
  - every number in a cited source;
  - every trial named in a cited source;
  - NLI, as an advisory warning only.

  Missing evidence → retrieve again with k×2 (up to 2 retries) → abstain.
- **Independent evaluation:** corrupted reference sentences (number, trial, direction, citation removed,
  invented).
  - The three rules catch 100 % of number, trial, uncited and invented errors, with 4/55 false alarms; F1 0.965.
  - Direction flips: 0/9 by rules.
  - NLI as a gate: catches 3/9 direction flips, but rejects 22 correct sentences; F1 0.926.
- **Why is NLI advisory?** A rule fixed in advance: it may block only if it raises dev F1. Dev F1 was 0.98 without
  vs 0.914 with. Decided on dev; test agrees.
- **Why the original text and not the frame?** Otherwise the verifier would check the generator against our own
  extraction, a circular check.

## 4G
| Factor | Result | Choice |
|---|---|---|
| Model size (test value accuracy) | template 0.61, Qwen 0.5B 0.17, 1.5B 0.20, 3B 0.51; tokens/s 69 / 56 / 43; 24–82% of raw LLM sentences unsupported | template first, 1.5B when the template has nothing: dev 0.455 + every open question answered; test 0.634 |
| Context (dev grid) | rule picks 6 passages × 1200 chars; 3 × 300 ties on accuracy and lost only on the tie-break (was the pick in 03062cb) → not a robust difference | 6 × 1200 |
| Chunk size (dev) | 256 best or tied for BM25 and dense; 128 loses context, 512 dilutes | 256 |
| Embedding model | bge-small slightly better than MiniLM (one dev query); no measurable effect inside the router | MiniLM (smallest/fastest); recommend bge-small |
| Exact vs HNSW | ~1,000 vectors: exact < 0.004 ms; HNSW 70× build time, up to −5.5 % recall | flat |
| Retrieval depth (router) | hit@k 0.41 / 0.61 / 0.69 / 0.75 at k = 1 / 5 / 10 / 20 | k = 5 for evidence; retry with 10 and 20 |
| Latency | template ≈ 0.06 s end to end; LLM ≈ 1 s on GPU; ingestion 40 s for 24 documents | – |

## "Why did your numbers change between two runs?"
Same code, data and configuration (git diff empty). Python randomises string hashing per process, and the named
trials are kept in a set of strings, so tie order in RRF and the source order in prompts can change. Effect: one
ablation row (router − dense, MRR 0.518 → 0.508) and the LLM abstain/unsupported rates by ≤ 0.02; value accuracy and
every dev choice unchanged. Fix: deterministic tie-break. The official run is `03062cb`.

## Evaluation protocol
- 53 test / 15 dev, separate. Every choice is made on dev; the system was frozen before reading test.
- Recall numbers are lower bounds (1–2 labelled snippets per item).
- Bootstrap 95 % CIs (1000 resamples).
- Reference answers drafted by AI, verified by me against the original sources.

## "Why does the demo use the template, not Qwen?"
Qwen 1.5B/3B crash when loading on the Mac. The template needs no model, was the most accurate generator on test
(0.61 vs 0.51 for 3B) and has the fewest unsupported sentences (1 % vs 24–82 %). LLM results come from the GPU server.

## Failures (know these)
1. **Aggregate metadata questions** ("which trials started in 2019", "largest trial") have no single chunk with
   the answer → needs a structured SQL route.
2. **Lay-language questions** ("frailer", "started in hospital", "parts of the world") → vocabulary gap; semantic
   hit@5 0.29.
3. **Support ≠ relevance:** T51/T52 get cited but irrelevant answers instead of abstaining → needs a relevance
   check. Not fixed after seeing test. Partial fix from dev query D06: "how many / when" questions are no longer
   answered with hazard ratios.
4. **Direction errors:** not caught by rules; NLI is unreliable on registry text.
5. **Extraction errors** found on dev and fixed: total events read as CV death, sensitivity/subgroup read as
   overall, cut sentences, prognostic associations. FDA label tables are not extracted on purpose.

## "What would you do next?"
1. A relevance check in the verifier.
2. An SQL route for aggregates.
3. bge-small plus re-tuned semantic weights.
4. Report the final numbers on verified items only.
