"""Load the project configuration (configs/default.yaml) and environment variables (.env).

Why a YAML config?
    The exam asks us to justify a final configuration from measured results (requirement G).
    If every tunable value lives in one file, an experiment is just "copy the config, change one
    value, rerun", and every result can be traced back to the exact settings that produced it.

Why a config hash?
    Each results file stores a short hash of the config it was produced with. That makes it
    possible to prove which settings produced which numbers in the report.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

# Repository root = two folders above this file (src/utils/config.py -> repo root).
REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = REPO_ROOT / "configs" / "default.yaml"


def load_config(path: str | Path | None = None, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    """Read the YAML config and return it as a nested dictionary.

    Args:
        path: config file to read. Defaults to configs/default.yaml.
        overrides: optional nested dict whose values replace config values.
            Experiments use this, e.g. {"retrieval": {"top_k": 5}}.
    """
    # Load secrets and machine-specific settings (ANTHROPIC_API_KEY, NCBI_EMAIL, OLLAMA_HOST, ...) from .env.
    load_dotenv(REPO_ROOT / ".env")

    config_path = Path(path) if path else DEFAULT_CONFIG_PATH
    with config_path.open("r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    if overrides:
        config = _deep_merge(config, overrides)
    return config


def _deep_merge(base: dict[str, Any], updates: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of `base` where values from `updates` replace matching keys, at any depth."""
    merged = copy.deepcopy(base)
    for key, value in updates.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def config_hash(config: dict[str, Any]) -> str:
    """Short, stable fingerprint of a config (same settings -> same hash)."""
    canonical = json.dumps(config, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:10]


def resolve_path(config: dict[str, Any], key: str) -> Path:
    """Turn a relative path from config['paths'] into an absolute path inside the repo."""
    return REPO_ROOT / config["paths"][key]


def get_env(name: str, default: str | None = None, required: bool = False) -> str | None:
    """Read an environment variable (after .env is loaded). Raise a clear error if a required one is missing."""
    value = os.getenv(name, default)
    if required and not value:
        raise RuntimeError(
            f"Environment variable {name} is not set. Copy .env.example to .env and fill it in."
        )
    return value
