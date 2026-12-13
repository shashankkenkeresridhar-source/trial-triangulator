"""BM25, implemented from scratch (brief 4B: "at least one retrieval algorithm from scratch").

THE FORMULA
For a query Q = (q1, ..., qn) and a chunk D:

    score(D, Q) = Σ_i  w_i · IDF(q_i) · tf(q_i, D) · (k1 + 1)
                                       ------------------------------------------------
                                       tf(q_i, D) + k1 · (1 - b + b · |D| / avgdl)

    IDF(q) = ln( 1 + (N - df(q) + 0.5) / (df(q) + 0.5) )

  N          number of chunks in the index
  df(q)      number of chunks that contain term q (document frequency)
  tf(q, D)   how often q occurs in D (term frequency)
  |D|        length of D in tokens; avgdl = average chunk length
  k1 = 1.5   term-frequency saturation; b = 0.75 length normalisation (configs/default.yaml)
  w_i        query-term weight: 1.0 for words typed by the user, < 1 for synonym-expansion terms

WHY EACH PART EXISTS
  IDF      Rare terms carry more information than common ones: "EMPULSE" (in few chunks) should count far
           more than "heart" (in almost all). The "1 +" inside the log keeps IDF positive even for a term
           in more than half the chunks (the original Robertson-Sparck Jones form can go negative); the
           +0.5 terms smooth zero counts.
  tf part  More occurrences mean more relevant, but with diminishing returns: as tf grows the fraction
           approaches (k1 + 1), so the 10th mention adds much less than the 2nd. k1 sets how fast it saturates;
           k1 = 0 ignores tf completely.
  |D|/avgdl  A long chunk contains more words by chance, so its tf is discounted (b = 1: full
           normalisation, b = 0: none). Our chunks are similar in length (section-aware windows), but registry
           row-text and FDA prose still differ.

INCREMENTAL UPDATE (brief 4A: add documents without rebuilding)
Everything BM25 needs is a set of counts: N, df per term, the postings (term -> {chunk: tf}), the length
of each chunk and the total length. Adding a chunk only increments these counts, and avgdl = total / N is
recomputed. IDF is computed at query time from the current df, so no rebuild is ever needed: adding
documents simply makes all IDFs reflect the larger collection.
"""
from __future__ import annotations

import math
import pickle
from collections import Counter, defaultdict
from pathlib import Path

from src.retrieval.text import tokenize


class BM25:
    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.postings: dict[str, dict[int, int]] = defaultdict(dict)   # term -> {chunk_id: tf}
        self.doc_len: dict[int, int] = {}                               # chunk_id -> |D|
        self.total_len = 0

    # ---------------------------------------------------------------- statistics
    @property
    def N(self) -> int:
        return len(self.doc_len)

    @property
    def avgdl(self) -> float:
        return self.total_len / self.N if self.N else 0.0

    def df(self, term: str) -> int:
        return len(self.postings.get(term, {}))

    def idf(self, term: str) -> float:
        n = self.df(term)
        return math.log(1 + (self.N - n + 0.5) / (n + 0.5))

    # ---------------------------------------------------------------- incremental indexing
    def add(self, chunk_id: int, text: str) -> None:
        """Add one chunk: update postings, lengths and N. Nothing else has to be recomputed."""
        if chunk_id in self.doc_len:
            return
        tokens = tokenize(text)
        for term, tf in Counter(tokens).items():
            self.postings[term][chunk_id] = tf
        self.doc_len[chunk_id] = len(tokens)
        self.total_len += len(tokens)

    def add_many(self, items: list[tuple[int, str]]) -> None:
        for cid, text in items:
            self.add(cid, text)

    # ---------------------------------------------------------------- scoring
    def term_score(self, term: str, chunk_id: int) -> float:
        tf = self.postings.get(term, {}).get(chunk_id, 0)
        if tf == 0:
            return 0.0
        norm = 1 - self.b + self.b * self.doc_len[chunk_id] / self.avgdl
        return self.idf(term) * tf * (self.k1 + 1) / (tf + self.k1 * norm)

    def search(self, weighted_terms: list[tuple[str, float]], k: int = 10,
               allowed: set[int] | None = None) -> list[tuple[int, float]]:
        """Score only the chunks that contain at least one query term (via the postings), return the top k."""
        scores: dict[int, float] = defaultdict(float)
        for term, weight in weighted_terms:
            for cid in self.postings.get(term, {}):
                if allowed is None or cid in allowed:
                    scores[cid] += weight * self.term_score(term, cid)
        return sorted(scores.items(), key=lambda x: -x[1])[:k]

    def explain(self, weighted_terms: list[tuple[str, float]], chunk_id: int) -> list[dict]:
        """Per-term breakdown of one chunk's score (shown in the UI; useful for the viva)."""
        rows = []
        for term, weight in weighted_terms:
            tf = self.postings.get(term, {}).get(chunk_id, 0)
            rows.append({"term": term, "weight": weight, "tf": tf, "df": self.df(term),
                         "idf": round(self.idf(term), 3), "contribution": round(weight * self.term_score(term, chunk_id), 3)})
        return rows

    # ---------------------------------------------------------------- persistence
    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as f:
            pickle.dump({"k1": self.k1, "b": self.b, "postings": dict(self.postings), "doc_len": self.doc_len,
                         "total_len": self.total_len}, f)

    @classmethod
    def load(cls, path: Path) -> "BM25":
        with path.open("rb") as f:
            d = pickle.load(f)
        bm = cls(d["k1"], d["b"])
        bm.postings = defaultdict(dict, d["postings"])
        bm.doc_len, bm.total_len = d["doc_len"], d["total_len"]
        return bm
