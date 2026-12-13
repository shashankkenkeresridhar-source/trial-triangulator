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
