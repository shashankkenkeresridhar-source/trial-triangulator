"""The incremental ingestion pipeline (brief 4A: "add documents without rebuilding the entire system").

    ingest_document(path) =
      1. hash check     SHA-256 of the file. Already in the database -> skip (exact duplicate document).
                        Same doc_id but different hash -> the old version and everything derived from it is
                        removed first (a changed file replaces its old version).
      2. parse          format-specific loader -> Document with Sections
      3. chunk          section-aware chunks; full text saved to data/processed/text/<doc>.txt
      4. dedup          exact chunk hash + MinHash/LSH near-duplicates against ALL earlier chunks
      5. classify       section type per chunk + document type (if trained models exist)
      6. entities       dictionary NER (+ sponsor study numbers) and spaCy NER
      7. relations      structured (registry), provenance (which trial a document belongs to), textual
      8. frames         Evidence Frames from registry results and from effect-estimate sentences
      9. store          one transaction; chunks are stored with indexed=0, so the retrieval index (P3)
                        embeds and adds ONLY these new chunks.
Every step is timed; timings go to the ingest_log table (shown in the UI, used in the report).
"""
from __future__ import annotations

import hashlib
import json
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np

from src.ingest.chunking import build_full_text, chunk_document
from src.ingest.classify import weak_section_label
from src.ingest.dedup import NearDupIndex, exact_hash
from src.ingest.entities import DictionaryTagger, SpacyTagger, canonical_outcome, sentences
from src.ingest.backmatter import is_backmatter
from src.ingest.frames import registry_frames, text_frames
from src.ingest.loaders import Document, _dig, load_any, load_jats, load_pdf, load_registry, registry_outcome_text
from src.storage.db import connect, delete_document, doc_exists_by_hash
from src.utils.config import REPO_ROOT, resolve_path
from src.utils.logging_setup import get_logger

logger = get_logger(__name__)
PROVENANCE_PRED = {"registry": "registered_as", "publication": "reported_in", "regulatory_review": "reviewed_in",
                   "upload": "mentioned_in"}


def _frame_chunk(cands: list[tuple[int, str]], value) -> int | None:
    """A long registry outcome is split over several chunks; link the frame to the chunk that holds its
    statistical-analysis line (P3d fix: it used to be the first chunk, so citations pointed at the wrong text)."""
    if not cands:
        return None
    stat = [(c, t) for c, t in cands if "Statistical analysis" in t]
    if value is not None:
        for c, t in stat:
            if f"{value:g}" in t:
                return c
    return (stat or cands)[-1 if stat else 0][0]


def safe_name(doc_id: str) -> str:
    return doc_id.replace(":", "__").replace("/", "_")


