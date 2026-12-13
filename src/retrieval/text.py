"""Tokenisation for lexical retrieval (BM25).

Lower-case, keep numbers and hyphenated terms, drop a small list of English stop words.
Hyphenated terms are indexed BOTH whole and split: "emperor-preserved" also yields "emperor" and
"preserved", so "EMPEROR-Preserved" and "EMPEROR Preserved" match each other, and "nt-probnp" also
matches "NT proBNP". Decimal numbers stay whole ("0.79"), because exact numbers are typical
exact-terminology queries ("hazard ratio 0.79").
No stemming: clinical terms are precise ("hospitalization" vs "hospitalizations" is the only common
inflection, and BM25 expansion via the synonym map covers it better than a stemmer that would also
merge unrelated words).
"""
from __future__ import annotations

import re

STOP = set("""a an and are as at be been being but by can could did do does for from had has have how if in into is it its
may might more most no not of on or our over such than that the their them then there these they this those through to
under up was we were what when where which while who whom why will with within would you your also after before both
each other only same so very study trial patients patient""".split())
TOKEN = re.compile(r"[a-z0-9]+(?:[.\-][a-z0-9]+)*")


def tokenize(text: str) -> list[str]:
    out = []
    for tok in TOKEN.findall(text.lower()):
        if tok in STOP:
            continue
        out.append(tok)
        if "-" in tok:
            out.extend(p for p in tok.split("-") if p and p not in STOP)
    return out
