"""PDF text extraction with a quality check and a fallback extractor.

Problem: some PDFs (e.g. the FDA review for EMPEROR-Preserved) contain fonts whose characters are not
mapped to Unicode. The extractor then returns text of normal length that is gibberish, so every
keyword search silently fails.

Solution:
  1. Extract with pypdf (fast).
  2. Measure quality: the share of tokens that look like real words. Readable English is ~0.5-0.8;
     gibberish is far below.
  3. If quality is low, extract again with pdfminer.six (a different decoder) and keep the better one.
  4. If both are poor, mark the PDF as needing OCR. It is then excluded and reported, never silently indexed.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from io import BytesIO

from pypdf import PdfReader

from src.utils.logging_setup import get_logger

logger = get_logger(__name__)

WORDLIKE = re.compile(r"^[A-Za-z][a-z]{1,20}[.,;:)]?$|^[A-Z]{2,10}[.,;:)]?$|^\(?\d+([.,]\d+)?%?[.,;:)]?$")


@dataclass
class PdfExtraction:
    pages: list[str]
    method: str          # "pypdf" | "pdfminer"
    quality: float       # share of word-like tokens, 0..1
    readable: bool


def text_quality(text: str) -> float:
    tokens = text.split()
    if len(tokens) < 50:
        return 0.0
    sample = tokens[:: max(1, len(tokens) // 20000)]      # cap work on huge documents
    return sum(bool(WORDLIKE.match(t)) for t in sample) / len(sample)


def _pypdf_pages(data: bytes) -> list[str]:
    return [(p.extract_text() or "") for p in PdfReader(BytesIO(data)).pages]


def _pdfminer_pages(data: bytes) -> list[str]:
    from pdfminer.high_level import extract_pages
    from pdfminer.layout import LTTextContainer

    pages = []
    for layout in extract_pages(BytesIO(data)):
        pages.append("".join(el.get_text() for el in layout if isinstance(el, LTTextContainer)))
    return pages


def extract_pdf(data: bytes, min_quality: float = 0.35) -> PdfExtraction:
    pages = _pypdf_pages(data)
    quality = text_quality(" ".join(pages))
    best = PdfExtraction(pages, "pypdf", quality, quality >= min_quality)
    if best.readable:
        return best
    logger.info("pypdf text quality %.2f < %.2f, trying pdfminer.six", quality, min_quality)
    try:
        pages2 = _pdfminer_pages(data)
        quality2 = text_quality(" ".join(pages2))
        if quality2 > quality:
            best = PdfExtraction(pages2, "pdfminer", quality2, quality2 >= min_quality)
    except Exception as exc:  # pdfminer can fail on unusual PDFs; keep the pypdf result
        logger.warning("pdfminer.six failed: %s", exc)
    if not best.readable:
        logger.warning("PDF text not machine-readable (quality %.2f): needs OCR, excluded", best.quality)
    return best
