"""P0 environment check. Run from the repo root (venv activated):

    python -m scripts.check_env                 # all checks, no paid API call
    python -m scripts.check_env --ping-claude   # also makes ONE tiny Claude API call (costs a fraction of a cent)

Checks, in order:
  1. Python version (project is pinned for 3.11)
  2. Config loads (prints its hash)
  3. Every library imports; torch actually computes; which GPU is active (NVIDIA CUDA, Apple MPS, or none)
  4. faiss has both index types needed for 4G (IndexFlatIP exact, IndexHNSWFlat approximate)
  5. spaCy English model loads
  6. .env: NCBI_EMAIL (needed from P1 on); ANTHROPIC_API_KEY (optional: zero-key mode must work without it)
  7. Ollama reachable + which models are pulled (warning only)
  8. Hardware specs saved to results/hardware.json (4G needs results tied to known hardware)

Exit code 0 = no FAIL, 1 = at least one FAIL. WARN never fails the run.
"""
from __future__ import annotations

import argparse
import importlib
import json
import platform
import shutil
import subprocess
import sys
from datetime import datetime

import requests

from src.utils.config import REPO_ROOT, config_hash, get_env, load_config, resolve_path
from src.utils.logging_setup import get_logger, setup_logging

logger = get_logger("check_env")

# (import name, name shown in the report)
LIBRARIES = [
    ("yaml", "PyYAML"), ("dotenv", "python-dotenv"), ("psutil", "psutil"), ("requests", "requests"),
    ("lxml", "lxml"), ("bs4", "beautifulsoup4"), ("pypdf", "pypdf"), ("dateutil", "python-dateutil"),
    ("numpy", "numpy"), ("pandas", "pandas"), ("sklearn", "scikit-learn"), ("datasketch", "datasketch"),
    ("spacy", "spacy"), ("faiss", "faiss-cpu"), ("torch", "torch"), ("transformers", "transformers"),
    ("sentence_transformers", "sentence-transformers"), ("accelerate", "accelerate"),
    ("anthropic", "anthropic"), ("rapidfuzz", "rapidfuzz"), ("streamlit", "streamlit"),
    ("matplotlib", "matplotlib"),
]

results: list[tuple[str, str, str]] = []  # (status, check, detail)


def record(status: str, check: str, detail: str = "") -> None:
    """Store one check result and log it at a matching level."""
    results.append((status, check, detail))
    log = {"PASS": logger.info, "WARN": logger.warning, "FAIL": logger.error}[status]
    log("%-4s %s%s", status, check, f" - {detail}" if detail else "")


def check_python() -> None:
    v = sys.version_info
    text = f"{v.major}.{v.minor}.{v.micro}"
    record("PASS" if (v.major, v.minor) == (3, 11) else "WARN", "Python version",
           text if (v.major, v.minor) == (3, 11) else f"{text} (the lock file is built for 3.11)")


def check_libraries() -> None:
    for module_name, display_name in LIBRARIES:
        try:
            module = importlib.import_module(module_name)
            record("PASS", f"import {display_name}", str(getattr(module, "__version__", "")))
        except Exception as exc:
            record("FAIL", f"import {display_name}", repr(exc))

    try:
        import torch

        x = torch.ones(2, 2) @ torch.ones(2, 2)  # a tiny matrix multiply proves torch really runs
        record("PASS", "torch computes on CPU", f"torch {torch.__version__}, sum={x.sum().item()}")
        if torch.cuda.is_available():
            # NVIDIA GPU (Data Lab GPU image)
            y = (torch.ones(2, 2, device="cuda") * 2).sum().item()
            free_b, total_b = torch.cuda.mem_get_info()
            record("PASS", "NVIDIA GPU (CUDA) active",
                   f"{torch.cuda.get_device_name(0)}, VRAM {free_b / 1024**3:.1f} GB free of "
                   f"{total_b / 1024**3:.1f} GB, test sum={y}")
        elif getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            # Apple GPU (MacBook)
            y = (torch.ones(2, 2, device="mps") * 2).sum().item()
            record("PASS", "Apple GPU (MPS) active", f"test sum={y}")
        else:
            record("WARN", "GPU active", "no GPU: running on CPU (expected on the 'Data Analysis (No GPU)' image)")
    except Exception as exc:
        record("FAIL", "torch computes", repr(exc))

    try:
        import faiss

        ok = hasattr(faiss, "IndexFlatIP") and hasattr(faiss, "IndexHNSWFlat")
        record("PASS" if ok else "FAIL", "faiss IndexFlatIP + IndexHNSWFlat available")
    except Exception as exc:
        record("FAIL", "faiss index types", repr(exc))


def check_spacy_model() -> None:
    try:
        import spacy

        nlp = spacy.load("en_core_web_sm")
        doc = nlp("The trial enrolled 4744 patients in 2017 and reported a hazard ratio of 0.74.")
        record("PASS", "spaCy en_core_web_sm loads", f"entities: {[(e.text, e.label_) for e in doc.ents]}")
    except Exception as exc:
        record("FAIL", "spaCy en_core_web_sm loads", repr(exc))


