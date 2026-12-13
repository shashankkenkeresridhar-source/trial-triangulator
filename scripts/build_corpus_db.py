"""P2: ingest the whole corpus (data/manifest.csv) into SQLite, train + evaluate the classifiers, write a report.

    python -m scripts.build_corpus_db              # incremental: only new/changed files are processed
    python -m scripts.build_corpus_db --rebuild    # start from an empty database

Output: data/processed/triangulator.sqlite, data/processed/text/, models/ingest_*.joblib,
        results/p2_ingestion/report.md + metrics.json (committed).
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import joblib

from src.ingest.classify import SECTION_TYPES, grouped_cv, make_model, top_features
from src.ingest.pipeline import Ingestor
from src.utils.config import REPO_ROOT, config_hash, load_config, resolve_path
from src.utils.logging_setup import get_logger, setup_logging

logger = get_logger("build_corpus_db")


def train_classifiers(ing: Ingestor, seed: int) -> dict:
    conn = ing.conn
    rows = conn.execute(
        "SELECT c.chunk_id, c.text, c.doc_id, d.source_type, s.section_type_weak FROM chunks c "
        "JOIN documents d ON d.doc_id = c.doc_id JOIN sections s ON s.section_id = c.section_id "
        "WHERE d.source_type IN ('registry','publication','regulatory_review')").fetchall()
    out: dict = {}
    if not rows:
        return out
    texts = [r["text"] for r in rows]
    groups = [r["doc_id"] for r in rows]

    # --- document type ---
    labels = [r["source_type"] for r in rows]
    if len(set(labels)) >= 2:
        cv = grouped_cv(texts, labels, groups, n_splits=3, seed=seed)
        # document-level accuracy: majority vote of out-of-fold chunk predictions
        votes = defaultdict(Counter)
        for g, p in zip(groups, cv["predictions"]):
            if p is not None:
                votes[g][p] += 1
        truth = {g: l for g, l in zip(groups, labels)}
        doc_acc = sum(votes[g].most_common(1)[0][0] == truth[g] for g in votes) / max(len(votes), 1)
        model = make_model(seed).fit(texts, labels)
        joblib.dump(model, ing.models_dir / "ingest_doc_type.joblib")
        out["doc_type"] = {"chunks": len(texts), "documents": len(votes), "cv_folds": cv["n_splits"],
                           "chunk_accuracy": round(cv["accuracy"], 4), "chunk_macro_f1": round(cv["macro_f1"], 4),
                           "document_accuracy_majority_vote": round(doc_acc, 4), "report": cv["report"],
                           "excluded_from_cv": cv["excluded_classes"],
                           "top_features": top_features(model)}
        for g, c in votes.items():
            label, n = c.most_common(1)[0]
            conn.execute("UPDATE documents SET doc_type_pred=?, doc_type_conf=? WHERE doc_id=?",
                         (label, n / sum(c.values()), g))

    # --- section type (weak labels) ---
    lab_idx = [i for i, r in enumerate(rows) if r["section_type_weak"]]
    s_texts = [texts[i] for i in lab_idx]
    s_labels = [rows[i]["section_type_weak"] for i in lab_idx]
    s_groups = [groups[i] for i in lab_idx]
    if len(set(s_labels)) >= 2:
        cv = grouped_cv(s_texts, s_labels, s_groups, n_splits=3, seed=seed)
        model = make_model(seed).fit(s_texts, s_labels)
        joblib.dump(model, ing.models_dir / "ingest_section_type.joblib")
        preds = model.predict(texts)
        conn.executemany("UPDATE chunks SET section_type_pred=? WHERE chunk_id=?",
                         [(p, r["chunk_id"]) for p, r in zip(preds, rows)])
        unlabeled = [p for i, p in enumerate(preds) if not rows[i]["section_type_weak"]]
        out["section_type"] = {"weak_label_coverage": round(len(lab_idx) / len(rows), 4),
                               "labelled_chunks": len(lab_idx), "classes": SECTION_TYPES, "cv_folds": cv["n_splits"],
                               "accuracy_vs_weak_labels": round(cv["accuracy"], 4), "macro_f1": round(cv["macro_f1"], 4),
                               "excluded_from_cv": cv["excluded_classes"],
                               "report": cv["report"], "label_distribution": dict(Counter(s_labels)),
                               "predicted_for_unlabelled": {str(k): v for k, v in Counter(unlabeled).items()}, "top_features": top_features(model)}
    conn.commit()
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rebuild", action="store_true", help="delete the database and start from scratch")
    args = parser.parse_args()
    config = load_config()
    setup_logging(config)
    seed = config["project"]["seed"]
    from scripts.check_trial_names import check   # P3e: never build with a wrong trial-id -> name map
    problems = check()
    if problems:
        logger.error("Trial name check failed, database NOT built:\n  %s", "\n  ".join(problems))
        return 1
    if args.rebuild:
        for p in (resolve_path(config, "sqlite_db"), resolve_path(config, "processed_data") / "text"):
            if p.is_dir():
                shutil.rmtree(p)
            elif p.exists():
                p.unlink()
        for p in resolve_path(config, "models_dir").glob("ingest_*.joblib"):
            p.unlink()
        if resolve_path(config, "index_dir").exists():
            # chunk ids are re-assigned on a rebuild, so old retrieval indexes would point to the wrong chunks
            shutil.rmtree(resolve_path(config, "index_dir"))
        logger.info("Rebuild: database, texts, ingest models and retrieval indexes removed "
                    "(run scripts.build_index afterwards)")
    resolve_path(config, "models_dir").mkdir(parents=True, exist_ok=True)

    ing = Ingestor(config)
    manifest = list(csv.DictReader(resolve_path(config, "manifest").open(encoding="utf-8")))
    # registry first: their sponsor study numbers become TRIAL synonyms for the publications and reviews
    manifest.sort(key=lambda r: {"registry": 0, "publication": 1}.get(r["source_type"], 2))
    t_all = time.perf_counter()
    results = []
    for row in manifest:
        path = REPO_ROOT / row["local_path"]
        if not path.exists():
            logger.error("Missing file %s (run scripts.fetch_corpus)", path)
            continue
        res = ing.ingest_document(path, doc_id=row["doc_id"], source_type=row["source_type"],
                                  trial_ids=[t for t in row["trial_ids"].split(";") if t],
                                  extra_meta={"licence": row["licence"], "url": row["url"]})
        logger.info("%-45s %-24s %s chunks, %.1fs", row["doc_id"], res["status"], res.get("chunks", "-"),
                    res.get("seconds", 0))
        results.append(res)
    ingest_seconds = time.perf_counter() - t_all
    new_docs = [r for r in results if r["status"] == "ok"]

    metrics = {"run": datetime.now().isoformat(timespec="seconds"), "config_hash": config_hash(config),
               "chunk_size_tokens": config["ingest"]["chunk_size_tokens"],
               "chunk_overlap_tokens": config["ingest"]["chunk_overlap_tokens"],
               "documents_processed_this_run": len(new_docs),
               "documents_skipped_unchanged": sum(r["status"] == "skipped_exact_duplicate" for r in results),
               "ingest_seconds_this_run": round(ingest_seconds, 2)}
    if new_docs or args.rebuild or not (resolve_path(config, "models_dir") / "ingest_doc_type.joblib").exists():
        metrics["classifiers"] = train_classifiers(ing, seed)
    write_report(ing, metrics, results, config)
    return 0


def write_report(ing: Ingestor, metrics: dict, results: list[dict], config: dict) -> None:
    conn = ing.conn
    q = lambda sql, *a: conn.execute(sql, a).fetchall()
    out_dir = resolve_path(config, "results_dir") / "p2_ingestion"
    out_dir.mkdir(parents=True, exist_ok=True)
    L = [f"# P2 ingestion report", "", f"Run {metrics['run']} · config hash {metrics['config_hash']} · "
         f"chunk size {metrics['chunk_size_tokens']} / overlap {metrics['chunk_overlap_tokens']} tokens", "",
         f"This run: {metrics['documents_processed_this_run']} documents ingested, "
         f"{metrics['documents_skipped_unchanged']} unchanged documents skipped (hash check), "
         f"{metrics['ingest_seconds_this_run']} s.", "", "## Corpus by format", "",
         "| source type | format | documents | sections | chunks | exact-dup chunks | near-dup chunks |", "|---|---|---|---|---|---|---|"]
    for r in q("SELECT d.source_type st, d.file_format ff, COUNT(DISTINCT d.doc_id) nd, "
               "(SELECT COUNT(*) FROM sections s JOIN documents d2 ON d2.doc_id=s.doc_id WHERE d2.source_type=d.source_type) ns, "
               "SUM(d.n_chunks) nc FROM documents d GROUP BY d.source_type, d.file_format"):
        dup = q("SELECT SUM(c.duplicate_kind='exact'), SUM(c.duplicate_kind LIKE 'near%') FROM chunks c "
                "JOIN documents d ON d.doc_id=c.doc_id WHERE d.source_type=?", r["st"])[0]
        L.append(f"| {r['st']} | {r['ff']} | {r['nd']} | {r['ns']} | {r['nc']} | {dup[0] or 0} | {dup[1] or 0} |")
    pdfs = q("SELECT doc_id, meta_json FROM documents WHERE file_format='pdf'")
    if pdfs:
        L += ["", "## PDF text extraction", "", "| document | pages | extractor | text quality | readable |", "|---|---|---|---|---|"]
        for p in pdfs:
            m = json.loads(p["meta_json"])
            L.append(f"| {p['doc_id']} | {m.get('pages')} | {m.get('pdf_method')} | {m.get('pdf_quality')} | {m.get('pdf_readable')} |")
    c = metrics.get("classifiers", {})
    if "doc_type" in c:
        d = c["doc_type"]
        L += ["", "## Document-type classifier (TF-IDF + Logistic Regression)", "",
              f"Grouped {d['cv_folds']}-fold CV (whole documents held out): chunk accuracy **{d['chunk_accuracy']}**, "
              f"macro-F1 {d['chunk_macro_f1']}, document accuracy by majority vote **{d['document_accuracy_majority_vote']}** "
              f"({d['documents']} documents)." + (f" Classes with < 2 documents excluded from CV: {d['excluded_from_cv']}." if d["excluded_from_cv"] else ""),
              "", "```", d["report"], "```",
              "Most indicative n-grams: " + "; ".join(f"**{k}**: {', '.join(v)}" for k, v in d["top_features"].items())]
    if "section_type" in c:
        s = c["section_type"]
        L += ["", "## Section-type classifier (weak labels from headings)", "",
              f"Weak-label coverage: {s['weak_label_coverage']} of chunks ({s['labelled_chunks']}). "
              f"Grouped {s['cv_folds']}-fold CV accuracy against the WEAK labels: **{s['accuracy_vs_weak_labels']}**, "
              f"macro-F1 {s['macro_f1']}. These numbers measure agreement with the heading rules, not human-verified truth.",
              "", f"Weak label distribution: {s['label_distribution']}",
              f"Predicted types for chunks without a weak label: {s['predicted_for_unlabelled']}", "", "```", s["report"], "```"]
    L += ["", "## Duplicate examples", ""]
    for r in q("SELECT c.chunk_id, c.doc_id, c.duplicate_kind, c.text, o.chunk_id oid, o.doc_id odoc, o.text otext "
               "FROM chunks c JOIN chunks o ON o.chunk_id=c.duplicate_of ORDER BY (c.doc_id = o.doc_id), c.chunk_id LIMIT 3"):
        L += [f"- chunk {r['chunk_id']} ({r['doc_id']}) is **{r['duplicate_kind']}** duplicate of chunk {r['oid']} ({r['odoc']})",
              f"  - this: \"{r['text'][:160]}...\"", f"  - first: \"{r['otext'][:160]}...\""]
    twins = q("SELECT c.chunk_id, c.doc_id, c.duplicate_kind FROM chunks c WHERE c.duplicate_kind LIKE 'twin%' ORDER BY c.chunk_id")
    L += ["", f"Cross-trial twins (same text in records of DIFFERENT trials; detected, but kept searchable): {len(twins)}"]
    L += [f"- chunk {r['chunk_id']} ({r['doc_id']}): {r['duplicate_kind']}" for r in twins[:5]]
    L += ["", "## Entities", "", "| label | mentions | top canonical values |", "|---|---|---|"]
    for r in q("SELECT label, COUNT(*) n FROM entities GROUP BY label ORDER BY n DESC"):
        top = q("SELECT canonical, COUNT(*) n FROM entities WHERE label=? GROUP BY canonical ORDER BY n DESC LIMIT 5", r["label"])
        L.append(f"| {r['label']} | {r['n']} | {', '.join(f'{t[0]} ({t[1]})' for t in top)} |")
    L += ["", "## Relations", "", "| predicate | count |", "|---|---|"]
    L += [f"| {r['pred']} | {r['n']} |" for r in q("SELECT pred, COUNT(*) n FROM relations GROUP BY pred ORDER BY n DESC")]
    L += ["", "Five examples (check them against the source):", ""]
    for r in q("SELECT subj, pred, obj, doc_id, evidence FROM relations WHERE method != 'provenance' ORDER BY RANDOM() LIMIT 5"):
        L.append(f"- ({r['subj']}, **{r['pred']}**, {r['obj']}) · {r['doc_id']} · \"{(r['evidence'] or '')[:140]}\"")
    L += ["", "## Evidence Frames", "", "| source | method | frames | with outcome id | with trial |", "|---|---|---|---|---|"]
    for r in q("SELECT source_type, method, COUNT(*) n, SUM(outcome_canonical!='') o, SUM(trial_id!='') t FROM frames GROUP BY source_type, method"):
        L.append(f"| {r['source_type']} | {r['method']} | {r['n']} | {r['o']} | {r['t']} |")
    for method in ("registry_structured", "regex_sentence"):
        L += ["", f"Five {method} frames:", ""]
        for r in q("SELECT * FROM frames WHERE method=? AND value IS NOT NULL ORDER BY RANDOM() LIMIT 5", method):
            L.append(f"- {r['trial_id'] or '?'} · {r['outcome_canonical'] or r['outcome'][:60] or '?'} · {r['statistic_type']} "
                     f"{r['value']} ({r['ci_low']}–{r['ci_high']}) p {r['p_value'] or '–'} · pop {r['population'] or '–'} · "
                     f"set {(r['analysis_set'] or '–')[:40]} · time {(r['timepoint'] or '–')[:40]} · {r['doc_id']}")
    L += ["", "## Registry primary outcomes → canonical outcome id (CHECK EACH ROW BY EYE)", "",
          "Requirement 4E compares frames by this id, so a wrong mapping produces a wrong comparison. "
          "If a row is wrong, fix the synonyms in `configs/domain_terms.yaml` and rebuild.", "",
          "| trial | registry outcome title | canonical id | estimate |", "|---|---|---|---|"]
    for r in q("SELECT DISTINCT trial_id, outcome, outcome_canonical, statistic_type, value, ci_low, ci_high FROM frames "
               "WHERE method='registry_structured' AND outcome_type='primary' ORDER BY trial_id"):
        L.append(f"| {r['trial_id']} | {r['outcome'][:110]} | **{r['outcome_canonical'] or '(none)'}** | "
                 f"{r['statistic_type']} {r['value']} ({r['ci_low']}–{r['ci_high']}) |")
    L += ["", "## Ingestion time per document (this run)", "", "| document | status | chunks | seconds | slowest step |", "|---|---|---|---|---|"]
    for r in results:
        t = r.get("timings", {})
        slow = max(t, key=t.get) if t else "-"
        L.append(f"| {r['doc_id']} | {r['status']} | {r.get('chunks', '-')} | {r.get('seconds', '-')} | {slow} |")
    (out_dir / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2, default=str), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    sys.exit(main())
