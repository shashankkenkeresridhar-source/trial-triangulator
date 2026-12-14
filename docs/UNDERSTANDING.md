# Understanding TrialTriangulator

Plain-English explanations of every component, for the demo and the professor's questions. One section per phase.

---

## P0: Project setup

### What it does
- **One settings file** (`configs/default.yaml`) holds every number that could be tuned (chunk size, BM25 k1/b, top-k, model names, thresholds). The code reads it with `load_config()`; nothing is hard-coded.
- **Config hash**: `config_hash()` turns the whole config into a 10-character fingerprint (SHA-256 of the sorted settings). Every results file stores it, so each number in the report can be traced to the exact settings that produced it.
- **Overrides**: an experiment calls `load_config(overrides={"retrieval": {"top_k": 3}})`. Exactly one value changes and everything else stays the same, which is what a fair experiment needs.
- **Shared logging**: each module calls `get_logger(__name__)`. Every line has a time, level and module name, and is written to the screen and to `logs/`.
- **Environment check** (`python -m scripts.check_env`): tests Python, every library, the Apple GPU (MPS), both FAISS index types, the spaCy model, the `.env` keys and Ollama, then saves the hardware specs to `results/hardware.json`.
- **Zero-key mode**: the config says `provider: auto` (try Claude, then Ollama, then extractive). An examiner without an API key can still run everything.

### Why this way
- The brief demands **reproducible execution** and **no fabricated results**: pinned versions + one config + config hash + saved outputs make every number re-runnable.
- **4G** asks for measured trade-offs on the available hardware. The measurements mean nothing unless we record the machine (M2, 8 GB).
- Secrets (API key, email) live in `.env`, which is never committed, because the repository is public.

### Alternatives rejected
- Hydra / pydantic settings: more powerful, more to explain; plain YAML is enough.
- MLflow / W&B tracking: overkill for one person; CSV + config hash gives the same traceability.
- Docker: best isolation, but extra setup and not required by the brief.

### Weaknesses
- The lock file targets macOS on Apple Silicon with Python 3.11; other machines need it re-generated.
- No full test suite (time trade-off); correctness is checked through the evaluation and small sanity checks.

### Likely questions
1. **How do I reproduce your results?** Clone, install the pinned requirements, rebuild the data from `data/manifest.csv`, run `python -m eval.run_all`. Each results file shows the config hash it came from.
2. **Why YAML instead of constants in the code?** So experiments change one value at a time without editing code, and so the final configuration sits in one place that the report justifies.
3. **What happens if there's no API key?** The provider order falls back to the local Ollama model, then to extractive answers; previously generated answers are replayed from `cache/llm/`.
4. **Why record hardware?** Latency and memory are only meaningful together with the CPU and RAM they were measured on.

---

## P1a: Finding trials that have all three source types

### What it does
`python -m scripts.discover_candidates` measures, for each candidate *evidence space* (one drug class in one condition, listed in `configs/evidence_spaces.yaml`), how many trials have:
1. **Registry results.** ClinicalTrials.gov API v2: completed phase-3 trials with ≥300 participants and posted results (`hasResults`).
2. **A usable open-access publication.** The registry record lists PubMed ids. NCBI E-utilities `elink` maps each PubMed id to a PMC id, and `efetch` downloads the PMC record. It's usable only if the full text (`<body>`) is there **and** it carries an open licence (e.g. Creative Commons).
3. **An FDA review that could cover the trial.** openFDA's `drugsfda` endpoint lists the FDA applications for the drug and their "Review" documents. A review dated *after* the trial finished could contain it; P1b confirms by searching the review text for the trial id.

### Why this way
- **Decide with data, not guesses.** Large trials are often published in paywalled journals, so we measure availability before committing.
- **Legal use.** NCBI allows only E-utilities, OAI-PMH, BioC and the PMC Cloud Service for automated PMC retrieval, and licences vary per article, so the licence is recorded for every article.
- **Politeness and traceability.** `src/utils/http.py` limits the request rate, retries temporary errors and caches every raw response in `data/raw/http_cache/`.

### Weaknesses
- "Review after completion" is a heuristic; it is confirmed in P1b.
- The registry's PubMed links are entered by sponsors (RESULT) or linked automatically (DERIVED); some RESULT links are secondary papers, not the main results paper.

### Likely questions
1. **Why these three sources?** They are independent views of the same trial: what the sponsor reported to the registry, what was published, and what the regulator concluded. Differences between them are exactly what requirement 4E asks us to explain.
2. **Why only open-access articles?** The brief requires a legally usable dataset; only open-licensed articles may be stored and processed.
3. **How do you know the FDA review covers the trial?** At this step we don't; P1b searches the review text for the trial's NCT id or acronym.

---

## P1b: Building the corpus

### What it does
`python -m scripts.fetch_corpus` downloads the approved trials (`configs/corpus.yaml`):
1. **Registry records** (ClinicalTrials.gov JSON). Before saving, it **deletes the fields that can hold personal data**: contact persons, investigators, site contacts, and the results point-of-contact.
2. **Publications.** For each trial it takes the open-licensed PMC papers found in P1a, scores them, and keeps the best 2. Scoring prefers registry "RESULT" links, the trial name in the title, mentions of the primary outcome and hazard ratios, and CC BY over No-Derivatives licences. A paper shared by two trials is stored once and tagged with both.
3. **FDA reviews.** It finds review PDFs (Integrated / Multidiscipline / Summary / Medical / Statistical review) in the FDA approval packages and extracts their text. It keeps a PDF only if the text mentions a corpus trial by NCT id, the sponsor's study number, or the trial name. Scanned PDFs without a text layer are excluded.
4. It writes `data/manifest.csv` (URL, date, licence, SHA-256 per document), `data/DATASET_CARD.md` and `results/p1_corpus/corpus_report.md`.

### Why this way
- **Personal data** (brief Section 3): removed at the moment of storage, so it can never reach the index.
- **FDA reviews name trials by the sponsor's study number** (e.g. "D169CE00001") more often than by NCT id, so we search for both.
- **Case-sensitive names:** "DELIVER" and "DETERMINE" are also ordinary English words; trial names are written in capitals, so names are matched case-sensitively and ids case-insensitively.
- **SHA-256 in the manifest:** anyone who re-downloads can prove they got byte-identical files (or see that a source was updated).

### Weaknesses
- A review that only refers to "the trial" or a different spelling is missed (false negative).
- The publication score is a hand-made heuristic, not a learned model; the choice is shown in the report so a person can check it.

### Likely questions
1. **Why is raw data not in GitHub?** Licences (No-Derivatives, terms of use) and size. The manifest + scripts rebuild it, and the hashes prove it's the same data.
2. **How do you know a FDA review belongs to a trial?** Its text contains the trial's NCT id, the sponsor's study number or the trial name; the counts are in the report and the manifest.
3. **What personal data could there be in public trial data?** Names, phone numbers and emails of contact persons and investigators in the registry. We delete those fields before saving.

---

## P2: Ingestion (requirement 4A)

### The pipeline in one sentence per step (`src/ingest/pipeline.py`)
1. **Hash check:** SHA-256 of the file. Already stored → skip. Same name but new content → the old version and everything derived from it is replaced.
2. **Parse** (`loaders.py`): every format becomes the same `Document` → `Sections` structure.
   - **Registry JSON:** protocol fields become readable text. **Results tables become row-text** ("Empagliflozin: 415 | Placebo: 502"), because retrievers and language models read text, not nested JSON.
   - **JATS XML:** abstract, nested sections ("Results > Subgroups"), tables as row-text. **Author names and references are not indexed** (privacy and noise).
   - **PDF:** text with a quality check. If pypdf returns gibberish, **pdfminer.six** is tried, and an unreadable PDF is reported as "needs OCR", never silently indexed. Running headers/footers are removed, words broken at line ends are repaired, and sections are split at numbered headings ("8.1 Review of ...").
   - **HTML / TXT / other JSON:** for uploads.
