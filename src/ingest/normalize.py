"""Text normalisation shared by all loaders.

Why normalise at all? The same fact must look the same in every source, otherwise BM25 and the
regular expressions in frames.py miss it:
  - Unicode: PDFs and XML use many dash characters (en dash, minus sign, non-breaking hyphen).
    "0.65–0.86" and "0.65-0.86" must be one pattern, so all dashes become "-".
  - Invisible characters: soft hyphens and non-breaking spaces are removed / turned into spaces.
  - PDF line breaks: "hospi-\\ntalization" is one word split by the layout; "EMPEROR-\\nPreserved"
    is a real hyphen. Rule: drop the hyphen if the next letter is lowercase, keep it otherwise.
  - PDF page furniture: running headers/footers (e.g. "Reference ID: 4954389") repeat on most pages
    and would pollute every chunk, so lines that repeat on at least half of the pages are removed.
We do NOT lowercase, stem or remove stop words here: the original text is what the evidence
inspector shows and what citations point into. Those steps happen inside the retrievers.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter

DASHES = dict.fromkeys(map(ord, "‐‑‒–—―−﹘﹣－"), "-")
SPACES = dict.fromkeys(map(ord, "       "), " ")


def normalize_text(text: str) -> str:
    """Unicode NFKC, unified dashes/spaces, no soft hyphens, tidy whitespace (newlines kept)."""
    text = unicodedata.normalize("NFKC", text)
    text = text.translate(DASHES).translate(SPACES)
    text = text.replace("­", "").replace("​", "").replace("﻿", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def dehyphenate(text: str) -> str:
    """Repair words split across PDF lines."""
    text = re.sub(r"([a-z])-\n([a-z])", r"\1\2", text)      # hospi-\ntalization -> hospitalization
    text = re.sub(r"(\w)-\n(\w)", r"\1-\2", text)           # EMPEROR-\nPreserved -> EMPEROR-Preserved
    return text


def remove_repeated_lines(pages: list[str], min_share: float = 0.5, max_len: int = 120, min_pages: int = 8) -> list[str]:
    """Drop short lines that appear on at least `min_share` of the pages (headers/footers).
    Digits are masked when counting, so 'Page 3 of 162' and 'Page 4 of 162' count as the same line.
    Only for documents with >= `min_pages` pages: in a short document a real sentence can repeat on half the pages."""
    if len(pages) < min_pages:
        return pages

    def key(line: str) -> str:
        return re.sub(r"\d+", "#", line.strip())

    counts = Counter()
    for page in pages:
        counts.update({key(l) for l in page.splitlines() if 0 < len(l.strip()) <= max_len})
    repeated = {k for k, c in counts.items() if c >= min_share * len(pages)}
    return ["\n".join(l for l in page.splitlines() if key(l) not in repeated) for page in pages]
