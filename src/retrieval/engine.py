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

P3c (fixes found by reviewing the real P3 output on the 5 development queries):
  * Back-matter is not searchable: disclosures, funding, acknowledgements, author contributions, article
    information, FDA "approach to the review" (reviewer roster), tables of contents. These chunks ranked #1
    for two queries, and disclosures contain author names, which the project promises not to index.
  * Trial context header: every registry chunk (and every chunk of a publication about <= 2 trials) is
    indexed as "[EMPEROR-Preserved NCT03057951] <title> | <heading> <text>". Before, the registry results
    chunk that holds the HR never contained the trial's name (the long official title was cut at 150
    characters before the acronym), so "EMPEROR-Preserved ... hazard ratio" could not find it.
    The header is only in the indexed text; the stored and displayed chunk text is unchanged.
  * Trial focus (router only): for every trial named in the query (or found by graph expansion for a
    relational query), one extra BM25 ranking restricted to that trial's chunks is fused with RRF.
  * Coverage guarantee (router, relational / multi_hop with >= 2 focus trials): the top-k first takes the
    best fused chunk of EACH focus trial, then fills up by score. "Compare DAPA-HF and DELIVER" then always
    shows evidence from both trials.
  `hybrid` keeps none of the router-only parts, so router vs hybrid remains a clean ablation.

P3d (second real run): the P3c header did NOT bring the EMPEROR-Preserved registry HR chunk into the top 5, and
the DAPA-HF vs DELIVER comparison was "covered" by FDA chunks that mention both trials. Fixes:
  * Evidence Frame ranking (router only): when focus trials are known and the query asks for a result
    (a statistic word such as "hazard ratio", or a named outcome), the chunks that carry an Evidence Frame
    of those trials form one more RRF list: matching outcome first, then primary/secondary as asked, then
    registry > publication > FDA review. This uses the structured extraction from P2 instead of word overlap.
  * Trial-specific lists: with 2+ focus trials, a chunk that belongs to several focus trials is left out of
    the per-trial lists and the coverage step, so "evidence for DAPA-HF" must be about DAPA-HF alone.
  * Graph: a chunk also counts as "about trial X" when its DOCUMENT is X's registry record (or a publication
    about X), not only when its text names X. Registry results chunks never repeat the trial name.