3. **Normalise** (`normalize.py`): one dash character, no invisible characters, tidy whitespace. No lowercasing or stemming at this stage: the stored text is what citations point into.
4. **Chunk** (`chunking.py`): windows of 256 words with a 32-word overlap, **never across a section boundary**, cut at a sentence end where possible. Character offsets point into the saved full text, so the UI can highlight the exact passage.
5. **Deduplicate** (`dedup.py`): an exact hash, plus **MinHash + LSH** for near-duplicates (see below). The first copy is indexed; later copies are linked to it ("index once, link duplicates").
6. **Classify** (`classify.py`): document type and section type with TF-IDF + Logistic Regression.
7. **Entities** (`entities.py`):
   - a hand-made dictionary (`configs/domain_terms.yaml`): TRIAL, DRUG, OUTCOME, POPULATION, ANALYSIS_SET, each with a canonical id;
   - sponsor study numbers taken automatically from the registry;
   - spaCy for DATE, PERCENT and GPE. PERSON is never stored.
8. **Relations:** (subject, predicate, object) triples, e.g. (dapagliflozin, tested_in, NCT03619213) or (NCT03057951, reports_effect_on, cv_death_or_hhf), each with its evidence.
9. **Evidence Frames** (`frames.py`): registry results are read directly from the JSON; text frames come from sentences containing an effect estimate with its confidence interval.

Everything is stored in **SQLite** (`src/storage/db.py`). New chunks are marked `indexed = 0`, so P3 embeds **only the new ones**. That is the "add documents without rebuilding" requirement.

### MinHash in plain words
Turn each chunk into its set of 5-word phrases. Two chunks are near-duplicates if their sets overlap a lot (Jaccard = shared / all ≥ 0.8). Comparing every pair is slow, so each set is summarised by 128 "minimum hash values". The chance that two sets share a minimum equals their Jaccard similarity, so the share of equal minima *estimates* it. LSH groups the 128 values into bands and only compares chunks that agree on a whole band.

### Problems found while testing, and how they were fixed (good viva material)
| Problem | Fix |
|---|---|
| "OR" (odds ratio) matched the word "or" in "death or HHF" | Abbreviations HR/OR/RR are matched only in capitals, as whole words |
| "cardiovascular death or *adjudicated* hospitalisation for heart failure" was labelled just "cardiovascular death" | Composite rule: if both parts occur joined by "or", it is the composite outcome |
| spaCy tagged "KCCQ", "CI" and "LVEF >" as organisations, and "5988" as a date | ORG dropped; a DATE must look like a date; clinical entities come from the dictionary |
| A PDF line break split "…worsening heart failure or CV death ⏎ with a hazard ratio of 0.82" | A single line break is layout, not a sentence end |
| Header/footer removal deleted real sentences in short documents | Only applied to PDFs with ≥ 8 pages |
| One classifier fold had no example of a class with only 1–2 documents (FDA reviews) | Classes with < 2 documents are excluded from cross-validation and reported |
| "DELIVER" and "DETERMINE" are also ordinary English words | Trial names are matched case-sensitively |

### Honest limitations
- The section classifier is evaluated against **weak labels from headings**. Its accuracy measures agreement with those rules, not with human judgement.
- The document-type classifier has very few FDA documents (2–3), so its result for that class is weak evidence.
- Text frames come from regular expressions: they find "HR 0.79 (95% CI 0.69–0.90)" reliably but miss estimates written differently. They never guess a missing slot; it stays empty.
- The terminology map is hand-made for this evidence space. **You must check it** (`configs/domain_terms.yaml`).

### Likely questions
1. **Why chunk by section instead of fixed windows over the whole document?** A chunk should mean one thing ("adverse events", "primary outcome"); crossing sections mixes topics and makes citations confusing.
2. **What makes indexing incremental?** The file hash check, chunk-level dedup against everything already stored, and `indexed = 0` flags: P3 only embeds and adds new chunks.
3. **Why is the registry turned into text AND kept as JSON?** Text for retrieval and reading; JSON for exact numbers in Evidence Frames (the most trustworthy source).
4. **How do you avoid storing personal data?** Registry contact/investigator fields are deleted at download (P1b); author lists and references are not indexed; spaCy PERSON entities are never stored.
5. **Why TF-IDF + Logistic Regression for classification?** The classes differ strongly in vocabulary, a linear model is fast and explainable (we print the most indicative words per class), and it is evaluated with whole documents held out.

---

## P2.1: Fixes after looking at the real corpus

| What the real report showed | Why it matters | Fix |
|---|---|---|
| The document-type model's top features for FDA reviews were "farxiga", "dapagliflozin" | **Shortcut learning:** both FDA reviews were about dapagliflozin, so it learned the drug, not the document style. An empagliflozin review would be misclassified. | Drug names, trial names and numbers are masked ("xentityx", "xnumx") before TF-IDF. Top features became style words ("the applicant", "time frame"). |
| DAPA-HF's primary outcome ("CV death, hospitalization **due to** HF or **urgent HF visit**") was labelled `cv_death` | 4E compares frames by outcome id; a wrong id means a wrong comparison | Synonyms added; composite rules accept "or / and / , / composite"; a 3-part rule for DAPA-HF's definition |
| spaCy GPE tags: "hf", "kansas city" (from the KCCQ name), "abbott" | noise | GPE dropped as well |
| FDA frames with trial "?" (one review discusses both DELIVER and DAPA-HF) | unusable frame | Trial = the sentence's trial, else the ONE trial named in the chunk, else the document's single trial |
| 3-word chunks like "Conditions: Heart Failure" | useless retrieval hits | Short registry fields merged into one "Study overview" section |
| EMPEROR-Preserved FDA review: text quality 0.03 with both extractors | its fonts carry no text mapping; only OCR could read it | Recorded as a third kind of known gap (technical). Not indexed as gibberish. |

The P2 report now has a table **"Registry primary outcomes → canonical outcome id"**. Check every row by eye; it's the base of the contradiction checks.

---

## P3: Retrieval (requirement 4B)

### Six strategies, one engine (`src/retrieval/engine.py`)
| Strategy | What it does | Good at |
|---|---|---|
| `bm25` | lexical scoring, **implemented from scratch** | exact terms: NCT ids, trial names, numbers |
| `bm25_expanded` | BM25 + synonyms from the term map (weight 0.5): "HFpEF" also searches "preserved ejection fraction" | terminology differences |
| `dense` | sentence embeddings + FAISS (cosine similarity) | paraphrases: "heart still pumps normally" ≈ "preserved ejection fraction" |
| `graph` | entities + relations: drug → trials, population → trials, outcome → trials | "which trials tested dapagliflozin?" |
| `hybrid` | RRF fusion of all three with fixed weights | baseline for the router ablation |
| `router` | RRF with weights chosen per query, plus a date filter and timepoint boost | everything, adaptively |

### BM25: formula and a worked example you can redo on paper
score(D,Q) = Σ IDF(q) · tf·(k1+1) / (tf + k1·(1 − b + b·|D|/avgdl)), with IDF(q) = ln(1 + (N − df + 0.5)/(df + 0.5)), k1 = 1.5, b = 0.75.

Three chunks (after removing stop words): D1 = empagliflozin reduced heart failure hospitalization (5 tokens), D2 = placebo group heart failure (4), D3 = dapagliflozin reduced cardiovascular death (4). Query: "empagliflozin heart failure". N = 3, avgdl = 13/3 = 4.333.
- IDF(empagliflozin) = ln(1 + 2.5/1.5) = ln 2.667 = **0.981** (rare → high)
- IDF(heart) = IDF(failure) = ln(1 + 1.5/2.5) = ln 1.6 = **0.470** (common → low)
- D1: length factor = 1 − 0.75 + 0.75·5/4.333 = 1.115; tf-part = 2.5/(1 + 1.5·1.115) = 0.935. Score = 0.935 · (0.981 + 0.470 + 0.470) = **1.797**
- D2: length factor = 0.942; tf-part = 2.5/(1 + 1.5·0.942) = 1.036. Score = 1.036 · (0.470 + 0.470) = **0.974**
- D3: shares no query term → **0**

These are exactly the numbers the code produces. Note: "heart" contributes MORE in D2 (0.487) than in D1 (0.440), because D2 is shorter. That's length normalisation at work.

**Incremental:** BM25 is just counts (N, df, tf, lengths). Adding a chunk updates the counts; IDF is computed at query time. Adding a third "empagliflozin" chunk to a 2-chunk index lowers IDF(empagliflozin) from 0.693 to 0.470 with no rebuild.

