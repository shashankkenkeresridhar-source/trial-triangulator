"""Back-matter detection, shared by ingestion (no entities/frames/relations from these chunks) and retrieval
(not searchable). Added in P3c (retrieval) and P3f (ingestion): a disclosure sentence such as "He is a member of the
committee of the EMPEROR-Reduced trial" produced a relation (DAPA-HF, mentions_drug, empagliflozin).
The chunks themselves stay in the database, so documents remain complete.
"""
from __future__ import annotations

import re

# Back-matter headings that never answer an evidence question (matched against the full heading path).
BACKMATTER_RE = re.compile(
    r"disclosure|conflicts? of interest|competing interests?|sources? of funding|(^|>\s*)funding\s*$|acknowledg|"
    r"author contributions?|\bcontributors\b|article information|data (sharing|availability)|"
    r"approach to the review|review team|signatures?\b|table of contents|list of (figures|tables)|"
    r"corresponding author|affiliations"
    # P7b: FDA label sections written for patients: instructions, no trial evidence
    r"|patient counsel+ing information|medication guide|instructions for use|patient information", re.I)
TOC_LEADER_RE = re.compile(r"\.{5,}\s*\d{1,3}\b")      # "Figure 4 Subgroup Analysis ........ 37"
def is_backmatter(heading: str, text: str) -> bool:
    return bool(BACKMATTER_RE.search(heading or "")) or len(TOC_LEADER_RE.findall(text or "")) >= 3
