"""Dense (semantic) retrieval: sentence embeddings + FAISS.

How it works
  - An encoder (sentence-transformers) maps a text to a vector (384 dims for MiniLM / bge-small,
    768 for PubMedBERT) so that texts with similar MEANING get similar vectors, even with no shared
    words: "does the drug help when the heart still pumps normally" ~ "HFpEF ... preserved ejection fraction".
  - Vectors are L2-normalised, so the inner product equals the cosine similarity.
  - FAISS stores the vectors and finds the nearest ones to the query vector:
      IndexFlatIP    exact: compares the query with EVERY vector (brute force). Always correct; time grows
                     linearly with the number of chunks.
      IndexHNSWFlat  approximate: a Hierarchical Navigable Small World graph. Each vector is linked to ~M
                     neighbours on several layers; a search greedily walks the graph from coarse to fine
                     layers and visits only a fraction of the vectors. Much faster on large collections, but
                     can miss a true neighbour (recall < 1). efSearch trades speed for recall.
    Both are wrapped in IndexIDMap2, so FAISS returns OUR chunk ids and new chunks can be added with
    add_with_ids (incremental, no rebuild).
  - The embeddings are also saved to disk (embeddings.npy + ids.npy), so the exact-vs-approximate
    experiment (4G) can rebuild either index type without re-encoding.

What is embedded: "<document title> | <section heading>\\n<chunk text>". The header gives the chunk its
context: a chunk that only says "HR 0.79 (0.69-0.90)" becomes findable as part of "EMPEROR-Preserved > Results".
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import faiss
import numpy as np

from src.utils.logging_setup import get_logger

logger = get_logger(__name__)

# Instruction prefixes recommended by the model authors for SHORT queries (passages get none).
QUERY_PREFIX = {"BAAI/bge-small-en-v1.5": "Represent this sentence for searching relevant passages: "}


def model_slug(name: str) -> str:
    return name.replace("/", "__")


def pick_device() -> str:
    import torch

    if torch.cuda.is_available():
        return "cuda"
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


class Encoder:
    """Thin wrapper so tests can swap in a fake encoder without loading torch."""

    def __init__(self, model_name: str, batch_size: int = 32, device: str | None = None):
        from sentence_transformers import SentenceTransformer

        self.name = model_name
        self.device = device or pick_device()
        self.model = SentenceTransformer(model_name, device=self.device)
        self.batch_size = batch_size
        get_dim = getattr(self.model, "get_embedding_dimension", None) or self.model.get_sentence_embedding_dimension
        self.dim = get_dim()

    def encode(self, texts: list[str], is_query: bool = False) -> np.ndarray:
        if is_query and self.name in QUERY_PREFIX:
            texts = [QUERY_PREFIX[self.name] + t for t in texts]
        vecs = self.model.encode(texts, batch_size=self.batch_size, normalize_embeddings=True,
                                 convert_to_numpy=True, show_progress_bar=False)
        return vecs.astype("float32")


def make_index(dim: int, kind: str, hnsw_m: int = 32, ef_search: int = 64, ef_construction: int = 200):
    if kind == "flat":
        base = faiss.IndexFlatIP(dim)
    elif kind == "hnsw":
        base = faiss.IndexHNSWFlat(dim, hnsw_m, faiss.METRIC_INNER_PRODUCT)
        base.hnsw.efConstruction = ef_construction
        base.hnsw.efSearch = ef_search
    else:
        raise ValueError(f"unknown index type {kind}")
    return faiss.IndexIDMap2(base)


class DenseIndex:
    """Embeddings + FAISS index for ONE encoder model, stored in <index_dir>/<model_slug>/."""

    def __init__(self, directory: Path, encoder, index_kind: str = "flat", hnsw_m: int = 32, ef_search: int = 64):
        self.dir = directory
        self.encoder = encoder
        self.kind, self.hnsw_m, self.ef_search = index_kind, hnsw_m, ef_search
        self.dir.mkdir(parents=True, exist_ok=True)
        emb_path, ids_path = self.dir / "embeddings.npy", self.dir / "ids.npy"
        if emb_path.exists():
            self.emb = np.load(emb_path)
            self.ids = np.load(ids_path)
        else:
            self.emb = np.zeros((0, encoder.dim), dtype="float32")
            self.ids = np.zeros((0,), dtype="int64")
        self.index = make_index(encoder.dim, index_kind, hnsw_m, ef_search)
        if len(self.ids):
            self.index.add_with_ids(self.emb, self.ids)

    def add(self, chunk_ids: list[int], texts: list[str]) -> dict:
        """Encode and add only chunks that are not in the index yet. Returns timing info."""
        known = set(self.ids.tolist())
        todo = [(c, t) for c, t in zip(chunk_ids, texts) if c not in known]
        if not todo:
            return {"added": 0, "encode_seconds": 0.0}
        t0 = time.perf_counter()
        vecs = self.encoder.encode([t for _, t in todo])
        enc_s = time.perf_counter() - t0
        new_ids = np.array([c for c, _ in todo], dtype="int64")
        self.index.add_with_ids(vecs, new_ids)
        self.emb = np.vstack([self.emb, vecs])
        self.ids = np.concatenate([self.ids, new_ids])
        np.save(self.dir / "embeddings.npy", self.emb)
        np.save(self.dir / "ids.npy", self.ids)
        (self.dir / "info.json").write_text(json.dumps({"model": self.encoder.name, "dim": self.encoder.dim,
                                                        "n": int(len(self.ids))}, indent=2))
        return {"added": len(todo), "encode_seconds": round(enc_s, 3)}

    def search(self, query: str, k: int = 10) -> list[tuple[int, float]]:
        if not len(self.ids):
            return []
        q = self.encoder.encode([query], is_query=True)
        scores, ids = self.index.search(q, min(k, len(self.ids)))
        return [(int(i), float(s)) for i, s in zip(ids[0], scores[0]) if i != -1]