### Reciprocal Rank Fusion
RRF(d) = Σ_r w_r / (60 + rank_r(d)). It uses ranks instead of scores, because BM25 scores, cosine similarities and graph counts are on different scales. A chunk ranked well by several retrievers wins.

### The router (transparent rules; the fine-tuned classifier joins in P6)
NCT id, number or quoted phrase → **exact** (BM25-heavy). "before 2022" or "at 12 weeks" → **temporal** (date filter + timepoint boost). "which trials", "tested", or a drug/population without a named trial → **relational** (graph-heavy). Two trials or "compare/versus" → **multi_hop** (decomposed in P7). Otherwise → **semantic** (dense-heavy). The UI shows the features that fired.

### Two kinds of time (`temporal.py`)
- **Calendar time of the evidence** ("before 2022") → filter on the document date. Documents without a date are kept: unknown ≠ outside the range.
- **Time inside the trial** ("at 12 weeks", "week 12") → boost for chunks mentioning that timepoint in any spelling.

Mixing them up is a classic error: a 2021 paper can report 12-week results.

### FAISS exact vs approximate
- **IndexFlatIP** compares the query with every vector: always correct, and slower as the collection grows.
- **IndexHNSWFlat** walks a small-world graph and visits only some vectors: faster, but can miss neighbours. We store the embeddings, so 4G can compare both on the same vectors.

### Limitations
- The router rules are hand-made. Their weights are starting values, tuned later on the dev set only.
- The stop-word list includes "trial", "study" and "patients", because they're in nearly every chunk of this corpus. That's a corpus-specific choice.
- Synonym expansion is only as good as the hand-made term map. Multi-word synonyms are split into single words, so generic words ("test", "min") are added with weight 0.5.
- FDA review headings are detected from the PDF layout and are sometimes wrong (a numbered objective became a heading "1 To compare the effect of…").
- Names of FDA reviewers can still appear in FDA review text outside the excluded sections; they are public officials in a public document, and the NER never stores PERSON entities.

### P3c: what the real output showed, and the fixes
Reviewed `results/p3_retrieval/examples.md` (5 development queries, real corpus):
- **Back-matter ranked #1.** For "EMPEROR-Preserved primary outcome hazard ratio" the router's top hit was "Article Information > Sources of Funding"; for the HFpEF paraphrase, an FDA reviewer roster ("Approach to the Review") and two "Disclosures" chunks were in the top 5. They contain the right words but no evidence, and disclosures list author names, which this project says it does not index. **Fix:** headings like disclosures, funding, acknowledgements, author contributions, article information, approach to the review, and table-of-contents chunks (dot leaders "....... 37") are no longer searchable. They stay in the database, so the documents remain complete.
- **The chunk that holds the answer could not be found by name.** The EMPEROR-Preserved registry results chunk (with the HR) never contains "EMPEROR-Preserved": the indexed title was cut at 150 characters, and the long official title puts the acronym at the end. **Fix:** a trial context header "[EMPEROR-Preserved NCT03057951]" in front of every registry chunk and every chunk of a publication about one or two trials (not FDA reviews: they cover several trials). Only the indexed text changes, not the displayed text. This is the "contextual chunk header" idea.
- **Named trials were only a soft hint.** **Fix (router only):** for each trial named in the query, one extra BM25 ranking restricted to that trial's chunks is added to the RRF (weight 0.5 each). For relational queries, the trials found by graph expansion count as named.
- **"Compare DAPA-HF and DELIVER" returned mostly one source.** **Fix (router only):** for relational / multi-hop queries with 2+ focus trials, the top-k first takes the best chunk of each trial, then fills up by score ("coverage guarantee").
- `hybrid` gets none of the router-only fixes, so "router vs hybrid" in 4G stays a clean ablation.
- **Not fixed on purpose:** "does the drug help people whose heart still pumps normally" fails for every strategy (no lay-language synonyms, MiniLM misses the paraphrase). Adding "pumps normally" to the term map would just be fitting one dev query. It stays as a documented failure, and P9 compares the three embedding models on it (`compare_retrievers --dense-models all`).
- What worked already: the temporal router (top 3 = the EMPERIAL week-12 results), graph paths (the 5 dapagliflozin trials, the 4 six-minute-walk trials), and BM25 expansion (it fixed the 6MWD query that plain BM25 got wrong). Latency: every strategy under 12 ms on 1140 chunks.
- Test: `python tests/test_p3c_retrieval.py` rebuilds the three failures on invented data and checks the fixes.

### P3d: the second real run, and why P3c was not enough
- **What P3c fixed for real:** back-matter is gone from every top 5 (no funding, disclosures or reviewer rosters). bge-small now finds the EMPEROR-Preserved "Brief summary" at rank 1 for the lay-language query; the router has it at rank 3. The relational query now returns chunks for all 5 dapagliflozin trials instead of 4× DETERMINE.
- **What P3c did NOT fix:**
  1. The EMPEROR-Preserved registry HR chunk was still not in the top 5. The trial header could not help *inside* the trial's own chunks: the three EMPEROR-Preserved publications carry the same header and repeat "primary outcome" and "hazard ratio" more often, so BM25 still ranks them first. Word overlap cannot tell "the chunk with the overall HR" from "a subgroup paper that talks about the HR".
  2. "Compare DAPA-HF and DELIVER" was "covered" by FDA label chunks that name both trials, so the coverage step was satisfied without any DAPA-HF-specific evidence. The router's top 5 became 5 FDA chunks, some irrelevant (win ratio, DAPA-CKD indication).
  3. My synthetic test passed because it was too easy: one short registry chunk and no competing publications. **Lesson:** a test only proves a fix if it fails without the fix. The P3d test is built so that BM25 alone ranks the publications first, and it is checked to fail when the fix is switched off.
- **P3d fixes:**
  - **Evidence Frame ranking.** If the query asks for a result (statistic words, or a named outcome) and a trial is in focus, the chunks with an Evidence Frame for that trial form one more RRF list (weight 0.5): matching outcome first, then primary/secondary as asked, then registry > publication > FDA. This is the project's structured extraction (P2) feeding retrieval, not more word-matching. Registry first is a stated prior: the registry result is the sponsor's structured submission for the whole randomised population, while secondary publications often report subgroups.
  - **Trial-specific lists.** With 2+ focus trials, a chunk that belongs to several of them is left out of the per-trial lists and the coverage step. It can still rank through the normal lists.
  - **Graph membership.** A chunk counts as "about trial X" when its document is X's registry record or a publication about X, not only when its text names X. Registry result chunks never repeat the trial name, so the graph could never find them before.
  - **Frame → chunk link (ingestion bug).** A long registry outcome is split into several chunks; the frame was linked to the first one, but the "Statistical analysis … HR 0.79" line is usually in the last. Now the frame points at the chunk that contains its statistical-analysis line, so citations will highlight the number. Needs a database rebuild.
  - **`scripts/explain_rank.py`**: for a query and a target document, shows the target's rank in every fused list, its BM25 term contributions, its frames, and whether each top-5 result actually contains an effect estimate. This is the failure-analysis tool for P9.
- **Embedding models, first impression (5 dev queries, not a result):** bge-small was best on the lay-language and relational queries; PubMedBERT returned FDA patient-counselling text for the lay query (it matches lay wording to patient leaflets) and was strong on the multi-hop query. MiniLM stays the default until P9 measures all three on the dev set.

### Likely questions
1. **Why implement BM25 yourself?** The brief requires one algorithm from scratch, and BM25 is the standard lexical baseline. Implementing it means I can explain every term and show per-term contributions in the UI.
2. **Why RRF instead of adding normalised scores?** Ranks are comparable across retrievers; scores aren't. RRF needs no score calibration, and k = 60 keeps one retriever from dominating.
3. **Why does dense retrieval need the document title and heading in the embedded text?** A chunk such as "HR 0.79 (0.69–0.90)" means nothing alone; with "EMPEROR-Preserved | Results > Primary outcome" in front it becomes findable.
4. **When does the graph retriever beat BM25?** When the question names a drug or population but not the trial: "which trials tested dapagliflozin" needs the drug → trial edges.

