"""Section-aware chunking.

1. The document's full text is built as "heading\\ntext\\n\\n" per section. Character offsets of
   every section and chunk point into this string, which is saved to disk, so a citation can be
   highlighted exactly.
2. Chunks never cross a section boundary: a chunk is "Results > primary outcome" or "Adverse events",
   never half of each. Retrieval results and citations then stay interpretable.
3. Inside a section: windows of `size` tokens with `overlap` tokens. A window is cut at the last
   sentence end in its final 25%, so chunks rarely stop mid-sentence. The overlap keeps a fact
   that straddles a boundary retrievable from at least one chunk.

"Token" here = a whitespace-separated word (fast, model-independent). The embedding models count
WordPiece sub-tokens (~1.3 per word in this corpus), and all-MiniLM-L6-v2 truncates input at 256
sub-tokens. That is why chunk size is one of the 4G experiments.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from src.ingest.loaders import Document

SENTENCE_END = re.compile(r"[.;:?!]$|\|$")


@dataclass
class SectionSpan:
    ord: int
    heading: str
    kind_hint: str
    page_start: int | None
    page_end: int | None
    char_start: int
    char_end: int


@dataclass
class Chunk:
    section_ord: int
    ord: int
    heading: str
    char_start: int
    char_end: int
    text: str
    n_tokens: int
    page_start: int | None
    page_end: int | None


def build_full_text(doc: Document) -> tuple[str, list[SectionSpan]]:
    parts, spans, pos = [], [], 0
    for i, sec in enumerate(doc.sections):
        block = f"{sec.heading}\n{sec.text}\n\n"
        start = pos + len(sec.heading) + 1           # the section body starts after its heading line
        spans.append(SectionSpan(i, sec.heading, sec.kind_hint, sec.page_start, sec.page_end, start, start + len(sec.text)))
        parts.append(block)
        pos += len(block)
    return "".join(parts), spans


def chunk_document(full_text: str, spans: list[SectionSpan], size: int, overlap: int) -> list[Chunk]:
    if overlap >= size:
        raise ValueError("chunk overlap must be smaller than chunk size")
    chunks: list[Chunk] = []
    for span in spans:
        body = full_text[span.char_start:span.char_end]
        words = [(m.start(), m.end()) for m in re.finditer(r"\S+", body)]
        i, ord_in_sec = 0, 0
        while i < len(words):
            end = min(i + size, len(words))
            if end < len(words):                        # try to end on a sentence boundary
                for j in range(end - 1, i + int(size * 0.75) - 1, -1):
                    if SENTENCE_END.search(body[words[j][0]:words[j][1]]):
                        end = j + 1
                        break
            c_start = span.char_start + words[i][0]
            c_end = span.char_start + words[end - 1][1]
            chunks.append(Chunk(span.ord, ord_in_sec, span.heading, c_start, c_end, full_text[c_start:c_end],
                                end - i, span.page_start, span.page_end))
            ord_in_sec += 1
            if end >= len(words):
                break
            i = max(end - overlap, i + 1)
    return chunks
