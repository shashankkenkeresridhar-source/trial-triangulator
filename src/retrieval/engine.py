"""Retrieval engine: one place that runs every strategy on the same query (brief 4B + UI "compare strategies").

Strategies
  bm25            lexical, query words only
  bm25_expanded   lexical + synonym expansion from configs/domain_terms.yaml
                  ("HFpEF" also searches "preserved ejection fraction"; expansion terms get weight 0.5)
  dense           semantic (embeddings + FAISS)
  graph           entity/relation retrieval
  hybrid          RRF of bm25_expanded + dense + graph with FIXED default weights   (baseline for the router ablation)
  router          RRF with weights chosen per query by the router, plus temporal filter/boost

Only chunks that are not duplicates are searchable ("index once"). Every result has an `explain` dict that
the UI shows: the BM25 term contributions, the graph path, the router decision.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path

from src.ingest.entities import DictionaryTagger, load_terms
from src.retrieval.bm25 import BM25
from src.retrieval.dense import DenseIndex, Encoder, model_slug
from src.retrieval.graph import GraphRetriever
from src.retrieval.router import route, rrf
from src.retrieval.temporal import date_ok, timepoint_pattern
from src.retrieval.text import tokenize
from src.storage.db import connect
from src.utils.config import resolve_path

STRATEGIES = ["bm25", "bm25_expanded", "dense", "graph", "hybrid", "router"]
EXPANSION_WEIGHT = 0.5
TIMEPOINT_BOOST = 0.5          # +50 % fused score for chunks that mention the asked timepoint
CANDIDATES = 50                # each retriever contributes its top-50 to the fusion


@dataclass
class Result:
    chunk_id: int
    score: float
    rank: int
    doc_id: str
    source_type: str
    heading: str
    text: str
    explain: dict = field(default_factory=dict)


class RetrievalEngine:
    def __init__(self, config: dict, encoder=None, load_dense: bool = True):
        self.config = config
        self.rcfg = config["retrieval"]
        self.conn = connect(resolve_path(config, "sqlite_db"))
        self.index_dir = resolve_path(config, "index_dir")
        self.tagger = DictionaryTagger(self._sponsor_ids())
        self.graph = GraphRetriever(self.conn, self.tagger)
        bm25_path = self.index_dir / "bm25.pkl"
        self.bm25 = BM25.load(bm25_path) if bm25_path.exists() else BM25(self.rcfg["bm25"]["k1"], self.rcfg["bm25"]["b"])
        self.dense = None
        if load_dense:
            d = self.rcfg["dense"]
            enc = encoder or Encoder(d["embedding_model"], d["batch_size"])
            self.dense = DenseIndex(self.index_dir / model_slug(enc.name), enc, d["index_type"], d["hnsw_m"], d["hnsw_ef_search"])
        self._synonyms = self._build_synonyms()
        self._meta_cache: dict[int, dict] = {}

    # ------------------------------------------------------------------ setup helpers
    def _sponsor_ids(self) -> dict[str, list[str]]:
        import json

        out: dict[str, list[str]] = {}
        for (meta,) in self.conn.execute("SELECT meta_json FROM documents WHERE source_type='registry'"):
            m = json.loads(meta or "{}")
            if m.get("nct_id") and len(m.get("org_study_id", "")) >= 6:
                out.setdefault(m["nct_id"], []).append(m["org_study_id"])
        return out

    def _build_synonyms(self) -> dict[str, list[str]]:
        terms = load_terms()
        out = {}
        for group in ("trials", "drugs", "outcomes", "populations", "analysis_sets"):
            for canonical, syns in (terms.get(group) or {}).items():
                out[canonical] = list(syns)
        return out

    def searchable_chunks(self) -> list[tuple[int, str]]:
        """(chunk_id, text to index) for all non-duplicate chunks: '<doc title> | <heading>\\n<text>'."""
        rows = self.conn.execute(
            "SELECT c.chunk_id, d.title, c.heading, c.text FROM chunks c JOIN documents d ON d.doc_id=c.doc_id "
            "WHERE c.duplicate_of IS NULL ORDER BY c.chunk_id")
        return [(r[0], f"{(r[1] or '')[:150]} | {r[2]}\n{r[3]}") for r in rows]

    # ------------------------------------------------------------------ query helpers
    def query_terms(self, query: str, expand: bool) -> tuple[list[tuple[str, float]], list[str]]:
        base = tokenize(query)
        weighted = {t: 1.0 for t in base}
        added: list[str] = []
        if expand:
            for e in self.tagger.tag(query):
                for syn in self._synonyms.get(e.canonical, []):
                    for t in tokenize(syn):
                        if t not in weighted:
                            weighted[t] = EXPANSION_WEIGHT
                            added.append(t)
        return list(weighted.items()), added

    def _meta(self, ids: list[int]) -> dict[int, dict]:
        missing = [i for i in ids if i not in self._meta_cache]
        for start in range(0, len(missing), 500):
            part = missing[start:start + 500]
            q = (f"SELECT c.chunk_id, c.doc_id, d.source_type, c.heading, c.text, d.doc_date FROM chunks c "
                 f"JOIN documents d ON d.doc_id=c.doc_id WHERE c.chunk_id IN ({','.join('?' * len(part))})")
            for r in self.conn.execute(q, part):
                self._meta_cache[r[0]] = {"doc_id": r[1], "source_type": r[2], "heading": r[3], "text": r[4], "doc_date": r[5]}
        return {i: self._meta_cache[i] for i in ids if i in self._meta_cache}

    def _results(self, ranked: list[tuple[int, float]], k: int, explain: dict | None = None,
                 per_chunk: dict[int, dict] | None = None) -> list[Result]:
        ranked = ranked[:k]
        meta = self._meta([c for c, _ in ranked])
        out = []
        for rank, (cid, score) in enumerate(ranked, start=1):
            m = meta.get(cid)
            if not m:
                continue
            ex = dict(explain or {})
            if per_chunk and cid in per_chunk:
                ex.update(per_chunk[cid])
            out.append(Result(cid, round(float(score), 5), rank, m["doc_id"], m["source_type"], m["heading"], m["text"], ex))
        return out

    # ------------------------------------------------------------------ strategies
    def search(self, query: str, strategy: str = "router", k: int | None = None) -> tuple[list[Result], dict]:
        k = k or self.rcfg["top_k"]
        t0 = time.perf_counter()
        info: dict = {"strategy": strategy}
        if strategy in ("bm25", "bm25_expanded"):
            terms, added = self.query_terms(query, expand=strategy == "bm25_expanded")
            ranked = self.bm25.search(terms, k)
            info.update({"query_terms": [t for t, w in terms if w == 1.0], "expansion_terms": added})
            per = {cid: {"bm25_terms": [r for r in self.bm25.explain(terms, cid) if r["tf"]]} for cid, _ in ranked}
            res = self._results(ranked, k, per_chunk=per)
        elif strategy == "dense":
            res = self._results(self.dense.search(query, k) if self.dense else [], k)
        elif strategy == "graph":
            ranked, ginfo = self.graph.search(query, k)
            info["graph"] = {kk: v for kk, v in ginfo.items() if kk != "targets"}
            res = self._results(ranked, k)
        elif strategy in ("hybrid", "router"):
            res, extra = self._fused(query, k, use_router=strategy == "router")
            info.update(extra)
        else:
            raise ValueError(f"unknown strategy {strategy}")
        info["seconds"] = round(time.perf_counter() - t0, 4)
        return res, info

    def _fused(self, query: str, k: int, use_router: bool) -> tuple[list[Result], dict]:
        terms, added = self.query_terms(query, expand=True)
        rankings = {"bm25": [c for c, _ in self.bm25.search(terms, CANDIDATES)]}
        if self.dense:
            rankings["dense"] = [c for c, _ in self.dense.search(query, CANDIDATES)]
        g_ranked, ginfo = self.graph.search(query, CANDIDATES)
        rankings["graph"] = [c for c, _ in g_ranked]
        info: dict = {"graph": {kk: v for kk, v in ginfo.items() if kk != "targets"}, "expansion_terms": added}
        if use_router:
            decision = route(query, ginfo, self.rcfg["router"]["weights"])
            weights, temporal = decision["weights"], decision["temporal"]
            info["router"] = {"intent": decision["intent"], "weights": weights, "features": decision["features"],
                              "temporal": {"date_from": temporal.date_from, "date_to": temporal.date_to,
                                           "timepoints": temporal.timepoints, "phases": temporal.phases}}
        else:
            weights, temporal = self.rcfg["router"]["weights"]["default"], None
        fused = rrf(rankings, weights, self.rcfg["rrf"]["k"])
        per: dict[int, dict] = {}
        if temporal is not None and temporal.is_temporal:
            meta = self._meta([c for c, _ in fused])
            patterns = [timepoint_pattern(v, u) for v, u in temporal.timepoints]
            adjusted = []
            for cid, score in fused:
                m = meta.get(cid)
                if not m or not date_ok(m["doc_date"], temporal):
                    continue                                   # outside the asked calendar window
                if patterns and any(p.search(m["text"]) for p in patterns):
                    score *= 1 + TIMEPOINT_BOOST
                    per[cid] = {"timepoint_match": True}
                adjusted.append((cid, score))
            fused = sorted(adjusted, key=lambda x: -x[1])
        for name, ids in rankings.items():
            for rank, cid in enumerate(ids, start=1):
                per.setdefault(cid, {}).setdefault("ranks", {})[name] = rank
        return self._results(fused, k, per_chunk=per), info