### P3e: third real run, P3 closed, and a data bug in the config
- **P3d worked where it was aimed.**
  - The EMPEROR-Preserved query: the registry primary-outcome chunk is now **#2** (it was outside the top 5). explain_rank shows why: frames list #1, graph #1, BM25 only #8. Its extracted frame is HR 0.79 (95% CI 0.69–0.90), registry, primary outcome, the published primary result.
  - #1 is a chunk of the HRQoL secondary paper whose first estimate is HR 0.83. That is very likely a subgroup (KCCQ tertile) estimate. Retrieval can't settle that; it's a **scope** question for P7: frames extracted from text must carry their subgroup, or the contradiction engine would report 0.79 vs 0.83 as a conflict.
  - Ranks 3–5 are the registry's secondary outcomes (HHF 0.73, CV death 0.91, all-cause death 1.00). They are related evidence, not errors.
  - The comparison query: router #1 is now the DELIVER registry "CV death" result, and the top 5 has DAPA-HF registry results and the DAPA-HF FDA review. The DAPA-HF registry chunks found are composite outcomes. Whether the registry lists CV death on its own for DAPA-HF is checked with explain_rank before it goes into the evaluation set; if not, DAPA-HF CV death exists only in the FDA review, which is a good cross-source example.
- **Decision: retrieval tuning stops here.** Five development queries are enough to find bugs, not to tune weights. Any further change is decided on the ~15 dev queries in P9, with metrics.
- **The bigger finding: two trial pairs were swapped in the config.** The registry overview in examples.md reads "(NCT03877237). DETERMINE-reduced", and its participant flow (156 + 157 = 313) matches "313 in DETERMINE-Reduced" in the pooled DETERMINE paper. The config said NCT03877237 = DETERMINE-Preserved. The EMPERIAL design paper registers NCT03448406 as EMPERIAL-Preserved and NCT03448419 as EMPERIAL-Reduced; the config had them the other way round. The error came from the AI writing the config in P1 (lower NCT number assumed = "Reduced" for both pairs) and nobody checking ids against names.
  - **Effect:** every time a publication said "DETERMINE-Reduced" or "EMPERIAL-Preserved", the NER linked it to the other trial, and so did text-based frames and relations. Registry-based frames were correct (their trial id comes from the record itself). The evaluation set was not written yet, so no gold answers were affected.
  - **Fix:** both config files corrected; `scripts/check_trial_names.py` compares every id with the registry record's acronym and titles, and `build_corpus_db` refuses to build if any id/name pair disagrees. The two generated reports (DATASET_CARD.md, corpus_report.md) are corrected with `--fix-reports`.
  - **Lesson for the report:** hand-written mappings are data too and need the same validation as extracted data. The check now runs automatically.

### P3f: what the rebuild report showed (2026-12-14)
- **Check passed:** all 10 trial ids match their registry titles; DATASET_CARD and corpus_report corrected (4 lines each). 24 documents in 40 s; 1068 searchable chunks (72 back-matter chunks no longer searchable). The registry primary-outcome table is unchanged and correct, now under the right names (e.g. EMPERIAL-Reduced = NCT03448419, 6MWD median difference −4.0 m (−16 to 6)).
- **Cross-trial "duplicates" were hiding evidence.** The report listed DETERMINE-Reduced arm text as an exact duplicate of DETERMINE-Preserved, and the EMPERIAL-Reduced planned-outcome chunk as a near-duplicate (0.85) of EMPERIAL-Preserved. Marking them as duplicates removed them from search, so a question about EMPERIAL-Reduced's planned outcome could only find EMPERIAL-Preserved's chunk: correct-looking text, wrong trial. **New rule:** a chunk is a duplicate only if both documents share at least one trial. Twin-trial copies are still detected and listed in the report ("cross-trial twins"), but stay searchable. FDA s026 repeating the s020 label text is still a duplicate (both are about DAPA-HF).
- **Back-matter still produced relations.** Report example: (DAPA-HF, mentions_drug, empagliflozin) from a disclosure sentence about the EMPEROR-Reduced committee. The back-matter rule now lives in `src/ingest/backmatter.py` and ingestion extracts no entities, frames or relations from those chunks.
- **Classifier shortcut, again:** "dapa xnumx" was a top registry feature: registry arm labels write "Dapa 10 mg", which the masking missed. "Dapa" and "Empa" are now drug synonyms (case-sensitive), so they are tagged and masked.
- Cosmetic: the report printed `np.str_('discussion')`; fixed.

**P3c questions**
- **Why not just filter to the named trial?** A hard filter loses evidence that names the trial in another way (an FDA review table). A per-trial ranking inside RRF boosts the trial's chunks without removing the rest.
- **Why is the coverage guarantee only for relational / multi-hop?** Those questions are about several trials by definition. For a single-trial question it would change nothing.
- **Isn't changing retrieval after looking at results overfitting?** The 5 queries are development examples, not evaluation queries. The fixes are general (back-matter, missing names, trial coverage), and the one query whose fix would only be a dictionary hack was left as a failure. The evaluation set is written separately in P5 and never used for tuning.

**P3d questions**
- **Isn't "registry first" a bias?** Yes, a stated one. The registry result covers the full randomised population and is the sponsor's structured submission; secondary publications are often subgroup analyses. For a question about "the primary outcome HR", that is the right default. For a subgroup question, the outcome/subgroup words still pull the publication chunks up through BM25 and dense.
- **Why was the frame linked to the wrong chunk?** The pipeline took the first chunk whose heading matched the outcome title. A long outcome is split into several chunks with the same heading, and the HR is in the last one. It's now matched by the statistical-analysis line and the value.

**P3f question**
- **Isn't keeping cross-trial duplicates against "index once"?** "Index once" is about the same evidence appearing twice. A sentence in the EMPERIAL-Reduced record and the same sentence in the EMPERIAL-Preserved record are statements about two different trials. Detection still finds them (and the report lists them); only the decision to hide one changed.

## P5: Evaluation set

### What it is
- `eval/queries.jsonl`: **53 test queries**: exact 12, semantic 7, temporal 8, relational 7, multi-hop 9, conflict 6, unanswerable 4. Each has a reference answer, the numbers an answer must contain (with CI), the expected behaviour, and evidence snippets copied verbatim from corpus chunks, with source links.
- `eval/dev_queries.jsonl`: **15 dev queries** (the 5 P3 examples + 10 more). Only these may be used for tuning (router weights, thresholds, prompts).
- `eval/VERIFICATION_CHECKLIST.md`: the student checks every item against the original source and marks it with `eval.mark_verified`. The AI drafted, the student verifies: the brief's "independently verified reference answers".
- `eval/check_registry_answers.py`: a second, mechanical check that reads the **raw** registry JSON (not the database, not the frames), so an ingestion bug can't make a wrong reference answer look right.

### How the items were made
- Drafted by the AI from the uploaded database (`eval/draft_items.py`); `eval/build_eval.py` refuses to write the files if any snippet is not found verbatim in the named document, if ids repeat, if a test query is too similar to a dev query (word-overlap Jaccard ≥ 0.6), or if there are fewer than 50 test items. The first build caught 8 snippets that didn't match (the registry gives "95.04% CI", not "95% CI": alpha-adjusted intervals) and one test query too close to a dev query.
- The draft check also caught a wrong item: D13 was drafted as "unanswerable" (stroke in EMPEROR-Preserved), but the safety table lists ischaemic stroke as a serious adverse event (35/2989 vs 42/2996). It's now "partial_missing": counts exist, but no effect estimate.
- Coverage of requirement 4E (conflicts): two primary HRs in DELIVER (full set vs LVEF <60%: scope); registry 0.79 vs SBP paper 0.80 in EMPEROR-Preserved (analysis population/model: scope); DELIVER KCCQ "Rate Ratio" in the registry vs "win ratio" in the FDA review (terminology); EMPULSE same win ratio with p 0.0027 vs 0.0054 (reporting); DELIVER planned ~11000 vs 6263 enrolled (planned vs actual); EMPEROR-Reduced overall vs Europe subgroup (scope). None is a genuine contradiction. That's realistic for well-reported trials, and it's what the system must recognise.
- Missing information (4F): DAPA-MI has no OA publication; no FDA review for EMPEROR-Reduced; the EMPEROR-Preserved review body has no usable text layer (not a scan: fonts without Unicode mapping; cover pages readable), previously called a scanned PDF; sotagliflozin is not in the corpus; DAPA-HF's registry has no CV-death-only outcome (FDA review only, dev item D05).

