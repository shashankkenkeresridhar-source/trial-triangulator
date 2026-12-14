"""P6: train and evaluate the query-intent classifier (brief 4C: fine-tuned transformer + baseline comparison).

    python -m scripts.train_intent                # full run (GPU recommended; CPU works, slower)
    python -m scripts.train_intent --no-bert      # data, overlap check and baselines only

Steps
 1. Generate ~400 template questions (src/nlu/intent_data.py).
 2. Leakage check: drop any training question too similar to ANY evaluation query (test + dev):
    embedding cosine > nlu.intent.eval_overlap_max_cosine (MiniLM), and TF-IDF cosine > the same threshold.
 3. Split by TEMPLATE: 3 templates per label are held out as validation, so validation questions have unseen wording.
 4. Three systems on the same splits: rule-based router (P3), TF-IDF + logistic regression, fine-tuned DistilBERT.
 5. Evaluate on (a) held-out templates, (b) the real evaluation queries, which were written separately and never
    used for training or tuning (type 'conflict' has no intent label: reported as a prediction distribution only).
Outputs: models/intent_distilbert/ (weights, gitignored), results/p6_intent/{report.md, metrics.json,
eval_predictions.csv, overlap_removed.csv}.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.metrics.pairwise import cosine_similarity

from src.nlu.intent import DistilBertIntent, tfidf_baseline, time_per_query
from src.nlu.intent_data import generate
from src.utils.config import REPO_ROOT, config_hash, load_config, resolve_path
from src.utils.logging_setup import get_logger, setup_logging

ROUTER_LABELS = {"exact", "semantic", "temporal", "relational", "multi_hop"}


def load_eval() -> list[dict]:
    rows = []
    for name in ("queries.jsonl", "dev_queries.jsonl"):
        p = REPO_ROOT / "eval" / name
        if p.exists():
            rows += [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    return rows


def overlap_filter(train: list[dict], eval_q: list[str], thr: float, log) -> tuple[list[dict], list[dict], dict]:
    from sklearn.feature_extraction.text import TfidfVectorizer
    texts = [x["text"] for x in train]
    vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True).fit(texts + eval_q)
    tf = cosine_similarity(vec.transform(texts), vec.transform(eval_q)).max(1)
    emb = np.zeros(len(texts))
    method = "tfidf only (sentence-transformers not available)"
    try:
        from sentence_transformers import SentenceTransformer
        m = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        a = m.encode(texts, normalize_embeddings=True, batch_size=64)
        b = m.encode(eval_q, normalize_embeddings=True, batch_size=64)
        emb = (a @ b.T).max(1)
        method = "MiniLM embedding cosine + TF-IDF cosine"
    except Exception as e:  # noqa: BLE001
        log.warning("Embedding overlap check skipped: %s", e)
    keep, removed = [], []
    for x, s1, s2 in zip(train, emb, tf):
        (removed if max(s1, s2) > thr else keep).append({**x, "emb_cos": round(float(s1), 3), "tfidf_cos": round(float(s2), 3)})
    stats = {"method": method, "threshold": thr, "generated": len(train), "removed": len(removed),
             "max_embedding_cosine_kept": round(float(max((k["emb_cos"] for k in keep), default=0)), 3),
             "max_tfidf_cosine_kept": round(float(max((k["tfidf_cos"] for k in keep), default=0)), 3)}
    return keep, removed, stats


def split_by_template(data: list[dict], per_label: int, seed: int) -> tuple[list[dict], list[dict]]:
    rng = random.Random(seed)
    val_templates = set()
    for label in sorted({x["label"] for x in data}):
        tpls = sorted({x["template"] for x in data if x["label"] == label})
        rng.shuffle(tpls)
        val_templates |= set(tpls[:per_label])
    return [x for x in data if x["template"] not in val_templates], [x for x in data if x["template"] in val_templates]


def scores(y_true, y_pred, labels) -> dict:
    return {"n": len(y_true), "accuracy": round(accuracy_score(y_true, y_pred), 4),
            "macro_f1": round(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0), 4),
            "report": classification_report(y_true, y_pred, labels=labels, zero_division=0),
            "confusion": confusion_matrix(y_true, y_pred, labels=labels).tolist()}


def train_bert(train, val, labels, cfg, out_dir: Path, seed: int, log) -> dict:
    import torch
    from transformers import (AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup,
                              set_seed)
    set_seed(seed)
    device = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
    l2i = {l: i for i, l in enumerate(labels)}
    tok = AutoTokenizer.from_pretrained(cfg["base_model"])
    model = AutoModelForSequenceClassification.from_pretrained(
        cfg["base_model"], num_labels=len(labels), id2label=dict(enumerate(labels)), label2id=l2i).to(device)
    n_params = sum(p.numel() for p in model.parameters())

    def batches(rows, shuffle):
        idx = list(range(len(rows)))
        if shuffle:
            random.Random(seed).shuffle(idx)
        for i in range(0, len(idx), cfg["batch_size"]):
            chunk = [rows[j] for j in idx[i:i + cfg["batch_size"]]]
            enc = tok([r["text"] for r in chunk], truncation=True, max_length=cfg["max_length"], padding=True, return_tensors="pt")
            enc["labels"] = torch.tensor([l2i[r["label"]] for r in chunk])
            yield {k: v.to(device) for k, v in enc.items()}

    opt = torch.optim.AdamW(model.parameters(), lr=float(cfg["learning_rate"]), weight_decay=0.01)
    steps = cfg["epochs"] * ((len(train) + cfg["batch_size"] - 1) // cfg["batch_size"])
    sched = get_linear_schedule_with_warmup(opt, int(0.1 * steps), steps)
    history, t0 = [], time.perf_counter()
    for ep in range(cfg["epochs"]):
        model.train()
        losses = []
        for b in batches(train, shuffle=True):
            loss = model(**b).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step(), sched.step(), opt.zero_grad()
            losses.append(loss.item())
        model.eval()
        with torch.no_grad():
            pred = []
            for b in batches(val, shuffle=False):
                pred += model(**{k: v for k, v in b.items() if k != "labels"}).logits.argmax(-1).tolist()
        acc = accuracy_score([l2i[r["label"]] for r in val], pred)
        history.append({"epoch": ep + 1, "train_loss": round(float(np.mean(losses)), 4), "val_accuracy": round(acc, 4)})
        log.info("epoch %d  loss %.4f  val acc %.4f", ep + 1, np.mean(losses), acc)
    train_seconds = round(time.perf_counter() - t0, 1)
    out_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(out_dir)
    tok.save_pretrained(out_dir)
    (out_dir / "intent_meta.json").write_text(json.dumps({"labels": labels, "max_length": cfg["max_length"],
                                                          "base_model": cfg["base_model"], "seed": seed}, indent=2))
    return {"device": device, "parameters": n_params, "train_seconds": train_seconds, "history": history}


def rule_router_predictions(config, texts: list[str]) -> list[str] | None:
    try:
        from src.retrieval.engine import RetrievalEngine
        from src.retrieval.router import route
        eng = RetrievalEngine(config, load_dense=False)
        out = []
        for t in texts:
            _, ginfo = eng.graph.search(t, 1)
            out.append(route(t, ginfo, eng.rcfg["router"]["weights"])["intent"])
        return out
    except Exception:  # noqa: BLE001  (no database on this machine)
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-bert", action="store_true")
    ap.add_argument("--val-templates-per-label", type=int, default=3)
    args = ap.parse_args()
    config = load_config()
    setup_logging(config)
    log = get_logger("train_intent")
    cfg, seed = config["nlu"]["intent"], config["project"]["seed"]
    labels = cfg["labels"]
    out = resolve_path(config, "results_dir") / "p6_intent"
    out.mkdir(parents=True, exist_ok=True)

    data = generate(seed=seed)
    ev = load_eval()
    keep, removed, ov = overlap_filter(data, [e["query"] for e in ev], cfg["eval_overlap_max_cosine"], log)
    with open(out / "overlap_removed.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["text", "label", "template", "emb_cos", "tfidf_cos"])
        w.writeheader(), w.writerows(removed)
    train, val = split_by_template(keep, args.val_templates_per_label, seed)
    log.info("data: %d generated, %d removed by overlap check, train %d / val %d", len(data), len(removed), len(train), len(val))

    # Intent is read from the wording. 'unanswerable' as an INTENT means out of scope (other drugs/trials/topics).
    # Eval items that are unanswerable only because the corpus lacks a document (behaviour partial_missing, e.g.
    # "main findings of the DAPA-MI paper") have ordinary wording; detecting those is the verifier's job (4F, P8),
    # so they are excluded here and counted separately.
    ev_l = [e for e in ev if e["type"] in labels and e["expected_behaviour"] != "partial_missing"]
    ev_gap = [e for e in ev if e["type"] in labels and e["expected_behaviour"] == "partial_missing"]
    ev_conf = [e for e in ev if e["type"] not in labels]
    ev_texts, ev_true = [e["query"] for e in ev_l], [e["type"] for e in ev_l]
    metrics = {"config_hash": config_hash(config), "labels": labels, "data": {
        "generated": len(data), "overlap": ov, "train": len(train), "val": len(val),
        "train_by_label": dict(Counter(x["label"] for x in train)), "val_templates_per_label": args.val_templates_per_label,
        "eval_queries_with_intent_label": len(ev_l), "eval_conflict_queries": len(ev_conf),
        "eval_corpus_gap_queries_excluded": [e["id"] for e in ev_gap]}, "systems": {}}
    preds = {}

    # rule-based router (no 'unanswerable' class: it cannot abstain)
    rr = rule_router_predictions(config, [x["text"] for x in val] + ev_texts)
    if rr is not None:
        metrics["systems"]["rule_router"] = {"val": scores([x["label"] for x in val], rr[:len(val)], labels),
                                             "eval": scores(ev_true, rr[len(val):], labels)}
        preds["rule_router"] = rr[len(val):]

    base = tfidf_baseline(seed).fit([x["text"] for x in train], [x["label"] for x in train])
    metrics["systems"]["tfidf_lr"] = {"val": scores([x["label"] for x in val], base.predict([x["text"] for x in val]), labels),
                                      "eval": scores(ev_true, list(base.predict(ev_texts)), labels),
                                      "ms_per_query_cpu": round(time_per_query(base.predict, ev_texts), 3)}
    preds["tfidf_lr"] = list(base.predict(ev_texts))

    if not args.no_bert:
        mdir = resolve_path(config, "models_dir") / "intent_distilbert"
        tr = train_bert(train, val, labels, cfg, mdir, seed, log)
        clf = DistilBertIntent(mdir)
        vp = [p for p, _ in clf.predict([x["text"] for x in val])]
        ep = clf.predict(ev_texts)
        cp = clf.predict([e["query"] for e in ev_conf]) if ev_conf else []
        metrics["systems"]["distilbert"] = {**tr, "val": scores([x["label"] for x in val], vp, labels),
                                            "eval": scores(ev_true, [p for p, _ in ep], labels),
                                            "ms_per_query": round(time_per_query(clf.predict_proba, ev_texts), 2),
                                            "conflict_queries_predicted_as": dict(Counter(p for p, _ in cp))}
        preds["distilbert"] = [p for p, _ in ep]
        preds["distilbert_conf"] = [round(c, 3) for _, c in ep]

    with open(out / "eval_predictions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "split", "query", "true"] + list(preds))
        for i, e in enumerate(ev_l):
            w.writerow([e["id"], e["split"], e["query"], e["type"]] + [preds[k][i] for k in preds])
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    (out / "report.md").write_text(report(metrics), encoding="utf-8")
    print(report(metrics))
    return 0


def report(m: dict) -> str:
    d = m["data"]
    L = ["# P6: Query-intent classifier (brief 4C)", "",
         f"Config hash `{m['config_hash']}`. Labels: {', '.join(m['labels'])}.", "",
         "## Data", "",
         f"- {d['generated']} template questions generated; **{d['overlap']['removed']} removed** because they were too "
         f"similar to an evaluation query ({d['overlap']['method']}, threshold {d['overlap']['threshold']}). "
         f"Highest similarity kept: embedding {d['overlap']['max_embedding_cosine_kept']}, TF-IDF {d['overlap']['max_tfidf_cosine_kept']}.",
         f"- Train {d['train']} / validation {d['val']} (validation = {d['val_templates_per_label']} whole templates per label, unseen wording).",
         f"- Real evaluation queries with an intent label: {d['eval_queries_with_intent_label']} (test + dev; written separately, "
         f"never used for training or tuning). {d['eval_conflict_queries']} 'conflict' queries have no intent label. "
         f"Excluded corpus-gap items (wording is ordinary; the verifier must detect them, not the intent): "
         f"{', '.join(d['eval_corpus_gap_queries_excluded'])}.", "",
         "## Results", "", "| system | val accuracy | val macro-F1 | eval accuracy | eval macro-F1 | ms / query |",
         "|---|---|---|---|---|---|"]
    for name, s in m["systems"].items():
        ms = s.get("ms_per_query", s.get("ms_per_query_cpu", "–"))
        L.append(f"| {name} | {s['val']['accuracy']} | {s['val']['macro_f1']} | {s['eval']['accuracy']} | {s['eval']['macro_f1']} | {ms} |")
    L += ["", "The rule-based router has no 'unanswerable' class, so it cannot score on those queries by design.", ""]
    if "distilbert" in m["systems"]:
        b = m["systems"]["distilbert"]
        L += [f"DistilBERT: {b['parameters']:,} parameters, trained on {b['device']} in {b['train_seconds']} s.",
              "", "| epoch | train loss | val accuracy |", "|---|---|---|"]
        L += [f"| {h['epoch']} | {h['train_loss']} | {h['val_accuracy']} |" for h in b["history"]]
        L += ["", f"Conflict queries were predicted as: {b['conflict_queries_predicted_as']}", ""]
    for name, s in m["systems"].items():
        L += [f"### {name}: evaluation queries", "", "```", s["eval"]["report"], "```",
              f"Confusion (rows = true, columns = predicted, order {m['labels']}): {s['eval']['confusion']}", ""]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
