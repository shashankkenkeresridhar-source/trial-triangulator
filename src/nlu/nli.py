"""Natural language inference (brief 4C task, used by the contradiction engine 4E).

Pretrained cross-encoder (cross-encoder/nli-deberta-v3-small, 22M-param DeBERTa-v3 trained on SNLI + MultiNLI):
given two sentences it returns P(contradiction), P(entailment), P(neutral). Used as a SECOND signal when two
text-extracted results differ and no rule explains why; numbers themselves are compared by rules, because NLI
models are known to be weak at numerical reasoning. Loaded lazily (only when such a pair occurs).
"""
from __future__ import annotations


class NLI:
    def __init__(self, model_name: str = "cross-encoder/nli-deberta-v3-small"):
        from sentence_transformers import CrossEncoder
        self.model = CrossEncoder(model_name)
        id2label = self.model.model.config.id2label
        self.idx = {v.lower(): int(k) for k, v in id2label.items()}

    def probs(self, premise: str, hypothesis: str) -> dict[str, float]:
        import numpy as np
        logits = np.asarray(self.model.predict([(premise[:1000], hypothesis[:1000])]))[0]
        e = np.exp(logits - logits.max())
        p = e / e.sum()
        return {lab: float(p[i]) for lab, i in self.idx.items()}

    def contradiction(self, a: str, b: str) -> float:
        """Symmetric: max over both directions."""
        return max(self.probs(a, b).get("contradiction", 0.0), self.probs(b, a).get("contradiction", 0.0))