### Extraction problems found while drafting (fix in P7, report in the failure analysis)
1. **Effect direction:** the registry lists groups as "Placebo vs 10 mg Empagliflozin", and the frames copied that order into intervention/comparator. Direction must come from the outcome data, not the group order.
2. **Statistic labels:** DELIVER's KCCQ analysis is stored as `rate_ratio` because the registry says "Rate Ratio (RR)", though the method is "Win Ratio".
3. **Outcome mapping:** EMPULSE "CV death or heart failure event" was mapped to `cv_death`, and DAPA-HF "recurrent HF hospitalisations and CV death" (total events) to `cv_death_or_hhf`. Composites need the same care as the primary outcomes got in P3b.
4. **Confidence level:** EMPEROR registry intervals are 95.04% / 95.03% (alpha spending), not 95%. Comparisons should keep the stated level.
5. **Registry quirk:** EMPERIAL-Preserved's placebo arm is typed ACTIVE_COMPARATOR in the registry.

### Likely questions
- **Who verified the answers?** I did, against the original sources (links in the checklist). The AI drafted them from the corpus with verbatim snippets; the registry numbers are also cross-checked automatically against the raw registry JSON by code that doesn't share anything with the pipeline.
- **Why so few "genuine contradictions"?** These trials are well reported; real conflicts between registry, paper and FDA review are rare. The hard part, and what the brief asks, is *not* calling scope, terminology and reporting differences contradictions. A system that flags 0.82 vs 0.83 in DELIVER as a contradiction is wrong.
- **How do you keep test and dev apart?** Separate files; the build checks for identical or near-identical queries; only dev is used for tuning; the intent classifier's training templates are checked against both (P6, cosine > 0.85 = rejected).

## P4: The application (Streamlit)

### Brief requirement → tab
| Brief (section 6) | Tab | What happens |
|---|---|---|
| upload new documents | Upload | file → P2 pipeline (format detection, classifier, exact/near-duplicate check, entities, relations, frames) → only its new chunks are added to BM25 and the dense index (no rebuild) |
| submit unseen queries | Investigate | router retrieval; the extracted Evidence Frames of the retrieved chunks as "supported facts" with sources; simple missing-information checks; passages with query words in bold |
| inspect evidence | Evidence inspector | the chunk highlighted inside its document text (character offsets from P2), predicted document/section type, trials, licence, duplicate status, entities, relations, frames |
| compare retrieval strategies | Compare retrievers | the six strategies side by side, latency, and the overlap (Jaccard) of their top-k |

Plus **Triangulation (preview)**: all frames for one outcome across trials and sources. By default only registry frames (structured, reliable); text-extracted frames on request, because their outcome/trial labels can be wrong (found while drafting P5). Classifying the differences is P7.

### Design decisions
- **Extractive first.** Without an LLM, the answer *is* the extracted evidence with its source. The UI says that conflict classification (P7) and verified generation (P8) come later, rather than faking them.
- **All logic in `src/app/backend.py`**, the Streamlit file only draws. The back end is tested without a browser; `tests/test_app.py` runs the real app headless (Streamlit AppTest).
- **Example queries come from the dev set only**, so a demo never shows a test query.
- **Incremental indexing** is the same code path as `build_index` (only chunks not yet in BM25 are added). Tested: a new TXT note was ingested, linked to DELIVER by the trial tagger, got an Evidence Frame, was searchable immediately, and uploading the same file again was detected as an exact duplicate.
- **Threads:** Streamlit runs scripts in several threads and shares the cached engine, so the SQLite connection allows cross-thread use and every database access goes through one lock. Fine for a single-user demo; a multi-user service would need a connection per request.
- **Dense retrieval is optional:** the app switches it off when no dense index or sentence-transformers is present, so it still starts (BM25 + graph) on a machine without the models.

### P4b: what the first real use showed (Mac, query "the DELIVER hazard ratio one")
- **The table showed DELIVER's 0.83 alone, as if it were the primary result.** The registry has two primary analyses: 0.82 (0.73–0.92) in the full analysis set, which matches the published result, and 0.83 (0.73–0.95) "for LVEF <60% Subpopulation". Only the 0.83 chunk was retrieved, so nothing showed that 0.82 exists. Not a registry/publication contradiction: a scope difference (it's test item T44). **Fix:** when a registry result is retrieved, all other registry analyses of the same trial + outcome + primary/secondary are added from the database (marked "not retrieved"), and the app warns that several estimates exist and the outcome titles must be compared.
- **Text-extracted frames are not reliable yet.** In DELIVER's frames: HFimpEF subgroup HRs (0.74, 0.62, 0.38) labelled as the primary composite or CV death with no subgroup marker; a sentence with several estimates attaches the wrong outcome to each (the regex pairs a number with the nearest outcome words); FDA frames with no trial (16 of 113 text frames). **Fix for now:** only registry frames are "supported facts"; text frames appear separately as "candidates" with their sentence and a warning. The real fix (subgroup/population detection, one outcome per estimate, trial assignment) is P7, and P9 measures text-frame precision on a sample.
- **P4c:** the gap check only fired for numeric questions about a named trial, so DAPA-MI's missing publication went unmentioned (query "which trials used a win ratio"). Now every Investigate answer shows a source-coverage table (registry / publications / FDA reviews per trial in the evidence) and the curated known gaps from `configs/corpus.yaml`.
- The earlier "No gaps detected" was wrong for this case; the checks now include several estimates for one outcome and the presence of text-extracted estimates.

### Known limits
- Uploaded documents get the default embedding model only; the other models catch up at the next `build_index --models all`.
- Sponsor study numbers of an uploaded registry record become synonyms only after a restart (the tagger is built at start-up).
- The missing-information notes are simple checks (no frame for a focus trial, no estimate in the passages); the real verifier is P8.

### Likely questions
- **How do you show incremental indexing in the demo?** Upload a file, show the ingestion report (chunks, duplicates, frames, time), then search for it at once. Upload it again → "skipped_exact_duplicate".
- **Why Streamlit?** The brief says a simple interface is enough; Streamlit keeps it in Python, so the UI calls exactly the code that is evaluated.

- **(P4b) Isn't 0.82 vs 0.83 a contradiction between registry and paper?** No. Both numbers are in the registry: 0.82 for everyone randomised, 0.83 for the LVEF <60% subpopulation (a pre-specified dual primary analysis). The paper's headline 0.82 matches the registry's full-set result. The app now shows both and says why they differ.

## P6: Transformer language understanding (brief 4C)

### Which "at least three tasks", and where
| Task (brief list) | Component | Trained / fine-tuned? |
|---|---|---|
| **Intent classification** | `src/nlu/intent.py`, `scripts/train_intent.py`: DistilBERT fine-tuned on 6 query intents | **fine-tuned (the required trained component)**; baselines: TF-IDF + logistic regression, and the rule-based router |
| Named entity recognition | `src/ingest/entities.py`: dictionary tagger (trials, drugs, outcomes, populations) + spaCy transformer-free NER for dates/percent | dictionary + pretrained |
| Relationship extraction | `src/ingest/pipeline.py` relations (tested_in, enrolled, reports_effect_on, …) | rule/structure-based |
| Semantic similarity | dense retrieval (MiniLM / bge-small / PubMedBERT embeddings) | pretrained, compared in P9 |
| Natural language inference / contradiction | `cross-encoder/nli-deberta-v3-small` in the contradiction engine | pretrained (P7) |

### The intent classifier
- **Why intents:** the router decides retriever weights and whether to decompose a question. The P3 router uses hand rules; P6 tests whether a fine-tuned model reads intent better, especially lay wording ("does it help people whose heart still pumps normally"), which rules can't see.
- **Labels:** exact, semantic, temporal, relational, multi_hop, unanswerable (= out of scope: other drugs, trials or topics).
- **Data:** ~400 questions from 84 hand-written templates (14 per label) filled with real slot values from `configs/domain_terms.yaml`, plus out-of-corpus drugs/trials/topics for "unanswerable". Written independently of the evaluation set.
- **Leakage control:** every generated question is compared with every evaluation query (test + dev); above cosine 0.85 (MiniLM embeddings and TF-IDF) it is removed. The removed questions are saved in `results/p6_intent/overlap_removed.csv`.
- **Honest validation:** split by *template*, not by question: 3 whole templates per label are held out, so the validation questions have wording the model never saw. A random split would leak template wording and inflate accuracy.
- **Real test:** the evaluation queries (written separately). Two exclusions, both stated in the report: 'conflict' items (no intent label; their predicted intents are listed), and corpus-gap items (T50, T53, D05, D13): their wording is ordinary ("main findings of the DAPA-MI paper"), and knowing that the corpus lacks the paper is the verifier's job (4F), not the intent's.
- **Why DistilBERT:** 66M parameters, a few ms per query, ~97% of BERT's understanding at 60% of the size; intent depends on phrasing and structure that n-grams miss. Full fine-tuning is cheap at this size (seconds on the GPU), so no parameter-efficient method is needed.
- **Settings** (`nlu.intent` in the config, fixed before training): max length 64, 4 epochs, lr 5e-5, batch 16, AdamW with 10% warm-up, seed 42. Nothing is tuned on evaluation queries; if a setting is changed, it's decided on the held-out templates only.

