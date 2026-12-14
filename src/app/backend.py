"""Back end of the Streamlit app (P4): everything the UI shows, as plain functions that can be tested without a browser.

Brief, section 6: the examiner must be able to upload new documents, submit unseen queries, inspect evidence and
compare retrieval strategies. Mapping:
  upload            ingest_upload()   -> the P2 pipeline (classification, dedup, entities, frames) + incremental index
  unseen queries    investigate()     -> router retrieval + Evidence Frames of the retrieved chunks (extractive mode)
  inspect evidence  evidence()        -> chunk text in its document context, entities, frames, relations, metadata
  compare           compare()         -> all six strategies on the same query, latency, overlap of their top-k
Extractive mode = no LLM: the answer is the extracted evidence itself. Conflict classification (4E) comes in P7,
generated + verified answers (4F) in P8; the UI says so instead of pretending.
"""
from __future__ import annotations

import json
import re
import threading
import time
from collections import defaultdict
from pathlib import Path

from src.ingest.entities import load_terms
from src.retrieval.engine import STRATEGIES, RetrievalEngine, asks_for_result
from src.retrieval.text import tokenize
from src.utils.config import REPO_ROOT, resolve_path

LOCK = threading.Lock()             # one writer/reader at a time: SQLite connection shared by Streamlit threads
UPLOAD_TYPES = ["pdf", "xml", "nxml", "json", "html", "htm", "txt", "md"]


def trial_names() -> dict[str, str]:
    return {nct: (syns[0] if syns else nct) for nct, syns in (load_terms().get("trials") or {}).items()}


def label_trial(nct: str | None) -> str:
    if not nct:
        return "?"
    name = trial_names().get(nct)
    return f"{name} ({nct})" if name and name != nct else nct


# ---------------------------------------------------------------------------------------------- upload
def index_new_chunks(engine: RetrievalEngine) -> dict:
    """Incremental indexing (brief 4A): only chunks that are not yet in BM25 / the dense index are added."""
    engine._searchable, engine._trial_chunks, engine._meta_cache = None, {}, {}
    chunks = engine.searchable_chunks()
    new = [(c, t) for c, t in chunks if c not in engine.bm25.doc_len]
    t0 = time.perf_counter()
    engine.bm25.add_many(new)
    engine.bm25.save(engine.index_dir / "bm25.pkl")
    out = {"new_chunks": len(new), "bm25_seconds": round(time.perf_counter() - t0, 3), "bm25_N": engine.bm25.N}
    if engine.dense is not None and new:
        res = engine.dense.add([c for c, _ in new], [t for _, t in new])
        out["dense"] = {"model": engine.dense.encoder.name, **res}
    engine.conn.executemany("UPDATE chunks SET indexed=1 WHERE chunk_id=?", [(c,) for c, _ in new])
    engine.conn.commit()
    return out


def ingest_upload(ingestor, engine: RetrievalEngine, filename: str, data: bytes) -> dict:
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(filename).name)
    folder = resolve_path(engine.config, "raw_data") / "uploads"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / safe
    path.write_bytes(data)
    with LOCK:
        t0 = time.perf_counter()
        report = ingestor.ingest_document(path)
        if report.get("status") == "ok":
            report["indexing"] = index_new_chunks(engine)
            row = engine.conn.execute("SELECT doc_type_pred, doc_type_conf FROM documents WHERE doc_id=?",
                                      (report["doc_id"],)).fetchone()
            if row:
                report["doc_type_pred"], report["doc_type_conf"] = row[0], round(row[1] or 0, 3)
        report["total_seconds"] = round(time.perf_counter() - t0, 2)
    report.pop("meta", None)
    return report


# ---------------------------------------------------------------------------------------------- investigate
def frames_for_chunks(engine: RetrievalEngine, chunk_ids: list[int]) -> list[dict]:
    if not chunk_ids:
        return []
    q = (f"SELECT f.*, c.heading FROM frames f JOIN chunks c ON c.chunk_id=f.chunk_id "
         f"WHERE f.chunk_id IN ({','.join('?' * len(chunk_ids))})")
    return [dict(r) for r in engine.conn.execute(q, chunk_ids)]


def fmt_frame(f: dict) -> str:
    stat = (f.get("statistic_type") or "estimate").replace("_", " ")
    val = "" if f.get("value") is None else f"{f['value']:g}"
    ci = f" ({f['ci_low']:g} to {f['ci_high']:g})" if f.get("ci_low") is not None and f.get("ci_high") is not None else ""
    pv = str(f.get("p_value") or "").replace("=", "").strip()
    p = f", p {pv}" if pv else ""
    return f"{stat} {val}{ci}{p}".strip()


