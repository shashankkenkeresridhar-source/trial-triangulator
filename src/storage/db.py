"""SQLite storage: one file (data/processed/triangulator.sqlite) holds everything except vectors.

Why SQLite? Zero setup (part of Python), one file, real SQL for the graph/frame queries in P3/P7, and
it supports incremental inserts, so new documents are added without rebuilding anything.

Tables
  documents  one row per document (+ predicted type, PDF extraction quality, duplicate link)
  sections   heading, weak/predicted section type, page range, character span in the document text
  chunks     the retrieval units: text span + metadata; `indexed`=0 until P3 adds them to BM25/FAISS;
             `duplicate_of` links exact/near duplicates ("index once, link duplicates")
  entities   typed mentions (TRIAL, DRUG, OUTCOME, POPULATION, ANALYSIS_SET, STATISTIC, DATE, ...)
  relations  (subject, predicate, object) triples with the evidence chunk (graph retrieval in P3)
  frames     Evidence Frames: trial | population/analysis set | arm/comparator | outcome | timepoint |
             statistic | value | CI | p | source (the core structure for contradiction checks in P7)
  ingest_log per-document timings (incremental indexing evidence)
The full normalised text of every document is stored on disk (data/processed/text/), and chunk
character offsets point into it, so the evidence inspector can highlight the exact passage.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    doc_id TEXT PRIMARY KEY, source_type TEXT, file_format TEXT, title TEXT, trial_ids TEXT,
    local_path TEXT, text_path TEXT, sha256 TEXT UNIQUE, licence TEXT, url TEXT, meta_json TEXT,
    doc_type_pred TEXT, doc_type_conf REAL, n_chunks INTEGER, added_at TEXT, doc_date TEXT
);
CREATE TABLE IF NOT EXISTS sections (
    section_id INTEGER PRIMARY KEY AUTOINCREMENT, doc_id TEXT, ord INTEGER, heading TEXT,
    section_type_weak TEXT, section_type_pred TEXT, page_start INTEGER, page_end INTEGER,
    char_start INTEGER, char_end INTEGER
);
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id INTEGER PRIMARY KEY AUTOINCREMENT, doc_id TEXT, section_id INTEGER, ord INTEGER,
    text TEXT, heading TEXT, char_start INTEGER, char_end INTEGER, page_start INTEGER, page_end INTEGER,
    n_tokens INTEGER, chunk_hash TEXT, minhash BLOB, duplicate_of INTEGER, duplicate_kind TEXT,
    section_type_pred TEXT, indexed INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS entities (
    entity_id INTEGER PRIMARY KEY AUTOINCREMENT, chunk_id INTEGER, doc_id TEXT, label TEXT, text TEXT,
    canonical TEXT, start INTEGER, end INTEGER, method TEXT
);
CREATE TABLE IF NOT EXISTS relations (
    relation_id INTEGER PRIMARY KEY AUTOINCREMENT, subj TEXT, pred TEXT, obj TEXT,
    doc_id TEXT, chunk_id INTEGER, evidence TEXT, method TEXT
);
CREATE TABLE IF NOT EXISTS frames (
    frame_id INTEGER PRIMARY KEY AUTOINCREMENT, trial_id TEXT, source_type TEXT, doc_id TEXT, chunk_id INTEGER,
    population TEXT, analysis_set TEXT, intervention TEXT, comparator TEXT, outcome TEXT, outcome_canonical TEXT,
    outcome_type TEXT, timepoint TEXT, statistic_type TEXT, value REAL, ci_low REAL, ci_high REAL, p_value TEXT,
    unit TEXT, evidence TEXT, method TEXT, ci_level REAL, scope TEXT
);
CREATE TABLE IF NOT EXISTS ingest_log (
    doc_id TEXT, started_at TEXT, seconds_total REAL, timings_json TEXT, n_chunks INTEGER, status TEXT
);
CREATE INDEX IF NOT EXISTS idx_chunks_doc ON chunks(doc_id);
CREATE INDEX IF NOT EXISTS idx_chunks_hash ON chunks(chunk_hash);
CREATE INDEX IF NOT EXISTS idx_entities_chunk ON entities(chunk_id);
CREATE INDEX IF NOT EXISTS idx_entities_canon ON entities(canonical);
CREATE INDEX IF NOT EXISTS idx_relations_subj ON relations(subj);
CREATE INDEX IF NOT EXISTS idx_relations_obj ON relations(obj);
CREATE INDEX IF NOT EXISTS idx_frames_trial ON frames(trial_id, outcome_canonical);
"""


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    # check_same_thread=False: the Streamlit app (P4) shares one connection across its script threads;
    # the app serialises access with a lock, so this is safe.
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(SCHEMA)
    return conn


def doc_exists_by_hash(conn: sqlite3.Connection, sha256: str) -> str | None:
    row = conn.execute("SELECT doc_id FROM documents WHERE sha256 = ?", (sha256,)).fetchone()
    return row["doc_id"] if row else None


def delete_document(conn: sqlite3.Connection, doc_id: str) -> None:
    """Remove a document and everything derived from it (used when re-ingesting a changed file)."""
    chunk_ids = [r[0] for r in conn.execute("SELECT chunk_id FROM chunks WHERE doc_id = ?", (doc_id,))]
    for table in ("entities", "relations", "frames"):
        conn.execute(f"DELETE FROM {table} WHERE doc_id = ?", (doc_id,))
    conn.execute("UPDATE chunks SET duplicate_of = NULL, duplicate_kind = NULL WHERE duplicate_of IN (%s)"
                 % ",".join("?" * len(chunk_ids)), chunk_ids) if chunk_ids else None
    for table in ("chunks", "sections", "documents", "ingest_log"):
        conn.execute(f"DELETE FROM {table} WHERE doc_id = ?", (doc_id,))
    conn.commit()