### Baseline results (sandbox, before the GPU run)
TF-IDF + LR: 0.34 accuracy on held-out templates, 0.61 on the evaluation queries; rule router 0.34 / 0.54 (it has no unanswerable class). The held-out-template score is low for both, which shows the split is hard (unseen wording), as intended. DistilBERT numbers come from the GPU run.

### Likely questions
- **Isn't template data too easy?** That's why validation holds out whole templates and the real test is the separately written evaluation set. If DistilBERT only memorised templates, it would fail both.
- **Why can't the classifier spot "the DAPA-MI paper isn't in the corpus"?** It reads the question, not the corpus. Missing evidence is found after retrieval by the verifier (P8). The two jobs are separate on purpose.
- **Did you look at the evaluation results and then change the templates?** No. Templates were written first; after seeing results, nothing was changed based on evaluation queries (any change would need to be justified on the held-out templates).

## P7: Multi-step retrieval (4D) and the contradiction engine (4E)

### Brief → code
| Brief | Code | What it does |
|---|---|---|
| 4D decompose complex queries | `src/triangulate/planner.py` `plan()` | intent (fine-tuned DistilBERT, else rules) + trials/outcomes from the graph; ≥ 2 trials or multi-hop intent → one retrieval step per trial (`"<trial> <question without the other trial names>"`) |
| 4D retrieve intermediate evidence | `execute()` | each step has its own top-k, so trial B's evidence can't be crowded out by trial A |
| 4D combine findings / depends on combined evidence | `investigate()` in `src/app/backend.py` | Evidence Frames from all steps → contradiction engine per trial and outcome → cross-trial inference. Each plan also runs the undecomposed query and reports its trial coverage ("single 1/2 vs decomposed 2/2"); P9 measures this over the evaluation set |
| 4E conflicts vs reporting period / entity / scope / terminology | `src/triangulate/contradiction.py` `compare()` | one category per pair: entity, different measure, terminology, scope, time point, consistent, reporting, **genuine contradiction**, unexplained difference |
| 4E present separately | Investigate tab | 1 supported facts · 2 conflicting evidence (+ explained differences) · 3 inferences · 4 missing information · 5 uncertainty, each with source references |
| 4C NLI | `src/nlu/nli.py` | pretrained DeBERTa-v3 NLI cross-encoder, a second signal only for unexplained text-vs-text differences |

### The decision rules (in order, first match wins)
1. Different trials → **entity** (a comparison, never a contradiction).
2. Different statistic: same value *and* interval → **terminology** (DELIVER KCCQ: registry "Rate Ratio" = FDA "win ratio" 1.11); otherwise → **different measure** (DAPA-HF first-event HR 0.75 (0.65–0.85) vs total-events rate ratio 0.75 (0.65–0.88): equal by coincidence, not comparable).
3. Different scope (overall vs subpopulation/subgroup, or different population) and different value → **scope** (DELIVER 0.82 full set vs 0.83 LVEF <60%).
4. Different time points and different value → **reporting period**.
5. Same value: interval differs, p differs by > 25 %, or confidence level differs → **reporting** (EMPULSE win ratio 1.36, p 0.0027 vs 0.0054); else **consistent**.
6. Different value: intervals on opposite sides of the null (both significant) → **genuine contradiction**. Two text sentences with NLI P(contradiction) ≥ 0.80 → **genuine contradiction**.
7. Otherwise → **unexplained difference**: shown under "conflicting evidence" for a human, not called a contradiction.
Value tolerance 0.005 (equal at two decimals): 0.82 vs 0.83 is a real difference.

### Extraction fixes (found in P5 / P4b)
- **Direction:** intervention = non-placebo arm, comparator = placebo (registry lists groups in any order).
- **Statistic:** registry "Rate Ratio" with method "Win Ratio" → win ratio.
- **Confidence level** kept (95.04 % / 95.03 % in EMPEROR: alpha spending).
- **Scope:** registry "…Subpopulation", "LVEF <60%" → subpopulation; text sentences about subgroups (HFimpEF, tertiles, regions, "in patients with …") → subgroup, with the phrase as population.
- **Outcomes:** "(First and Recurrent)", "Recurrent Heart Failure Event", "total … events" → total-events outcomes (`total_hhf`, `total_hhf_and_cv_death`), checked before the first-event composites; "heart failure event" → worsening HF (EMPULSE). Checked on all 67 registry outcomes: 6 secondary outcomes changed (all correct), the 14 primary outcomes unchanged.
- **Text frames:** the outcome is read between the previous estimate and this one (three estimates in one sentence get three outcomes); the trial is the nearest one named before, if the chunk names several.

### P7c: what the first real dev check showed (fixed, decided on DEV queries only)
- **A false fact:** D05 showed "DAPA-HF cv_death: rate ratio 0.75, significant". The FDA sentence was about *total* events (HF hospitalisations, first and recurrent, plus CV death), but the words right before the number were "CV death". Rule: a rate ratio, or a sentence about recurrent/total events, with an HF/CV-death outcome → the total-events outcome. A wrong fact is worse than a missing one, so this mattered most.
- **Duplicates:** the same sentence in two overlapping chunks gave two identical conflicts (D12) → one frame per distinct result.
- **Structured lookup step:** D07 asked about NT-proBNP in EMPULSE; the registry chunk wasn't in the top 5, so the outcome filter fell back to "everything". Now the plan also looks up the asked outcome for every trial in play directly in the registry frames (a structured retrieval step next to the text retrieval steps: 4D).
- **List questions** ("which trials tested dapagliflozin") are answered by the graph; numbers, conflicts and inferences are no longer shown for them unless the question asks for a result.
- **Out-of-scope warning** only when DistilBERT is ≥ 0.9 confident and the question names no known trial or outcome (D14 "how many DAPA-HF patients were iron deficient" was misclassified as out of scope).
- Confirmed on the real data: D01's HRQoL-paper HR 0.83 is now "scope (baseline scores <62.5)"; DELIVER 0.82 vs 0.83 is "scope (subpopulation)"; HFimpEF results are "scope"; EMPULSE p 0.0027 vs 0.0054 is "reporting"; DELIVER CV death 0.88 registry is corroborated by the FDA review.

### P7d: second dev check (fixed, decided on DEV queries only)
- **Primary-endpoint sentences mislabelled.** The FDA review's "sensitivity analyses for the primary endpoint ... Deaths adjudicated as undetermined were excluded (HR 0.72 ...)" and "a subgroup analysis of the primary composite endpoint by NYHA class (HR 0.90 / 0.63)" became *DAPA-HF CV death* facts, because the nearest outcome word was "death". Now: "primary (composite) endpoint" before the number → placeholder `primary_endpoint`, resolved to the trial's registry primary outcome **only if the registry has exactly one** (DETERMINE has three → left unresolved, never guessed). Sensitivity analyses get scope `sensitivity`, so they are explained as scope, not shown as the result.
- **Unrecognised outcome → unrelated numbers.** D07 (NT-proBNP: the registry title says "NTproBNP"), D13 (stroke) and D15 (serious adverse events) had no outcome id, so the outcome filter fell back to *all* results. Vocabulary extended, and the fall-back removed: if the asked outcome has no extracted result, the answer says so (missing information) instead of showing other outcomes.
- **"Compare X and Y on Z" never reported a missing result** (the missing check only ran for questions with HR/CI words) → also runs when an outcome is asked. D05 now says that DAPA-HF has no extracted CV-death result in the retrieved evidence.
- **Anchor choice without a registry frame:** the first frame was the anchor, so DELIVER's HFimpEF subgroup rate ratio 0.68 became the fact and the overall 0.77 the "explained" one. Now overall scope first, then publication before FDA.
- **Sponsor questions** (D10): the `sponsored_by` relation existed but the graph produced no path for it → added.

