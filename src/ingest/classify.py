"""Automatic document and section classification (brief 4A). TF-IDF + Logistic Regression.

1. Document type (registry / publication / regulatory_review): trained on chunks labelled with
   their document's known source type. A new upload is classified by averaging the class probabilities
   of its chunks. This is how the UI recognises what kind of document an examiner uploaded.

2. Section type (background / methods / population / efficacy_results / safety / discussion):
   WEAK labels come from section headings via keyword rules (e.g. a heading containing "adverse" ->
   safety). Registry sections get their type from the JSON structure. The classifier learns from the
   chunk TEXT, so it can label chunks whose heading says nothing ("Body", "8.3", "Front matter").
   Honest limitation: the weak labels contain noise, and the test labels are weak labels too, so the
   accuracy measures agreement with the heading rules, not with human judgement.

Evaluation never mixes chunks of one document between train and test: StratifiedGroupKFold
with groups = documents. Otherwise near-identical chunks of the same document would inflate accuracy.

Why TF-IDF + LR and not a transformer? A few thousand chunks with clear vocabulary differences
(registry row-text vs article prose vs FDA review language). A linear model is fast, explainable
(top-weighted words per class) and strong here; the fine-tuned transformer is used for query intent (P6).
"""
from __future__ import annotations

import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline

SECTION_RULES: list[tuple[str, str]] = [            # order matters: first match wins
    ("safety", r"adverse|safety|harm|tolerab|side effect"),
    ("efficacy_results", r"result|outcome measure|efficacy|end ?point|findings|effect of|subgroup"),
    ("population", r"baseline|eligib|participant|patient (characteristic|population|disposition)|demograph|"
                   r"enrol|inclusion|exclusion|study population|disposition"),
    ("methods", r"method|design|procedure|randomi|intervention|arms|protocol|statistic|analysis plan|dosing"),
    ("discussion", r"discussion|conclusion|limitation|interpretation|recommendation|benefit-risk|benefit risk"),
    ("background", r"introduction|background|summary|rationale|description|overview|condition"),
]
SECTION_TYPES = [name for name, _ in SECTION_RULES]


def weak_section_label(heading: str, kind_hint: str = "") -> str:
    if kind_hint:
        return kind_hint
    low = heading.lower()
    for name, pattern in SECTION_RULES:
        if re.search(pattern, low):
            return name
    return ""


_MASKS: list[tuple[re.Pattern, str]] | None = None


def _masks() -> list[tuple[re.Pattern, str]]:
    """Patterns for content words that would let the classifier take a shortcut.
    Found on the real corpus: the document-type model's top features for 'regulatory_review' were
    'farxiga' and 'dapagliflozin', because both FDA reviews happened to be about dapagliflozin. It had
    learned the DRUG, not the document style. Masking drug names, trial names and numbers forces it
    to learn from style and structure words instead."""
    global _MASKS
    if _MASKS is None:
        from src.ingest.entities import load_terms
        terms = load_terms()
        words = {w for group in ("drugs", "trials") for syns in terms[group].values() for w in syns}
        alternation = "|".join(sorted((re.escape(w) for w in words), key=len, reverse=True))
        _MASKS = [(re.compile(rf"(?i)(?<![\w-])(?:{alternation})(?![\w-])"), " xentityx "),
                  (re.compile(r"\bNCT\d{8}\b"), " xentityx "),
                  (re.compile(r"\d+(?:[.,]\d+)*"), " xnumx ")]
    return _MASKS


def mask_content(text: str) -> str:
    """Lower-case text with drug/trial names -> 'xentityx' and numbers -> 'xnumx' (module-level, so it can be pickled)."""
    for pattern, repl in _masks():
        text = pattern.sub(repl, text)
    return text.lower()


def make_model(seed: int) -> Pipeline:
    return Pipeline([
        ("tfidf", TfidfVectorizer(preprocessor=mask_content, ngram_range=(1, 2), min_df=2, max_df=0.9,
                                  sublinear_tf=True, max_features=50000)),
        ("lr", LogisticRegression(max_iter=3000, class_weight="balanced", random_state=seed)),
    ])


def grouped_cv(texts: list[str], labels: list[str], groups: list[str], n_splits: int, seed: int) -> dict:
    """Out-of-fold predictions with whole documents held out. Returns metrics + predictions.
    Classes with fewer than 2 documents cannot be evaluated this way (a held-out document would have no
    training example of its class); they are excluded from the evaluation and reported."""
    docs_per_class = {c: len({g for g, l in zip(groups, labels) if l == c}) for c in set(labels)}
    excluded = sorted(c for c, n in docs_per_class.items() if n < 2)
    keep = [i for i, l in enumerate(labels) if l not in excluded]
    texts_k = [texts[i] for i in keep]
    y = np.array([labels[i] for i in keep])
    groups_k = [groups[i] for i in keep]
    if len(set(y)) < 2:
        return {"n_splits": 0, "accuracy": float("nan"), "macro_f1": float("nan"), "excluded_classes": excluded,
                "report": "not enough documents per class for grouped cross-validation", "predictions": [None] * len(texts)}
    n_splits = max(2, min(n_splits, min(docs_per_class[c] for c in set(y))))
    oof = np.empty(len(texts_k), dtype=object)
    cv = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    for train_idx, test_idx in cv.split(texts_k, y, groups_k):
        if len(set(y[train_idx])) < 2:          # degenerate fold: predict the only class seen
            oof[test_idx] = y[train_idx][0]
            continue
        model = make_model(seed).fit([texts_k[i] for i in train_idx], y[train_idx])
        oof[test_idx] = model.predict([texts_k[i] for i in test_idx])
    predictions: list = [None] * len(texts)
    for j, i in enumerate(keep):
        predictions[i] = oof[j]
    return {"n_splits": n_splits, "accuracy": accuracy_score(y, oof), "macro_f1": f1_score(y, oof, average="macro"),
            "excluded_classes": excluded, "report": classification_report(y, oof, zero_division=0),
            "predictions": predictions}


def top_features(model: Pipeline, k: int = 8) -> dict[str, list[str]]:
    """Most indicative n-grams per class: shows WHAT the classifier learned (good for the viva)."""
    vocab = np.array(model.named_steps["tfidf"].get_feature_names_out())
    coefs = model.named_steps["lr"].coef_
    classes = model.named_steps["lr"].classes_
    if len(classes) == 2:
        return {classes[1]: list(vocab[np.argsort(coefs[0])[-k:]][::-1]), classes[0]: list(vocab[np.argsort(coefs[0])[:k]])}
    return {c: list(vocab[np.argsort(coefs[i])[-k:]][::-1]) for i, c in enumerate(classes)}
