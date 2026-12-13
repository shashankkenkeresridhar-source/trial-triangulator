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