### P7e: third dev check (fixed, dev queries only)
- **Scope is decided per estimate, not per sentence.** The DAPA-HF iron paper writes "primary end point (HR 0.74 [0.65-0.85] in the trial overall) was consistent in patients with (0.74 [0.58-0.92]) and without (0.81 [...]) iron deficiency". The sentence rule called all three "subgroup" and missed the subgroup wording in the abstract, so the iron-deficient subgroup HR became DAPA-HF's primary-endpoint fact (D14). Now: an explicit "overall" next to the number → overall; subgroup wording before it → subgroup; a P for interaction in the sentence → subgroup; sensitivity wording → sensitivity.
- **"Worst case scenario"** (curly quotes in the FDA PDF) now counts as a sensitivity analysis: the HR 0.85 was shown as a DAPA-HF CV-death fact (D12).
- **Sentence fragments** starting lower-case ("a HF event (...) was 16.3% versus 21.2% ... HR 0.74") are read together with the previous sentence for the outcome; it was labelled "worsening HF" instead of the primary composite.
- **Numbers in the question** (D12 "0.74 and 0.75 ... contradiction?") are matched to the results they belong to, and the answer says they are different endpoints/measures (4E terminology).
- **Cross-trial inference** also uses overall text results when a trial has no registry result (DELIVER win ratio).

### P7f: fourth dev check (P7e made one thing worse; fixed, dev queries only)
- **Regression from P7e:** per-estimate scope only looked at the text since the previous estimate, so in "In participants with HFimpEF, dapagliflozin reduced the primary (HR 0.74), first worsening HF (0.84), CV death (0.62) and total events (RR 0.68)" only the first estimate stayed a subgroup. The other three became "overall" and produced a false **genuine contradiction** (0.68 vs FDA 0.77) and an unexplained conflict (CV death 0.88 vs 0.62). Now a subgroup phrase anywhere before the estimate in the sentence applies, plus a phrase directly after it.
- **Chunk-start fragments:** chunks overlap, so a sentence cut at the start of a chunk ("those censored due to non-CV death ... (HR 0.85 ...)", "a HF event ... HR 0.74") is complete in the previous chunk. The cut copy had lost its context ("worst case scenario", "primary composite of CV death or") and was the source of the remaining false DAPA-HF facts. Cut-off first sentences now give no frame; PDF bullets ("x A ...") are not treated as cut-offs.
- **Same point estimate, different population** (DAPA-HF 0.74 overall vs 0.74 iron-deficient) is a scope difference, not "reported differently".
- **NLI guard:** two results with the same conclusion (both significantly below 1) are never called a genuine contradiction, whatever the NLI model says about the two sentences. The NLI model scored 0.949 on two sentences about different populations: evidence for the failure analysis that sentence-level NLI is not reliable on its own here.

### Known limits (for the failure analysis)
- **FDA table rows** ("CV Death 245 (2.9) 249 (2.9) 0.98 (0.82, 1.17)") are not extracted: the label tables mix trials outside the corpus (DECLARE-TIMI 58, DAPA-CKD) with no trial name in the row, so the numbers would be attributed to the wrong trial and create false contradictions. Consequence: DAPA-HF's CV-death HR 0.82, which exists only in an FDA table, is retrieved as a passage but not as a frame.
- **Unstated analysis differences:** EMPEROR-Preserved registry 0.79 vs the SBP paper's 0.80 (its own model, 5,793 patients) comes out as "unexplained difference", because the paper's sentence doesn't state a different population. The evaluation set expects "scope" (T45). I left this as a failure instead of adding a rule for this one case.
- **NLI** is weak on numbers; it's only a second signal, never the main rule.

### Likely questions
- **Why rules for contradictions, not a model?** The categories are defined by structured fields (trial, measure, scope, time, value, interval), which the frames already hold. Rules are exact, explainable ("scope: overall vs subpopulation") and testable on the real cases (`tests/test_contradiction.py`). NLI adds a learned signal only where structure runs out.
- **What makes something a *genuine* contradiction?** Same trial, outcome, measure, scope and time, and the results point in opposite significant directions, or the two statements contradict each other according to NLI. A small numeric difference without a stated reason is not enough. It's flagged as unexplained, because declaring a contradiction that is really an analysis detail is exactly the error the brief warns about.
- **How do you prove the answer needs the combined evidence?** Every multi-trial plan reports how many trials one undecomposed retrieval covers vs the decomposed plan, and the final table has one row per trial from different steps; the P9 ablation runs this over all multi-hop evaluation queries.


## Eval set: what is and is not checked (honest status)
- **Drafted by the AI** from the corpus database (53 test, 15 dev). The brief asks for *independently verified* reference answers: that is only true once the student has checked each item against the original source. Until then the evaluation numbers are provisional.
- **Automatic checks (what they prove):** every evidence snippet occurs verbatim in the processed corpus text (the evidence exists, not that the answer is right); test vs dev queries are not near-duplicates (word overlap only, Jaccard < 0.6); `check_registry_answers` compares registry numbers with the raw registry JSON, read independently of the pipeline (51 MATCH: the number is right, not that it belongs to the right question).
- **Not machine-checked:** numbers from publications and FDA reviews, the expected behaviour labels (especially the conflict items, whose categories were designed together with the contradiction engine), and whether the two `unanswerable` items really are absent from the corpus.
- **Relevance labels are incomplete:** each item names one or two relevant snippets; other chunks may also answer it, so recall@k is a lower bound.
- **Possible bias:** the items were written by the same AI that built the system, after retrieval existed. Disclosed in the report; the student's verification and the failure analysis are the counterweight.
- **Changes after drafting:** only dev items were edited after seeing system output (D13 behaviour; the D05 cross-check fix was in the checker, not the item). Test items: `git log -- eval/draft_items.py`.


## P8: generated answers and their verification (4F)

**Pipeline** (`backend.answer`): investigate (P7) → numbered sources → generator → verifier → (retry with larger k) → answer / partial / abstain.

- **Sources** (`src/llm/generate.py: build_sources`): one source per supported fact or explained difference, taken from the ORIGINAL chunk text (a window around the number), not from the extracted frame. So the verifier checks the generator against the documents, not against our own extraction. Plus the top passages (for questions that have no number, e.g. "are higher endothelin-1 levels bad news") and the knowledge-graph links.
- **Generators:** `template` is the baseline: one sentence per fact, no model. It can only restate the extraction, so it abstains on questions whose answer is in a passage but not in a frame (D02, D08, D09, D15 in the sandbox check). `hf:Qwen/Qwen2.5-0.5B-Instruct` / `1.5B` are small local instruction models (transformers, greedy decoding, no API key). Every model answer is cached in `cache/llm/` (committed) with its latency and token counts, so the evaluation can be replayed without a GPU.
- **Verifier** (`src/verification/verifier.py`): splits the answer into sentences and checks each against the sources it cites:
  - *citation*: cites an existing source id;
  - *numbers*: every number occurs in a cited source (numeric match, 0.8 = 0.80; source headings count, e.g. "Week 12");
  - *entities*: every trial named belongs to a cited source;
  - *NLI*: the cited source does not contradict the sentence (P ≥ 0.5, fixed in advance).
  Sentences saying something is missing are accepted only if the missing-information check found that gap. Unsupported sentences are removed and listed with the reason.
- **Additional retrieval / abstention:** no supported sentence, or an asked trial/outcome without evidence → retrieve again with k×2 (max 2 retries, stops early if the larger k gives the generator nothing new) → if still nothing supported: abstain.
- **Why this is not "asking the LLM if it is right":** no check uses the generator. Three are deterministic rules; the fourth is a separate NLI model.

