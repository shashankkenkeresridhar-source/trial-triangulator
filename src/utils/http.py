"""Polite HTTP client shared by all data-acquisition scripts.

Three jobs:
  1. Rate limiting: never send more than N requests per second to a host (value from config).
     Public APIs (ClinicalTrials.gov, NCBI, openFDA) ask automated users to be polite.
  2. Retries with exponential backoff on temporary errors (HTTP 429 "too many requests", 5xx, timeouts).
  3. A raw-response cache on disk (data/raw/http_cache/, gitignored): re-running a script does not
     hit the APIs again, and the exact bytes we based decisions on are kept for traceability.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any

import requests

from src.utils.logging_setup import get_logger

logger = get_logger(__name__)

RETRY_STATUS = {429, 500, 502, 503, 504}


class PoliteClient:
    """requests wrapper with a per-client rate limit, retries and an optional disk cache."""

    def __init__(self, requests_per_second: float, timeout: int, retries: int,
                 cache_dir: Path | None = None, user_agent: str = "trial-triangulator (academic project)"):
        self.min_interval = 1.0 / requests_per_second
        self.timeout = timeout
        self.retries = retries
        self.cache_dir = cache_dir
        self._last_request = 0.0
        self.session = requests.Session()
        self.session.headers["User-Agent"] = user_agent
        if cache_dir:
            cache_dir.mkdir(parents=True, exist_ok=True)

    # ---- cache helpers -------------------------------------------------
    def _cache_path(self, url: str, params: dict[str, Any] | None) -> Path | None:
        if not self.cache_dir:
            return None
        key = url + "?" + json.dumps(params or {}, sort_keys=True)
        return self.cache_dir / (hashlib.sha256(key.encode("utf-8")).hexdigest()[:24] + ".bin")

    # ---- main method ---------------------------------------------------
    def get(self, url: str, params: dict[str, Any] | None = None, use_cache: bool = True) -> tuple[int, bytes]:
        """GET a URL. Returns (status_code, body bytes). Only successful (200) responses are cached."""
        cache_file = self._cache_path(url, params) if use_cache else None
        if cache_file and cache_file.exists():
            return 200, cache_file.read_bytes()

        for attempt in range(1, self.retries + 2):
            wait = self.min_interval - (time.monotonic() - self._last_request)
            if wait > 0:
                time.sleep(wait)
            self._last_request = time.monotonic()
            try:
                response = self.session.get(url, params=params, timeout=self.timeout)
            except requests.RequestException as exc:
                logger.warning("Request error (%s) on %s, attempt %d", exc.__class__.__name__, url, attempt)
                time.sleep(2 ** attempt)
                continue

            if response.status_code in RETRY_STATUS and attempt <= self.retries:
                logger.warning("HTTP %d on %s, retrying (attempt %d)", response.status_code, url, attempt)
                time.sleep(2 ** attempt)
                continue

            if response.status_code == 200 and cache_file:
                cache_file.write_bytes(response.content)
            return response.status_code, response.content

        return 0, b""  # all attempts failed with network errors

    def get_json(self, url: str, params: dict[str, Any] | None = None) -> tuple[int, Any]:
        """GET and decode JSON. Returns (status, parsed JSON or None)."""
        status, body = self.get(url, params)
        if status != 200:
            return status, None
        try:
            return status, json.loads(body)
        except json.JSONDecodeError:
            logger.warning("Response from %s was not valid JSON", url)
            return status, None