def check_env_file(config: dict, ping_claude: bool) -> None:
    if not (REPO_ROOT / ".env").exists():
        record("FAIL", ".env exists", "run: cp .env.example .env   then fill it in")
        return
    record("PASS", ".env exists")

    email = get_env(config["sources"]["publications"]["email_env"])
    if email and "@" in email and "example.com" not in email:
        record("PASS", "NCBI_EMAIL set", "value not printed")
    else:
        record("FAIL", "NCBI_EMAIL set", "NCBI E-utilities needs a real contact email (required from P1 on)")

    if "claude" not in config.get("llm", {}):
        record("PASS", "LLM API key not needed", "no Claude section in config; generator is local Qwen2.5")
        return
    key = get_env(config["llm"]["claude"]["api_key_env"])
    if not key:
        record("WARN", "ANTHROPIC_API_KEY set", "not set: the system will fall back to Ollama / extractive mode")
        return
    record("PASS", "ANTHROPIC_API_KEY set", "value not printed")
    if ping_claude:
        model = config["llm"]["claude"]["model"]
        try:
            import anthropic

            client = anthropic.Anthropic(api_key=key)
            reply = client.messages.create(model=model, max_tokens=5,
                                           messages=[{"role": "user", "content": "Reply with: ok"}])
            text = "".join(block.text for block in reply.content if getattr(block, "type", "") == "text")
            record("PASS", "Claude API call works", f"model {model} replied {text!r}")
        except Exception as exc:
            record("FAIL", "Claude API call works", f"model {model}: {exc.__class__.__name__}: {exc}")


def check_ollama(config: dict) -> None:
    if "ollama" not in config.get("llm", {}):
        record("PASS", "Ollama check skipped", "no Ollama section in config; LLM runs locally via transformers")
        return
    host = get_env(config["llm"]["ollama"]["host_env"], "http://localhost:11434")
    try:
        response = requests.get(f"{host}/api/tags", timeout=5)
        response.raise_for_status()
        models = sorted(m["name"] for m in response.json().get("models", []))
        record("PASS", "Ollama reachable", f"models pulled: {models or 'none'}")
        wanted = config["llm"]["ollama"]["model"]
        if wanted not in models:
            record("WARN", "configured Ollama model pulled", f"run: ollama pull {wanted}")
        else:
            record("PASS", "configured Ollama model pulled", wanted)
    except Exception as exc:
        record("WARN", "Ollama reachable", f"{host} not reachable ({exc.__class__.__name__}); "
               "install Ollama for the local-LLM mode and the 4G model-size experiment")


def _chip_name() -> str:
    """CPU name: 'Apple M2' on macOS, the lscpu model name on Linux."""
    commands = [["sysctl", "-n", "machdep.cpu.brand_string"], ["lscpu"]]
    for cmd in commands:
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            if out.returncode != 0 or not out.stdout.strip():
                continue
            if cmd[0] == "lscpu":
                for line in out.stdout.splitlines():
                    if line.startswith("Model name:"):
                        return line.split(":", 1)[1].strip()
                continue
            return out.stdout.strip()
        except Exception:
            continue
    return platform.processor() or platform.machine()


def _gpu_info() -> dict | None:
    """GPU name and VRAM if an NVIDIA GPU is visible to torch, else None."""
    try:
        import torch

        if torch.cuda.is_available():
            props = torch.cuda.get_device_properties(0)
            return {"name": props.name, "vram_total_gb": round(props.total_memory / 1024**3, 1),
                    "count": torch.cuda.device_count()}
    except Exception:
        pass
    return None


def save_hardware_specs(config: dict) -> None:
    import psutil

    specs = {
        "recorded_at": datetime.now().isoformat(timespec="seconds"),
        "os": platform.platform(),
        "macos_version": platform.mac_ver()[0] or None,
        "chip": _chip_name(),
        "gpu": _gpu_info(),
        "physical_cores": psutil.cpu_count(logical=False),
        "logical_cores": psutil.cpu_count(logical=True),
        "ram_total_gb": round(psutil.virtual_memory().total / 1024**3, 1),
        "disk_free_gb": round(shutil.disk_usage(REPO_ROOT).free / 1024**3, 1),
        "python": platform.python_version(),
    }
    out_dir = resolve_path(config, "results_dir")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "hardware.json").write_text(json.dumps(specs, indent=2), encoding="utf-8")
    gpu = specs["gpu"]["name"] if specs["gpu"] else "no GPU"
    record("PASS", "hardware specs saved", f"results/hardware.json: {specs['chip']}, {gpu}, "
           f"{specs['ram_total_gb']} GB RAM, {specs['disk_free_gb']} GB free disk")


def main() -> int:
    parser = argparse.ArgumentParser(description="Check the TrialTriangulator environment.")
    parser.add_argument("--ping-claude", action="store_true", help="make one tiny Claude API call")
    args = parser.parse_args()

    config = load_config()
    setup_logging(config)
    logger.info("Config loaded (hash %s)", config_hash(config))

    check_python()
    check_libraries()
    check_spacy_model()
    check_env_file(config, args.ping_claude)
    check_ollama(config)
    save_hardware_specs(config)

    n_fail = sum(1 for s, _, _ in results if s == "FAIL")
    n_warn = sum(1 for s, _, _ in results if s == "WARN")
    logger.info("SUMMARY: %d checks | %d FAIL | %d WARN", len(results), n_fail, n_warn)
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