**Independent evaluation** (`scripts/eval_verifier.py`): claims are not generated; they are the reference answers' sentences (should pass) and controlled corruptions of them (should fail): changed number, swapped trial, flipped direction, citation removed, invented result. Per check and per combination (ablation). Sandbox run on the test split without NLI (old DB, 0 items verified yet): citation+numbers+entities catch 100% of number, trial, uncited and fabricated corruptions, **0 of 9 direction flips** (no rule looks at wording: that is what NLI is for → the server run with NLI shows whether it helps), false alarms on 4 of 55 gold sentences:
  - T37: "9718" is a sum (3730 + 5988); the verifier has no arithmetic, so derived numbers are flagged. Correct behaviour, but a limitation.
  - T44 / T45: participant counts (6263, 4372, 5988) are in the reference answer but not in the evidence chunks → the reference item's evidence is incomplete (student check).
  - T53: "text quality 0.03" comes from the corpus-gap note, not from a source.
- **Known limits:** sentence splitting is rule-based; a claim that combines two sources' numbers must cite both; NLI on long registry chunks is weak (it was trained on short sentence pairs), so the number and trial rules carry most of the weight.

### P7g (frame fixes shipped with P8)
- Prognostic associations are not drug effects: "top fifth vs bottom fifth of NT-proBNP: HR 3.52", "a doubling of ET-1 was associated with HR 3.23", "HFimpEF vs EF > 40% (REF)" are skipped when the sentence names no study drug.
- FDA "the composite endpoint" (without "of …") = the primary composite: the worst-case sensitivity HR 0.85 is now the primary endpoint's sensitivity analysis, not "CV death".
- A fact that exists only for a subgroup (DELIVER worsening HF 0.84, HFimpEF) gets an uncertainty line: no overall result was found.

### P8b: first server run (what it showed and what changed)
- **Verifier with NLI (test split):** the three rules catch every number, trial, missing-citation and invented-result corruption, but **no direction flip** (0/9). NLI as a gate caught 3/9 direction flips but rejected **18 of 55 correct reference sentences** (false alarms 0.07 → 0.34; F1 0.965 → 0.935). Cause: the premise was a 600-character registry window, while the NLI model was trained on sentence pairs. Changes: (1) the NLI premise is now the source sentence that best matches the claim (+ the next one); (2) whether NLI may *remove* a claim (gate) or only *warn* (advisory) is decided on the DEV split by a rule stated in advance: gate only if it raises F1 on dev over the three rules (`results/p8_verifier/nli_decision.json`). The test split is only reported, never used for this choice.
- **Qwen2.5-0.5B abstained on every dev query.** It answered "The sources do not contain this information" (9 tokens) even when the sources held the answer, cited with invented tags ("[SA1]", "[DELIVER]"), and in D05 copied DELIVER's numbers for DAPA-HF. The verifier rejected that D05 sentence (no valid citation, numbers and trial not in the source): the system abstained instead of stating a wrong fact, which is what it should do, but the generator is too weak. Changes: a stricter prompt with one worked example, the question moved to the end, the "does not contain" answer only "if none of the sources is relevant"; 1.5B and 3B added for the 4G model-size comparison.
- **Template baseline found two source-window bugs:** the window around an estimate was placed at the first occurrence of the number (often another result's CI bound), so the cited source lacked the estimate (D12 HR 0.85 "0.96 not in source"); and two results from the same chunk shared one window (D12 HR 0.72). Now the window is anchored on the value followed by its own CI bound, and each estimate gets its own window if needed.
- **"the composite\nendpoint":** PDF text keeps line breaks, so the P7g rule never fired on the real FDA sentence. All keyword patterns in the frame extractor now accept any whitespace.

### P8c: second P8 run (dev only)
- **NLI decision (dev):** rules F1 0.98, with NLI as a gate 0.914 → NLI is **advisory** (shown as a warning, never removes a sentence). Test, reported only: 0.965 vs 0.926, the same direction. NLI on its own flags 22/55 correct reference sentences, also with sentence-level premises: on registry-style text ("Hazard Ratio (HR) 0.74 (95% CI …)") the model is unreliable.
- **Qwen 1.5B** answers D01, D02 and D05 with supported claims; 0.5B answers D01 only. Both still abstain on long prompts (D04 1466 tokens, D12 1730 tokens) → measured in P9 (context length).
- **Fixed:** (1) qualitative sentences ("Yes, the drug helped people whose heart still pumps normally") passed unchecked because they had no number or trial name; they now need a valid citation. (2) Graph links were one source each, so "trials A, B, C [S8]" failed the trial check although every link was in the sources; the links are now one source.

## P9: evaluation and resource-constrained optimisation (4G, section 5)
`python -m scripts.run_experiments all` → `results/p9/report_*.md`. Every choice is made on the **dev** split; test is only reported. The system was frozen before the test results were read: test failures go into the failure analysis, not into fixes.
- **retrieval:** every strategy + router ablations (without per-trial lists, without the frame list, without dense) on dev and test; hit@k, evidence recall@k, MRR with bootstrap 95% CIs; per query type; latency; retrieval depth k = 1…20; embedding model comparison (MiniLM, bge-small, PubMedBERT).
- **indexing:** FAISS exact (flat) vs approximate (HNSW, three settings): recall vs exact, build time, query time.
- **chunks:** 128 / 256 / 512-word chunks: BM25 and dense recall, number of chunks, how often a snippet is cut by a boundary.
- **decomposition (4D ablation):** coverage of the named trials with one retrieval vs the decomposed plan.
- **generation:** context length grid (1/3/6 passages × 300/600/1200 characters) on dev with Qwen 1.5B → chosen context; then template vs Qwen 0.5B / 1.5B / 3B on dev and test: value accuracy (the reference value appears in the VERIFIED answer), correct abstention, abstain rate, unsupported claims in the raw output, generation latency, tokens/s, end-to-end latency.
- **Sandbox preview (old DB, no dense, template; NOT the reported numbers):** router hit@5 0.61 on test vs BM25 0.49 and hybrid 0.59; the frame-list ablation lowers hit@1 from 0.41 to 0.33. Template on test: value accuracy 0.59, but it answers both `abstain` items (T51 FDA review of EMPEROR-Reduced, T52 sotagliflozin / SOLOIST-WHF) with unrelated, correctly cited facts → **the verifier checks support, not relevance**: a known limitation for the failure analysis (no fix after seeing test).

## P10: final configuration, report and demo
- **Generator decided on DEV** (`results/p9/generation.json`, rerun after P10e): template first, Qwen2.5-1.5B only when the template has nothing. Dev value accuracy 0.455 (ties with template and 3B), but it is the only option that answers every open question. On test (reported only): 0.634 value accuracy, 60% of open questions answered, abstain rate 0.132; it does not abstain on the two `abstain` items and answers the count question T03 wrongly (report §7).
- **Context:** 6 passages × 1200 characters (dev rule after P10e; 3 × 300 tied on accuracy and lost on the tie-break, so the difference is noise). **Embedding:** MiniLM kept (bge-small better by one dev query; no measurable effect inside the router). **Index:** flat.
- On a Mac the generator runs in float16 on Apple Silicon (MPS) to fit in 8 GB; `scripts/warmup.py` checks every component before the demo.
- Deliverables: `docs/REPORT.md`, `data/DATASET_CARD.md`, `docs/AI_USAGE_DECLARATION.md`, `docs/DEMO_SCRIPT.md`, `docs/CHEAT_SHEET.md`, README rewritten.

### P10c: the official P9 run is `03062cb`
Two complete runs with identical code, data and configuration. Only one ablation row (router − dense) and the Qwen abstain/unsupported rates moved, by ≤ 0.02, plus timings. Cause: named trials are kept in a Python set of strings, and string hashing is randomised per process, so tie order in RRF and the order of sources in the prompt can change (19 new cached answers). Documented in report §6.4b; the deterministic tie-break is a recommendation and was not applied, so the reported run matches the submitted code.

### P10e: answer-type check (dev D06) and the Mac default
- D06 "How many participants were randomised in NCT03036124?" got four supported but irrelevant hazard ratios. `answer_type()` recognises count and date questions; for them the template does not list effect estimates, and the missing-information section says that counts/dates are not extracted. Affected items: D06, D14, T03, T25, T37 (the "enrolment" alternative was dropped because it matched T34, a threshold question).
- On macOS the app starts with the template generator, and no model is ever loaded on a cache miss: Qwen segfaults on the demo Mac (process crash, can't be caught). `TT_GENERATOR` and `TT_ALLOW_LLM=1` override this.
- Needs one more server run of `run_experiments generation` and `decomposition` so the report matches the code.