class Ingestor:
    def __init__(self, config: dict):
        self.config = config
        self.cfg = config["ingest"]
        self.conn = connect(resolve_path(config, "sqlite_db"))
        self.text_dir = resolve_path(config, "processed_data") / "text"
        self.text_dir.mkdir(parents=True, exist_ok=True)
        self.models_dir = resolve_path(config, "models_dir")
        self.tagger = DictionaryTagger(self._sponsor_ids())
        self._spacy: SpacyTagger | None = None
        d = self.cfg["dedup"]
        self.neardup = NearDupIndex(d["near_duplicate_jaccard"], d["minhash_num_perm"], d["shingle_size_words"],
                                    config["project"]["seed"])
        for row in self.conn.execute("SELECT chunk_id, minhash FROM chunks WHERE minhash IS NOT NULL"):
            self.neardup.add_existing(row["chunk_id"], row["minhash"])
        self.section_model = self._load_model("ingest_section_type.joblib")
        self.doctype_model = self._load_model("ingest_doc_type.joblib")

    # ---------------------------------------------------------------- helpers
    def _shares_trial(self, other_chunk_id: int, my_trials: list[str]) -> bool:
        """True if the other chunk's document is about at least one of the same trials (or either side has no trial
        link, e.g. an upload before trial detection). Only then is the other chunk a real duplicate."""
        row = self.conn.execute("SELECT d.trial_ids FROM chunks c JOIN documents d ON d.doc_id=c.doc_id WHERE c.chunk_id=?",
                                (other_chunk_id,)).fetchone()
        theirs = {t for t in ((row[0] if row else "") or "").split(";") if t}
        mine = set(my_trials or [])
        return not theirs or not mine or bool(theirs & mine)

    def _sponsor_ids(self) -> dict[str, list[str]]:
        """Sponsor study numbers from registry documents already in the database -> extra TRIAL synonyms."""
        out: dict[str, list[str]] = {}
        for row in self.conn.execute("SELECT meta_json FROM documents WHERE source_type='registry'"):
            meta = json.loads(row["meta_json"] or "{}")
            if meta.get("nct_id") and len(meta.get("org_study_id", "")) >= 6:
                out.setdefault(meta["nct_id"], []).append(meta["org_study_id"])
        return out

    def _load_model(self, name: str):
        path = self.models_dir / name
        return joblib.load(path) if path.exists() else None

    @property
    def spacy(self) -> SpacyTagger:
        if self._spacy is None:
            self._spacy = SpacyTagger()
        return self._spacy

    def _parse(self, path: Path, doc_id: str, source_type: str | None) -> Document:
        ext = path.suffix.lower()
        if source_type == "registry" and ext == ".json":
            return load_registry(path, doc_id)
        if source_type == "publication" and ext in (".xml", ".nxml"):
            return load_jats(path, doc_id)
        if source_type == "regulatory_review" and ext == ".pdf":
            return load_pdf(path, doc_id, "regulatory_review", self.cfg.get("pdf_min_quality", 0.35))
        return load_any(path, doc_id, source_type)

    # ---------------------------------------------------------------- main entry point
    def ingest_document(self, path: Path, doc_id: str | None = None, source_type: str | None = None,
                        trial_ids: list[str] | None = None, extra_meta: dict | None = None) -> dict:
        t0, timings = time.perf_counter(), {}

        def lap(name: str, start: float) -> float:
            now = time.perf_counter()
            timings[name] = round(now - start, 4)
            return now

        data = path.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        doc_id = doc_id or f"upload:{path.stem}:{sha[:8]}"
        existing = doc_exists_by_hash(self.conn, sha)
        t = lap("hash_check", t0)
        if existing:
            return {"doc_id": doc_id, "status": "skipped_exact_duplicate", "duplicate_of": existing, "timings": timings}
        if self.conn.execute("SELECT 1 FROM documents WHERE doc_id=?", (doc_id,)).fetchone():
            logger.info("%s changed since last ingestion: replacing old version", doc_id)
            delete_document(self.conn, doc_id)

        doc = self._parse(path, doc_id, source_type)
        if trial_ids:
            doc.trial_ids = trial_ids
        t = lap("parse", t)
        if doc.meta.get("pdf_readable") is False:
            self._store_document(doc, path, sha, None, 0, extra_meta, status="unreadable_pdf")
            self.conn.commit()
            return {"doc_id": doc_id, "status": "unreadable_pdf", "meta": doc.meta, "timings": timings}

        full_text, spans = build_full_text(doc)
        text_path = self.text_dir / f"{safe_name(doc_id)}.txt"
        text_path.write_text(full_text, encoding="utf-8")
        chunks = chunk_document(full_text, spans, self.cfg["chunk_size_tokens"], self.cfg["chunk_overlap_tokens"])
        t = lap("chunk", t)

        # --- store document + sections, then chunks with dedup ---
        self._store_document(doc, path, sha, text_path, len(chunks), extra_meta, status="ok")
        section_ids = {}
        for sp in spans:
            cur = self.conn.execute(
                "INSERT INTO sections (doc_id, ord, heading, section_type_weak, page_start, page_end, char_start, char_end) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (doc_id, sp.ord, sp.heading, weak_section_label(sp.heading, sp.kind_hint), sp.page_start, sp.page_end,
                 sp.char_start, sp.char_end))
            section_ids[sp.ord] = cur.lastrowid
        chunk_ids, n_exact, n_near, n_twin, dup_ids = [], 0, 0, 0, set()
        for ch in chunks:
            h = exact_hash(ch.text)
            cur = self.conn.execute(
                "INSERT INTO chunks (doc_id, section_id, ord, text, heading, char_start, char_end, page_start, page_end, "
                "n_tokens, chunk_hash) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (doc_id, section_ids[ch.section_ord], ch.ord, ch.text, ch.heading, ch.char_start, ch.char_end,
                 ch.page_start, ch.page_end, ch.n_tokens, h))
            cid = cur.lastrowid
            chunk_ids.append(cid)
            twin = self.conn.execute("SELECT chunk_id FROM chunks WHERE chunk_hash=? AND chunk_id<? ORDER BY chunk_id LIMIT 1",
                                     (h, cid)).fetchone()
            if twin and not self._shares_trial(twin[0], doc.trial_ids):
                # P3f: same text in the record of a DIFFERENT trial (twin trials such as DETERMINE-Reduced/-Preserved
                # share arm descriptions) is detected and reported, but stays searchable: it is evidence about
                # another trial, so hiding it would hide that trial's evidence.
                self.conn.execute("UPDATE chunks SET duplicate_kind=? WHERE chunk_id=?", (f"twin_exact:{twin[0]}", cid))
                twin, exact_twin = None, True
                n_twin += 1
            else:
                exact_twin = False
            if twin:
                self.conn.execute("UPDATE chunks SET duplicate_of=?, duplicate_kind='exact' WHERE chunk_id=?", (twin[0], cid))
                n_exact += 1
                dup_ids.add(cid)
                continue
            near, jac, blob = self.neardup.check_and_add(cid, ch.text)
            self.conn.execute("UPDATE chunks SET minhash=? WHERE chunk_id=?", (blob, cid))
            if near is not None and exact_twin:
                near = None                  # already recorded as twin_exact; keep that label
            if near is not None and not self._shares_trial(near, doc.trial_ids):
                self.conn.execute("UPDATE chunks SET duplicate_kind=? WHERE chunk_id=?", (f"twin_near:{jac:.2f}:{near}", cid))
                near = None
                n_twin += 1
            if near is not None:
                self.conn.execute("UPDATE chunks SET duplicate_of=?, duplicate_kind=? WHERE chunk_id=?",
                                  (near, f"near:{jac:.2f}", cid))
                n_near += 1
                dup_ids.add(cid)
        t = lap("store_and_dedup", t)

        # --- classification (only if models were trained by scripts.build_corpus_db) ---
        texts = [c.text for c in chunks]
        if self.section_model is not None and texts:
            for cid, label in zip(chunk_ids, self.section_model.predict(texts)):
                self.conn.execute("UPDATE chunks SET section_type_pred=? WHERE chunk_id=?", (label, cid))
        if self.doctype_model is not None and texts:
            proba = self.doctype_model.predict_proba(texts).mean(axis=0)
            label = self.doctype_model.classes_[int(np.argmax(proba))]
            self.conn.execute("UPDATE documents SET doc_type_pred=?, doc_type_conf=? WHERE doc_id=?",
                              (label, float(proba.max()), doc_id))
        t = lap("classify", t)

        # --- entities (none from back-matter: disclosures, funding, ...; P3f) ---
        backmatter = [is_backmatter(c.heading, c.text) for c in chunks]
        dict_ents = [[] if bm else self.tagger.tag(x) for x, bm in zip(texts, backmatter)]
        spacy_ents = self.spacy.tag_many(texts) if texts else []
        spacy_ents = [[] if bm else e for e, bm in zip(spacy_ents, backmatter)]
        skip_ids = dup_ids | {cid for cid, bm in zip(chunk_ids, backmatter) if bm}
        if not doc.trial_ids:          # uploads: link to trials mentioned most often
            counts = Counter(e.canonical for ents in dict_ents for e in ents if e.label == "TRIAL")
            doc.trial_ids = [k for k, _ in counts.most_common(3)]
            self.conn.execute("UPDATE documents SET trial_ids=? WHERE doc_id=?", (";".join(doc.trial_ids), doc_id))
        rows = [(cid, doc_id, e.label, e.text, e.canonical, e.start, e.end, e.method)
                for cid, d_e, s_e in zip(chunk_ids, dict_ents, spacy_ents) for e in d_e + s_e]
        self.conn.executemany("INSERT INTO entities (chunk_id, doc_id, label, text, canonical, start, end, method) "
                              "VALUES (?,?,?,?,?,?,?,?)", rows)
        t = lap("entities", t)

        # --- frames + relations ---
        frames = []
        if doc.source_type == "registry" and doc.structured:
            by_heading: dict[str, list[tuple[int, str]]] = {}
            for cid, ch in zip(chunk_ids, chunks):
                by_heading.setdefault(ch.heading, []).append((cid, ch.text))
            for fr in registry_frames(doc.structured, doc_id, self.tagger, registry_outcome_text):
                cands = next((v for h, v in by_heading.items() if fr.outcome[:60] in h), [])
                fr.chunk_id = _frame_chunk(cands, fr.value)
                frames.append(fr)
        else:
            for cid, x, d_e in zip(chunk_ids, texts, dict_ents):
                if cid in skip_ids:         # index once (duplicates) and no evidence from back-matter
                    continue
                for fr in text_frames(x, d_e, doc_id, doc.source_type, doc.trial_ids, self.tagger):
                    fr.chunk_id = cid
                    frames.append(fr)
        if frames:
            cols = list(frames[0].row().keys())
            self.conn.executemany(f"INSERT INTO frames ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                                  [tuple(f.row().values()) for f in frames])
        rels = self._relations(doc, chunk_ids, texts, dict_ents, frames, skip_ids)
        self.conn.executemany("INSERT INTO relations (subj, pred, obj, doc_id, chunk_id, evidence, method) VALUES (?,?,?,?,?,?,?)", rels)
        t = lap("frames_relations", t)

        total = round(time.perf_counter() - t0, 3)
        self.resolve_primary_placeholders()
        self.conn.execute("INSERT INTO ingest_log VALUES (?,?,?,?,?,?)",
                          (doc_id, datetime.now(timezone.utc).isoformat(timespec="seconds"), total,
                           json.dumps(timings), len(chunks), "ok"))
        self.conn.commit()
        if doc.source_type == "registry":      # new sponsor study number -> new TRIAL synonym for later docs
            self.tagger = DictionaryTagger(self._sponsor_ids())
        return {"doc_id": doc_id, "status": "ok", "source_type": doc.source_type, "file_format": doc.file_format,
                "sections": len(spans), "chunks": len(chunks), "exact_dup_chunks": n_exact, "near_dup_chunks": n_near,
                "twin_trial_chunks": n_twin,
                "entities": len(rows), "frames": len(frames), "relations": len(rels), "trial_ids": doc.trial_ids,
                "meta": doc.meta, "seconds": total, "timings": timings}

    # ---------------------------------------------------------------- storage helpers
    def resolve_primary_placeholders(self) -> int:
        """P7d: a text frame about "the primary endpoint" gets the trial's registry primary outcome, but only when the
        registry names exactly ONE primary outcome (DETERMINE has three -> left as primary_endpoint, never guessed)."""
        n = 0
        for (trial,) in self.conn.execute("SELECT DISTINCT trial_id FROM frames WHERE outcome_canonical='primary_endpoint'").fetchall():
            prim = {r[0] for r in self.conn.execute("SELECT DISTINCT outcome_canonical FROM frames WHERE trial_id=? AND "
                                                    "method='registry_structured' AND outcome_type='primary' AND outcome_canonical<>''", (trial,))}
            if len(prim) == 1:
                n += self.conn.execute("UPDATE frames SET outcome_canonical=? WHERE trial_id=? AND outcome_canonical='primary_endpoint'",
                                       (prim.pop(), trial)).rowcount
        return n

    def _store_document(self, doc: Document, path: Path, sha: str, text_path: Path | None, n_chunks: int,
                        extra_meta: dict | None, status: str) -> None:
        meta = {**doc.meta, **(extra_meta or {}), "status": status}
        rel = lambda p: str(p.relative_to(REPO_ROOT)) if p and p.is_relative_to(REPO_ROOT) else (str(p) if p else None)
        self.conn.execute(
            "INSERT INTO documents (doc_id, source_type, file_format, title, trial_ids, local_path, text_path, sha256, "
            "licence, url, meta_json, n_chunks, added_at, doc_date) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (doc.doc_id, doc.source_type, doc.file_format, doc.title, ";".join(doc.trial_ids), rel(path), rel(text_path),
             sha, meta.pop("licence", ""), meta.pop("url", ""), json.dumps(meta), n_chunks,
             datetime.now(timezone.utc).isoformat(timespec="seconds"), meta.get("doc_date") or None))

    def _relations(self, doc: Document, chunk_ids, texts, dict_ents, frames, dup_ids=frozenset()) -> list[tuple]:
        rels: set[tuple] = set()
        pred = PROVENANCE_PRED.get(doc.source_type, "mentioned_in")
        for trial in doc.trial_ids:
            rels.add((trial, pred, doc.doc_id, doc.doc_id, None, doc.title[:300], "provenance"))
        if doc.source_type == "registry" and doc.structured:
            ps = doc.structured.get("protocolSection", {})
            nct = doc.trial_ids[0] if doc.trial_ids else ""
            for iv in _dig(ps, "armsInterventionsModule", "interventions", default=[]) or []:
                for e in self.tagger.tag(iv.get("name", "")):
                    if e.label == "DRUG":
                        p = "compared_with" if e.canonical == "placebo" else "tested_in"
                        rels.add((nct, p, e.canonical, doc.doc_id, None, iv.get("name", ""), "registry_structured")
                                 if p == "compared_with" else
                                 (e.canonical, p, nct, doc.doc_id, None, iv.get("name", ""), "registry_structured"))
            for kind in ("primaryOutcomes", "secondaryOutcomes"):
                for o in _dig(ps, "outcomesModule", kind, default=[]) or []:
                    canon, _ = canonical_outcome(o.get("measure", ""), self.tagger)
                    obj = canon or o.get("measure", "")[:120]
                    rels.add((nct, f"has_{kind[:-8]}_outcome", obj, doc.doc_id, None, o.get("measure", "")[:300], "registry_structured"))
            sponsor = _dig(ps, "sponsorCollaboratorsModule", "leadSponsor", "name", default="")
            if sponsor:
                rels.add((nct, "sponsored_by", sponsor, doc.doc_id, None, sponsor, "registry_structured"))
            cond_text = " ".join(_dig(ps, "conditionsModule", "conditions", default=[]) or []) + " " + \
                        (_dig(ps, "eligibilityModule", "eligibilityCriteria", default="") or "")[:3000]
            for e in {e.canonical for e in self.tagger.tag(cond_text) if e.label == "POPULATION"}:
                rels.add((nct, "enrolled", e, doc.doc_id, None, "conditions/eligibility", "registry_structured"))
        for fr in frames:
            if fr.trial_id and fr.outcome_canonical:
                rels.add((fr.trial_id, "reports_effect_on", fr.outcome_canonical, doc.doc_id, fr.chunk_id,
                          fr.evidence[:300], fr.method))
        if doc.source_type != "registry":
            for cid, x, ents in zip(chunk_ids, texts, dict_ents):
                if cid in dup_ids:
                    continue
                for s, e in sentences(x):
                    in_sent = [en for en in ents if s <= en.start < e]
                    for tr in {en.canonical for en in in_sent if en.label == "TRIAL"}:
                        for dr in {en.canonical for en in in_sent if en.label == "DRUG" and en.canonical != "placebo"}:
                            rels.add((tr, "mentions_drug", dr, doc.doc_id, cid, x[s:e][:300], "sentence_cooccurrence"))
        # one textual relation per (subj, pred, obj, doc) is enough evidence for graph retrieval
        unique: dict[tuple, tuple] = {}
        for r in rels:
            unique.setdefault((r[0], r[1], r[2], r[3]), r)
        return list(unique.values())
