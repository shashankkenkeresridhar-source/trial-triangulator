"""Duplicate and near-duplicate detection at chunk level.

Exact duplicates: hash of the chunk text after lower-casing and removing everything except letters and
digits, so whitespace/punctuation/case differences don't hide a copy.

Near duplicates: MinHash + LSH (Broder 1997; implementation: datasketch).
  - A chunk becomes a set of word 5-shingles ("the primary outcome occurred in", ...).
  - Jaccard similarity J(A,B) = |A ∩ B| / |A ∪ B| measures overlap of two such sets.
  - MinHash: apply k random hash functions to each set and keep the minimum value of each. For one hash
    function, P[min hash of A == min hash of B] = J(A,B), so the share of the k equal minima estimates J.
  - LSH splits the k values into bands; two chunks become candidates if one whole band is equal. This finds
    similar pairs without comparing every pair (n² comparisons).
Typical near duplicates here: the same trial description reused across registry records of sister
trials (EMPERIAL-Reduced/-Preserved), boilerplate eligibility text, results restated across papers.

Policy: the FIRST occurrence is indexed; later copies get duplicate_of = first chunk id and are not
indexed separately. The link is kept, so the evidence inspector can show "also appears in ...".
"""
from __future__ import annotations

import hashlib
import re

import numpy as np
from datasketch import MinHash, MinHashLSH


def exact_hash(text: str) -> str:
    return hashlib.sha256(re.sub(r"[^a-z0-9]", "", text.lower()).encode()).hexdigest()


def shingles(text: str, k: int) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {" ".join(words[i:i + k]) for i in range(max(1, len(words) - k + 1))}


SCHEME = "affine32"   # datasketch >= 2.0 needs the hashing scheme stated when MinHashes are re-loaded from storage


def make_minhash(text: str, k: int, num_perm: int, seed: int) -> MinHash:
    mh = MinHash(num_perm=num_perm, seed=seed, scheme=SCHEME)
    for sh in shingles(text, k):
        mh.update(sh.encode("utf-8"))
    return mh


class NearDupIndex:
    """Holds all MinHashes in memory; rebuilt from the database at start-up, so it works incrementally."""

    def __init__(self, threshold: float, num_perm: int, shingle_size: int, seed: int):
        self.threshold, self.num_perm, self.k, self.seed = threshold, num_perm, shingle_size, seed
        self.lsh = MinHashLSH(threshold=threshold, num_perm=num_perm)
        self.hashes: dict[int, MinHash] = {}

    def add_existing(self, chunk_id: int, blob: bytes) -> None:
        mh = MinHash(num_perm=self.num_perm, seed=self.seed, scheme=SCHEME,
                     hashvalues=np.frombuffer(blob, dtype=np.uint64).copy())
        self.lsh.insert(str(chunk_id), mh)
        self.hashes[chunk_id] = mh

    def check_and_add(self, chunk_id: int, text: str) -> tuple[int | None, float, bytes]:
        """Return (most similar earlier chunk id or None, estimated Jaccard, minhash bytes to store)."""
        mh = make_minhash(text, self.k, self.num_perm, self.seed)
        best, best_j = None, 0.0
        for cand in self.lsh.query(mh):
            j = mh.jaccard(self.hashes[int(cand)])
            if j >= self.threshold and (j > best_j or (j == best_j and int(cand) < (best or 1 << 62))):
                best, best_j = int(cand), j
        self.lsh.insert(str(chunk_id), mh)
        self.hashes[chunk_id] = mh
        return best, best_j, mh.hashvalues.astype(np.uint64).tobytes()
