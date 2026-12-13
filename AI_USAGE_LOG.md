# AI Usage Log

One entry per phase, feeding the AI usage declaration required by brief Section 6.
Tools: Anthropic Claude (in the Claude app; later Claude Code in VS Code).

---

## P0: Project setup (2026-12-13)

**What I asked**
- Reviewed the exam brief with the AI and asked it to list ambiguities and ask me rather than assume.
- Rejected a friend's prompt (different domain, Windows setup) and asked for an original design. Chose the healthcare-research domain (clinical-trial evidence triangulation) from three options the AI proposed.
- Adapted the resulting master prompt to a 40-hour schedule ("PART A, 40-Hour Sprint Edition") and asked the AI to execute P0.

**What the AI generated**
- Folder layout, `configs/default.yaml`, `src/utils/config.py` (config loading, overrides, config hash), `src/utils/logging_setup.py`, `scripts/check_env.py` (libraries, torch + MPS, faiss index types, spaCy, `.env` keys, optional Claude ping, Ollama, hardware → `results/hardware.json`).
- `requirements.in` and a pinned `requirements.txt` resolved with `uv` for macOS arm64 / Python 3.11, prebuilt wheels only.
- `CLAUDE.md`, `README.md` skeleton, `.gitignore`, `.env.example`, this log, `docs/UNDERSTANDING.md`, `docs/REFERENCES.md`.

**How it was verified**
- By the AI (Linux test environment, Python 3.11): the lock resolves for macOS arm64 from wheels only; config, logging and `check_env` ran; all non-torch libraries imported; spaCy NER ran; faiss exposes both index types. The torch / sentence-transformers / accelerate stack could **not** be test-run there (CPU-torch download blocked), so it is verified by `check_env` on my Mac.
- Data-source terms and model existence (ClinicalTrials.gov, PMC OA, openFDA, MeSH, NLI and embedding models, Qwen2.5 Ollama tags) were checked on the official pages on 2026-12-13; see `docs/REFERENCES.md`.
- By me: *[TO FILL IN: `python -m scripts.check_env` summary line on my Mac]*

**What was corrected**
- *[TO FILL IN]*

---

## P0b: Move to the university Data Lab server (2026-12-13)

**What I asked**
- Moved development from my 8 GB MacBook to my university Data Lab (JupyterHub) because of memory limits and network access to the data sources. Asked the AI to plan the use of credits (weekly reset) and of GPU vs CPU images.
- Chose to have the AI write the code in the Claude app while I run it on the server and paste back the output.

**What the AI generated**
- `scripts/setup_datalab.sh`: installs uv, a Python 3.11 `.venv`, the PyTorch build matching the server's NVIDIA driver (CPU fallback), the pinned dependencies; saves `results/env_freeze_linux.txt`.
- `requirements-linux.txt` (pinned for Linux x86_64 / Python 3.11, torch excluded on purpose).
- `scripts/check_env.py` extended for NVIDIA CUDA (device name, VRAM) and Linux CPU detection.
- Updated `CLAUDE.md` (hardware, workflow, credit rules) and README (Data Lab setup).

**How it was verified**
- By the AI: the Linux lock resolves from prebuilt wheels; the setup script's steps 1–3 (system info, uv, Python 3.11 venv) ran in its test environment; step 4 (PyTorch download) could not be tested there because download.pytorch.org is blocked in its sandbox.
- By me: ran `setup_datalab.sh` and `check_env` on the Data Lab: 32 checks, 0 FAIL, 2 WARN (no Anthropic key, Ollama not installed); NVIDIA RTX A6000 active, torch 2.15.0+cu132 (2026-12-13).

**What was corrected**
- *[TO FILL IN]*

---

## P1a: Candidate discovery (2026-12-13)

**What I asked**
- A script that measures, for several candidate evidence spaces, which trials have registry results, an open-access publication and an FDA review, so I can choose the trials from data.

**What the AI generated**
- `src/utils/http.py` (rate-limited, retrying, caching HTTP client), `configs/evidence_spaces.yaml` (3 candidate spaces + filters), `scripts/discover_candidates.py`.

**How it was verified**
- By the AI: an offline test with simulated API responses (filtering by phase/size/results, closed vs open-licensed article, FDA review before/after trial completion) produced the expected table. Real API behaviour is verified by running it on the Data Lab.
- By me: *[TO FILL IN: summary.md counts per space]*

**What was corrected**
- Licence display changed to show the licence URL instead of only its type.