def highlight(text: str, query: str, width: int = 420) -> str:
    """The passage around the densest match of query words, with those words in bold (markdown)."""
    terms = {t for t in tokenize(query) if len(t) > 2}
    flat = " ".join(text.split())
    if not terms:
        return flat[:width]
    hits = [m.start() for m in re.finditer(r"[A-Za-z0-9.\-]+", flat) if m.group(0).lower() in terms]
    start = max(0, (hits[0] if hits else 0) - width // 4)
    piece = flat[start:start + width]
    for t in sorted(terms, key=len, reverse=True):
        piece = re.sub(rf"(?i)(?<![\w*])({re.escape(t)})(?![\w*])", r"**\1**", piece)
    return ("…" if start else "") + piece + ("…" if start + width < len(flat) else "")


def investigate(engine: RetrievalEngine, query: str, k: int = 5) -> dict:
    with LOCK:
        results, info = engine.search(query, "router", k)
        frames = frames_for_chunks(engine, [r.chunk_id for r in results])
    r = info.get("router", {})
    focus = r.get("focus_trials", [])
    outcomes = set(info.get("graph", {}).get("entities", {}).get("OUTCOME", []))
    order = {"registry": 0, "publication": 1, "regulatory_review": 2, "fda": 2}

    def key(f):
        return (0 if f.get("outcome_canonical") in outcomes else 1, 0 if f.get("trial_id") in focus else 1,
                order.get(f.get("source_type"), 3))
    def row(f):
        return {"trial": label_trial(f.get("trial_id")), "outcome (as written)": f.get("outcome") or "?",
                "outcome id": f.get("outcome_canonical") or "", "type": f.get("outcome_type") or "",
                "estimate": fmt_frame(f), "analysis set": (f.get("analysis_set") or "")[:40],
                "timepoint": (f.get("timepoint") or "")[:50], "source": f"{f['doc_id']} · {(f.get('heading') or '')[:50]}",
                "chunk_id": f["chunk_id"]}
    # P4b: only registry frames count as "supported facts". Text-extracted frames (regex over publication/FDA
    # sentences) were found to mislabel subgroup results as the primary outcome, mix statistics, and miss the
    # trial: they are shown separately as candidates, with their sentence, until P7 fixes the extraction.
    reg = sorted([f for f in frames if f.get("method") == "registry_structured"], key=key)
    txt = sorted([f for f in frames if f.get("method") != "registry_structured" and f.get("trial_id")], key=key)
    # Sibling analyses: the same trial + outcome + primary/secondary can have several registry analyses (DELIVER:
    # full analysis set 0.82 and LVEF <60% subpopulation 0.83). If only one was retrieved, the table would show it
    # alone as "the" result, so the other analyses are added from the database and marked.
    seen = {f["frame_id"] for f in reg}
    extra = []
    with LOCK:
        for t, oc, ot in {(f.get("trial_id"), f.get("outcome_canonical"), f.get("outcome_type")) for f in reg if f.get("outcome_canonical")}:
            for f in engine.conn.execute(
                    "SELECT f.*, c.heading FROM frames f JOIN chunks c ON c.chunk_id=f.chunk_id WHERE f.method='registry_structured' "
                    "AND f.trial_id=? AND f.outcome_canonical=? AND f.outcome_type=?", (t, oc, ot)):
                f = dict(f)
                if f["frame_id"] not in seen:
                    seen.add(f["frame_id"])
                    extra.append(f)
    reg_all = reg + extra
    facts = [row(f) | {"retrieved": "yes"} for f in reg] + [row(f) | {"retrieved": "no: other analysis of the same outcome"} for f in extra]
    candidates = [{**row(f), "sentence": " ".join((f.get("evidence") or "").split())[:220]} for f in txt]
    missing = []
    groups = defaultdict(list)
    for f in reg_all:
        groups[(f.get("trial_id"), f.get("outcome_canonical"), f.get("outcome_type"))].append(f)
    for (t, oc, ot), fs in groups.items():
        vals = sorted({fmt_frame(f) for f in fs})
        if len(vals) > 1:
            missing.append(f"{label_trial(t)} has {len(vals)} different {ot or ''} estimates for `{oc}`: {'; '.join(vals)}. "
                           "Compare the outcome titles: they can differ in population, analysis or statistic "
                           "(e.g. a subpopulation). Not yet classified (contradiction engine, P7).")
    if candidates:
        missing.append(f"{len(candidates)} estimate(s) were extracted from publication/FDA text. Their outcome and "
                       "population labels are not reliable yet (subgroup results can appear as the main result): "
                       "read the sentence before using them.")
    ev_trials = list(dict.fromkeys(list(focus) + [f.get("trial_id") for f in reg_all if f.get("trial_id")] + [
        t for x in results for t in (engine.conn.execute("SELECT trial_ids FROM documents WHERE doc_id=?", (x.doc_id,)).fetchone()[0] or "").split(";")
        if t and len((engine.conn.execute("SELECT trial_ids FROM documents WHERE doc_id=?", (x.doc_id,)).fetchone()[0] or "").split(";")) <= 2]))
    coverage, known = source_coverage(engine, ev_trials[:8])
    missing += [f"Known corpus gap: {g}" for g in known]
    passages = [{"rank": x.rank, "chunk_id": x.chunk_id, "doc_id": x.doc_id, "source_type": x.source_type,
                 "heading": x.heading, "score": x.score, "snippet": highlight(x.text, query),
                 "ranks": x.explain.get("ranks", {}), "coverage_for": x.explain.get("coverage_for"),
                 "timepoint_match": x.explain.get("timepoint_match", False)} for x in results]
    return {"query": query, "router": r, "graph": info.get("graph", {}), "seconds": info.get("seconds"),
            "facts": facts, "candidates": candidates, "passages": passages, "missing": missing, "coverage": coverage}


def source_coverage(engine: RetrievalEngine, trials: list[str]) -> tuple[list[dict], list[str]]:
    """Which source types the corpus has for each trial, plus the curated known gaps (configs/corpus.yaml).
    P4c: the earlier check only fired for numeric questions about a named trial, so e.g. DAPA-MI's missing
    publication was never mentioned. Coverage is shown for every trial in the evidence."""
    import yaml
    gaps_cfg = yaml.safe_load((REPO_ROOT / "configs" / "corpus.yaml").read_text(encoding="utf-8")).get("known_gaps", [])
    rows, gaps = [], []
    with LOCK:
        for t in trials:
            n = {st: 0 for st in ("registry", "publication", "regulatory_review")}
            for (st,) in engine.conn.execute("SELECT source_type FROM documents WHERE ';' || trial_ids || ';' LIKE ?", (f"%;{t};%",)):
                n[st] = n.get(st, 0) + 1
            rows.append({"trial": label_trial(t), "registry": n["registry"], "publications": n["publication"],
                         "FDA reviews": n["regulatory_review"]})
            name = trial_names().get(t, t)
            gaps += [g for g in gaps_cfg if g.split(":")[0].strip().lower() == name.lower()]
    return rows, gaps


# ---------------------------------------------------------------------------------------------- compare
def compare(engine: RetrievalEngine, query: str, k: int = 5, strategies: list[str] | None = None) -> dict:
    out, ids = {}, {}
    with LOCK:
        for s in strategies or STRATEGIES:
            if s == "dense" and engine.dense is None:
                continue
            res, info = engine.search(query, s, k)
            out[s] = {"seconds": info["seconds"], "results": [
                {"rank": x.rank, "chunk_id": x.chunk_id, "doc_id": x.doc_id, "heading": x.heading[:70],
                 "snippet": " ".join(x.text.split()[:24]) + "…"} for x in res],
                "extra": {kk: info[kk] for kk in ("expansion_terms", "router", "graph") if kk in info}}
            ids[s] = {x.chunk_id for x in res}
    names = list(ids)
    overlap = {a: {b: round(len(ids[a] & ids[b]) / len(ids[a] | ids[b]), 2) if ids[a] | ids[b] else 0.0 for b in names}
               for a in names}
    return {"strategies": out, "overlap": overlap}


# ---------------------------------------------------------------------------------------------- evidence
def evidence(engine: RetrievalEngine, chunk_id: int, context_chars: int = 700) -> dict | None:
    with LOCK:
        row = engine.conn.execute(
            "SELECT c.*, d.title, d.source_type, d.file_format, d.url, d.licence, d.doc_date, d.trial_ids, d.text_path, "
            "d.doc_type_pred, d.doc_type_conf, d.meta_json FROM chunks c JOIN documents d ON d.doc_id=c.doc_id "
            "WHERE c.chunk_id=?", (chunk_id,)).fetchone()
        if not row:
            return None
        row = dict(row)
        ents = [dict(r) for r in engine.conn.execute(
            "SELECT label, text, canonical, method FROM entities WHERE chunk_id=? ORDER BY start", (chunk_id,))]
        frames = frames_for_chunks(engine, [chunk_id])
        rels = [dict(r) for r in engine.conn.execute(
            "SELECT subj, pred, obj, method FROM relations WHERE chunk_id=?", (chunk_id,))]
        dup = None
        if row.get("duplicate_of"):
            dup = engine.conn.execute("SELECT doc_id FROM chunks WHERE chunk_id=?", (row["duplicate_of"],)).fetchone()
    before = after = ""
    tp = REPO_ROOT / row["text_path"] if row.get("text_path") else None
    if tp and tp.exists() and row.get("char_start") is not None:
        full = tp.read_text(encoding="utf-8")
        before = full[max(0, row["char_start"] - context_chars):row["char_start"]]
        after = full[row["char_end"]:row["char_end"] + context_chars]
    meta = json.loads(row.pop("meta_json") or "{}")
    for k in ("minhash",):
        row.pop(k, None)
    return {"chunk": row, "before": before, "after": after, "entities": ents, "frames": frames, "relations": rels,
            "trials": [label_trial(t) for t in (row.get("trial_ids") or "").split(";") if t],
            "duplicate_of_doc": dup[0] if dup else None, "meta": {k: v for k, v in meta.items() if not isinstance(v, (dict, list))}}


# ---------------------------------------------------------------------------------------------- triangulation preview
def outcome_options(engine: RetrievalEngine) -> list[str]:
    with LOCK:
        return [r[0] for r in engine.conn.execute(
            "SELECT outcome_canonical, COUNT(*) n FROM frames WHERE outcome_canonical != '' "
            "GROUP BY outcome_canonical ORDER BY n DESC")]


def triangulation_rows(engine: RetrievalEngine, outcome: str, trial: str | None = None,
                       include_text: bool = False) -> list[dict]:
    """Registry frames (structured, reliable) by default; text-extracted frames (regex over sentences/tables, lower
    precision: outcome and trial can be wrong) only on request, and never those without a trial."""
    q = ("SELECT f.*, c.heading FROM frames f LEFT JOIN chunks c ON c.chunk_id=f.chunk_id WHERE f.outcome_canonical=? "
         "AND f.trial_id != ''" + ("" if include_text else " AND f.method='registry_structured'")
         + (" AND f.trial_id=?" if trial else "") + " ORDER BY f.trial_id, f.source_type, f.value")
    with LOCK:
        rows = [dict(r) for r in engine.conn.execute(q, (outcome, trial) if trial else (outcome,))]
    return [{"trial": label_trial(r["trial_id"]), "source": r["source_type"], "estimate": fmt_frame(r),
             "outcome (as written)": (r.get("outcome") or "")[:90], "type": r.get("outcome_type") or "",
             "analysis set": (r.get("analysis_set") or "")[:50], "timepoint": (r.get("timepoint") or "")[:40],
             "method": r.get("method"), "document": r["doc_id"], "chunk_id": r["chunk_id"]} for r in rows]


# ---------------------------------------------------------------------------------------------- corpus
def corpus_overview(engine: RetrievalEngine) -> dict:
    with LOCK:
        docs = [dict(r) for r in engine.conn.execute(
            "SELECT d.doc_id, d.source_type, d.file_format, substr(d.title,1,80) title, d.trial_ids, d.doc_date, "
            "d.doc_type_pred, round(d.doc_type_conf,2) conf, d.n_chunks, d.licence FROM documents d ORDER BY d.source_type, d.doc_id")]
        counts = {t: engine.conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                  for t in ("documents", "chunks", "entities", "relations", "frames")}
        counts["searchable chunks"] = len(engine.searchable_ids())
    reports = sorted(str(p.relative_to(REPO_ROOT)) for p in (REPO_ROOT / "results").rglob("*.md")) if (REPO_ROOT / "results").exists() else []
    ev = {}
    for name in ("queries.jsonl", "dev_queries.jsonl"):
        p = REPO_ROOT / "eval" / name
        if p.exists():
            rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
            ev[name] = {"items": len(rows), "verified": sum(bool(r.get("verified")) for r in rows),
                        "by_type": dict(sorted(defaultdict(int, {}).items()))}
            by = defaultdict(int)
            for r in rows:
                by[r["type"]] += 1
            ev[name]["by_type"] = dict(by)
    for d in docs:
        d["trials"] = ", ".join(trial_names().get(t, t) for t in (d.pop("trial_ids") or "").split(";") if t)
    return {"documents": docs, "counts": counts, "reports": reports, "eval": ev}
