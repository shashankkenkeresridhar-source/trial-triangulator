"""One shared logging setup for the whole project.

Usage in any module:
    from src.utils.logging_setup import get_logger
    logger = get_logger(__name__)
    logger.info("Indexed %d chunks in %.2f s", n, seconds)

Scripts call `setup_logging(config)` once at startup. After that, every module's logger writes
to the console and (optionally) to logs/run_<timestamp>.log.

Why logging instead of print?
    Every line gets a timestamp, a level (INFO/WARNING/ERROR) and the module name. The log files
    are evidence for the runtime measurements in the report, and noise can be switched off
    without editing code (change logging.level in the config).
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from src.utils.config import resolve_path

LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_configured = False  # makes setup_logging safe to call more than once (e.g. on Streamlit reruns)


def setup_logging(config: dict[str, Any]) -> None:
    """Configure the root logger from config['logging']."""
    global _configured
    if _configured:
        return

    level = getattr(logging, config["logging"]["level"].upper(), logging.INFO)
    handlers: list[logging.Handler] = [logging.StreamHandler()]

    if config["logging"].get("to_file", False):
        logs_dir = resolve_path(config, "logs_dir")
        logs_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        handlers.append(logging.FileHandler(logs_dir / f"run_{timestamp}.log", encoding="utf-8"))

    logging.basicConfig(level=level, format=LOG_FORMAT, datefmt=DATE_FORMAT, handlers=handlers, force=True)

    # Third-party libraries are very chatty at INFO level; keep only their warnings.
    for noisy in ("urllib3", "httpx", "httpx2", "httpcore", "huggingface_hub", "sentence_transformers", "transformers",
                  "faiss", "filelock", "anthropic", "datasketch"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    _configured = True


def get_logger(name: str) -> logging.Logger:
    """Return a named logger. Pass __name__ so log lines show which module wrote them."""
    return logging.getLogger(name)