"""
from __future__ import annotations

import re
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
STAT_RE = re.compile(r"hazard ratio|odds ratio|risk ratio|relative risk|rate ratio|win ratio|mean difference|"
                     r"difference|effect|p[- ]value|confidence interval|\bresults?\b|\breduc|how (much|many)|number of",
                     re.I)
STAT_ABBR_RE = re.compile(r"\b(HR|OR|RR|CI)\b")   # case-sensitive: "or" in a sentence is not an odds ratio


def asks_for_result(query: str) -> bool:
    return bool(STAT_RE.search(query) or STAT_ABBR_RE.search(query))


SOURCE_ORDER = {"registry": 0, "publication": 1, "fda": 2}
TIMEPOINT_BOOST = 0.5          # +50 % fused score for chunks that mention the asked timepoint
CANDIDATES = 50                # each retriever contributes its top-50 to the fusion

# Back-matter headings that never answer an evidence question (matched against the full heading path).
BACKMATTER_RE = re.compile(
    r"disclosure|conflicts? of interest|competing interests?|sources? of funding|(^|>\s*)funding\s*$|acknowledg|"
    r"author contributions?|\bcontributors\b|article information|data (sharing|availability)|"
    r"approach to the review|review team|signatures?\b|table of contents|list of (figures|tables)|"
    r"corresponding author|affiliations", re.I)
TOC_LEADER_RE = re.compile(r"\.{5,}\s*\d{1,3}\b")      # "Figure 4 Subgroup Analysis ........ 37"


def is_backmatter(heading: str, text: str) -> bool:
    return bool(BACKMATTER_RE.search(heading or "")) or len(TOC_LEADER_RE.findall(text or "")) >= 3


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
        self._trial_names = {nct: (syns[0] if syns else nct) for nct, syns in (load_terms().get("trials") or {}).items()}
        self._searchable: set[int] | None = None
        self._trial_chunks: dict[str, set[int]] = {}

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

    def _doc_trial_header(self, source_type: str, trial_ids: str | None) -> str:
        """'[EMPEROR-Preserved NCT03057951] ' for registry docs and publications about <= 2 trials.
        FDA reviews cover several trials and many non-trial topics, so they get no header."""
        trials = [t for t in (trial_ids or "").split(";") if t]
        if not trials or source_type == "fda" or len(trials) > 2:
            return ""
        return "[" + "; ".join(f"{self._trial_names.get(t, t)} {t}" for t in trials) + "] "

    def searchable_chunks(self) -> list[tuple[int, str]]:
        """(chunk_id, text to index) for all non-duplicate, non-back-matter chunks:
        '[<trial name> <NCT>] <doc title> | <heading>\\n<text>'."""
        rows = self.conn.execute(
            "SELECT c.chunk_id, d.title, c.heading, c.text, d.source_type, d.trial_ids FROM chunks c "
            "JOIN documents d ON d.doc_id=c.doc_id WHERE c.duplicate_of IS NULL ORDER BY c.chunk_id")
        out = []
        for cid, title, heading, text, stype, trials in rows:
            if is_backmatter(heading, text):
                continue
            out.append((cid, f"{self._doc_trial_header(stype, trials)}{(title or '')[:150]} | {heading}\n{text}"))
        return out

    def searchable_ids(self) -> set[int]:
        if self._searchable is None:
            self._searchable = {c for c, _ in self.searchable_chunks()}
        return self._searchable

    def trial_doc_chunk_ids(self, nct: str) -> set[int]:
        """Searchable chunks of documents about this trial: its registry record, publications about it (and at
        most one other trial). FDA reviews are excluded (they cover several trials and other topics)."""
        key = "doc:" + nct
        if key not in self._trial_chunks:
            ids: set[int] = set()
            for cid, trials, stype in self.conn.execute(
                    "SELECT c.chunk_id, d.trial_ids, d.source_type FROM chunks c JOIN documents d ON d.doc_id=c.doc_id"):
                tl = [t for t in (trials or "").split(";") if t]
                if nct in tl and len(tl) <= 2 and stype != "fda":
                    ids.add(cid)
            self._trial_chunks[key] = ids & self.searchable_ids()
        return self._trial_chunks[key]

    def trial_chunk_ids(self, nct: str) -> set[int]:
        """trial_doc_chunk_ids + every chunk whose text names the trial (entities table, e.g. FDA reviews)."""
        if nct not in self._trial_chunks:
            ids = {r[0] for r in self.conn.execute(
                "SELECT DISTINCT chunk_id FROM entities WHERE label='TRIAL' AND canonical=?", (nct,))}
            self._trial_chunks[nct] = (ids & self.searchable_ids()) | self.trial_doc_chunk_ids(nct)
        return self._trial_chunks[nct]

    def specific_chunk_ids(self, nct: str, focus: list[str]) -> set[int]:
        """Chunks of `nct` that do NOT also belong to another focus trial (falls back to all of them if none)."""
        ids = self.trial_chunk_ids(nct)
        others = set().union(*(self.trial_chunk_ids(t) for t in focus if t != nct)) if len(focus) > 1 else set()
        return (ids - others) or ids

    def frame_ranking(self, query: str, focus: list[str], outcomes: list[str]) -> list[int]:
        """Chunks carrying an Evidence Frame of the focus trials, best match first (see module docstring).
        All chunks of the same registry outcome section are included (a long outcome is split into chunks,
        and the statistical analysis line is in the last one)."""
        q = query.lower()
        want_type = "primary" if "primary" in q else ("secondary" if "secondary" in q else None)
        rows = self.conn.execute(
            f"SELECT f.chunk_id, f.outcome_canonical, f.outcome_type, f.source_type, c.doc_id, c.heading FROM frames f "
            f"JOIN chunks c ON c.chunk_id=f.chunk_id WHERE f.trial_id IN ({','.join('?' * len(focus))})", focus).fetchall()
        scored = {}
        for cid, oc, otype, stype, doc_id, heading in rows:
            key = (0 if (outcomes and oc in outcomes) else 1,
                   0 if (want_type and otype == want_type) else 1,
                   SOURCE_ORDER.get(stype, 3))
            siblings = [cid]
            if stype == "registry":
                siblings = [r[0] for r in self.conn.execute(
                    "SELECT chunk_id FROM chunks WHERE doc_id=? AND heading=? ORDER BY ord", (doc_id, heading))][::-1]
            for i, sc in enumerate(siblings):
                k = key + (i, sc)
                if sc not in scored or k < scored[sc]:
                    scored[sc] = k
        ok = self.searchable_ids()
        return [c for c, _ in sorted(scored.items(), key=lambda x: x[1]) if c in ok]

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
            ranked, ginfo = self.graph.search(query, k, allowed=self.searchable_ids(), members=self.trial_doc_chunk_ids)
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
        g_ranked, ginfo = self.graph.search(query, CANDIDATES, allowed=self.searchable_ids(), members=self.trial_doc_chunk_ids)
        rankings["graph"] = [c for c, _ in g_ranked]
        info: dict = {"graph": {kk: v for kk, v in ginfo.items() if kk != "targets"}, "expansion_terms": added}
        if use_router:
            decision = route(query, ginfo, self.rcfg["router"]["weights"])
            weights, temporal = decision["weights"], decision["temporal"]
            info["router"] = {"intent": decision["intent"], "weights": weights, "features": decision["features"],
                              "temporal": {"date_from": temporal.date_from, "date_to": temporal.date_to,
                                           "timepoints": temporal.timepoints, "phases": temporal.phases}}
            focus = self._focus_trials(decision["intent"], ginfo)
            if focus:
                weights = dict(weights)
                tw = self.rcfg["router"].get("trial_filter_weight", 0.5)
                for t in focus:
                    rankings[f"trial:{t}"] = [c for c, _ in self.bm25.search(terms, CANDIDATES, allowed=self.specific_chunk_ids(t, focus))]
                    weights[f"trial:{t}"] = tw
                info["router"]["focus_trials"] = focus
                outcomes = ginfo.get("entities", {}).get("OUTCOME", [])
                if asks_for_result(query) or outcomes:
                    rankings["frames"] = self.frame_ranking(query, focus, outcomes)[:CANDIDATES]
                    weights["frames"] = self.rcfg["router"].get("frame_weight", 0.5)
                    info["router"]["frame_list"] = len(rankings["frames"])
        else:
            weights, temporal, focus = self.rcfg["router"]["weights"]["default"], None, []
        fused = rrf(rankings, weights, self.rcfg["rrf"]["k"])
        self.last_rankings, self.last_weights = rankings, weights      # for scripts/explain_rank.py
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
        if use_router and len(focus) >= 2 and info["router"]["intent"] in ("relational", "multi_hop"):
            fused, covered = self._cover_trials(fused, focus, k)
            info["router"]["coverage"] = covered
            for cid, t in covered.items():
                per.setdefault(cid, {})["coverage_for"] = t
        self.last_fused = fused
        for name, ids in rankings.items():
            for rank, cid in enumerate(ids, start=1):
                per.setdefault(cid, {}).setdefault("ranks", {})[name] = rank
        return self._results(fused, k, per_chunk=per), info

    def _focus_trials(self, intent: str, ginfo: dict) -> list[str]:
        """Trials named in the query; for relational queries also the trials found by graph expansion
        ("which trials tested dapagliflozin" -> the 5 dapagliflozin trials). Too many = no focus."""
        named = list(ginfo.get("entities", {}).get("TRIAL", []))
        focus = named if named else (list(ginfo.get("target_trials", [])) if intent == "relational" else [])
        return focus if len(focus) <= self.rcfg["router"].get("max_focus_trials", 6) else []

    def _cover_trials(self, fused: list[tuple[int, float]], focus: list[str], k: int):
        """Put the best fused chunk of each focus trial first (in score order), then the rest by score."""
        first: dict[int, str] = {}
        for t in focus:
            ids = self.specific_chunk_ids(t, focus)
            for cid, _ in fused:
                if cid in ids and cid not in first:
                    first[cid] = t
                    break
        head = [(c, s) for c, s in fused if c in first][:k]
        rest = [(c, s) for c, s in fused if c not in first]
        return head + rest, {c: first[c] for c, _ in head}
