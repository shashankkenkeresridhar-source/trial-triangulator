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
