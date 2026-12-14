"""Query-intent classifiers (brief 4C): fine-tuned DistilBERT and its TF-IDF + logistic-regression baseline.

Why DistilBERT: a 66M-parameter distilled BERT keeps ~97% of BERT's language understanding at 60% of the size and
runs in a few ms per query on CPU, which matters because the classifier runs on every question, before retrieval.
Intent depends on wording and structure ("compare X and Y", "which trials", "at week 12", lay paraphrases), which a
contextual encoder captures; the baseline sees only n-grams. Uncased: questions are typed in any case.
Training: full fine-tuning (all layers + a new 6-way head), cross-entropy, AdamW, linear warm-up/decay; settings in
configs/default.yaml nlu.intent (fixed before training, not tuned on test queries).
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np


class DistilBertIntent:
    def __init__(self, model_dir: Path, device: str | None = None):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self.torch = torch
        self.device = device or ("cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu"))
        self.tok = AutoTokenizer.from_pretrained(model_dir)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_dir).to(self.device).eval()
        self.labels = [self.model.config.id2label[i] for i in range(self.model.config.num_labels)]
        self.max_length = json.loads((Path(model_dir) / "intent_meta.json").read_text()).get("max_length", 64)

    def predict_proba(self, texts: list[str], batch_size: int = 64) -> np.ndarray:
        out = []
        with self.torch.no_grad():
            for i in range(0, len(texts), batch_size):
                enc = self.tok(texts[i:i + batch_size], truncation=True, max_length=self.max_length, padding=True,
                               return_tensors="pt").to(self.device)
                out.append(self.torch.softmax(self.model(**enc).logits, dim=-1).cpu().numpy())
        return np.vstack(out) if out else np.zeros((0, len(self.labels)))

    def predict(self, texts: list[str]) -> list[tuple[str, float]]:
        p = self.predict_proba(texts)
        return [(self.labels[i], float(p[j, i])) for j, i in enumerate(p.argmax(1))]


def tfidf_baseline(seed: int = 42):
    """Word 1-2-grams + character 3-5-grams (robust to ids like NCT03036124 and spelling variants) -> logistic regression."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import FeatureUnion, Pipeline
    from sklearn.feature_extraction.text import TfidfVectorizer
    feats = FeatureUnion([("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, lowercase=True)),
                          ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True))])
    return Pipeline([("tfidf", feats), ("lr", LogisticRegression(max_iter=2000, C=4.0, random_state=seed))])


def time_per_query(fn, texts: list[str], repeats: int = 3) -> float:
    """Median milliseconds per single-query call (the way the app calls it)."""
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        for t in texts:
            fn([t])
        times.append((time.perf_counter() - t0) / max(1, len(texts)) * 1000)
    return float(np.median(times))
