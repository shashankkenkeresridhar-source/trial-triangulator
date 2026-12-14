"""Verification of generated answers (brief 4F).

The brief says a prompt asking the LLM whether its answer is correct is not enough. This verifier does not ask the
generator anything. It splits the answer into sentences (claims) and checks each claim against the TEXT of the
sources it cites, with four independent checks:

  citation  the claim cites at least one source id that exists ([S1] ... [Sn]). A claim with facts but no citation
            is unsupported.
  numbers   every number in the claim occurs in one of the cited source texts (numeric comparison: 0.8 == 0.80).
            Numbers are where small models hallucinate most, and NLI models are weak at them, so this is a rule.
  entities  every trial named in the claim (name, NCT id or sponsor study number) belongs to a cited source
            (the document's trials, or the trial named in the source text). Catches "DELIVER" written for DAPA-HF.
  nli       cross-encoder NLI (cross-encoder/nli-deberta-v3-small): P(contradiction | source, claim) >= 0.5 marks
            the claim unsupported. Catches wording that reverses the source ("increased" for "reduced").

A claim saying that something is NOT in the sources ("not found", "do not contain") is an ABSENCE claim: it is
accepted only if the investigation's missing-information check also found that gap, or if the whole answer abstains.

Answer-level decision (verify_answer):
  - unsupported claims are removed from the shown answer and listed with their reasons;
  - if no supported factual claim is left, or an asked trial/outcome has no evidence, the caller retrieves again with
    a larger k (backend.answer, up to `max_retries`);
  - if nothing supported is found after that, the system ABSTAINS: it says the corpus does not answer the question.
Thresholds (NLI 0.5) were fixed before the evaluation and are not tuned on the evaluation set.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

CITE_RE = re.compile(r"\[(S\d+)\]")
NUM_RE = re.compile(r"(?<![A-Za-z\d.])[-−]?\d+(?:[.,]\d+)?(?![\dA-Za-z])")   # not "6MWD", "NT-proBNP"
ABSENCE_RE = re.compile(r"\b(?:do(?:es)? not contain|not (?:found|reported|available|in the (?:sources|corpus|evidence))|"
                        r"no (?:extracted )?(?:result|information|data|evidence)|cannot be answered|not answer)\b", re.IGNORECASE)
NLI_THRESHOLD = 0.5
SENT_SPLIT = re.compile(r"(?<=[.;|])\s+|\s{2,}")


def best_premise(source_text: str, claim: str, max_chars: int = 500) -> str:
    """P8b: NLI models are trained on SENTENCE pairs; a 600-character registry window as premise produced many false
    'contradictions'. The premise is now the source sentence that shares most numbers and words with the claim,
    plus the next sentence."""
    sents = [x.strip() for x in SENT_SPLIT.split(" ".join(source_text.split())) if x.strip()]
    if not sents:
        return source_text[:max_chars]
    cn = set(_numbers(claim))
    cw = {w.lower() for w in re.findall(r"[A-Za-z]{4,}", claim)}

    def score(x):
        return 3 * len(cn & set(_numbers(x))) + len(cw & {w.lower() for w in re.findall(r"[A-Za-z]{4,}", x)})
    i = max(range(len(sents)), key=lambda k: score(sents[k]))
    return " ".join(sents[i:i + 2])[:max_chars]


@dataclass
class ClaimCheck:
    text: str
    cited: list[str]
    kind: str                                  # factual | absence | connective
    checks: dict = field(default_factory=dict)  # check -> True / False / None (not applicable)
    reasons: list[str] = field(default_factory=list)

    @property
    def supported(self) -> bool:
        return all(v is not False for v in self.checks.values())


def split_claims(answer: str) -> list[str]:
    """Sentences of the answer; citation tags that follow a full stop stay with the sentence before them."""
    text = " ".join(answer.split())
    pieces = re.split(r"(?<=[.!?])\s+(?=[A-Z\[•*-])", text)
    out: list[str] = []
    for p in pieces:
        m = re.match(r"((?:\[S\d+\]\s*)+)(.*)", p)
        if m and out:                      # "... 0.86). [S1] Next sentence" -> "[S1]" belongs to the previous one
            out[-1] += " " + m.group(1).strip()
            p = m.group(2)
        p = p.lstrip("-•* ").strip()
        if not p:
            continue
        if out and len(p) < 12:
            out[-1] += " " + p
        else:
            out.append(p)
    return out


def _numbers(text: str) -> list[float]:
    out = []
    for m in NUM_RE.finditer(text):
        s = m.group(0).replace("−", "-").replace(",", ".")
        try:
            out.append(float(s))
        except ValueError:
            pass
    return out


def _claim_numbers(claim: str, trial_tokens: list[str]) -> list[float]:
    """Numbers that state facts: without citation ids, NCT ids, sponsor study numbers and trial-name digits."""
    c = CITE_RE.sub(" ", claim)
    c = re.sub(r"NCT\d{8}", " ", c)
    for t in trial_tokens:
        c = c.replace(t, " ")
    c = re.sub(r"\b(?:95|90|99)(?:\.\d+)?\s?%\s?(?:CI|confidence)", " ", c, flags=re.I)   # CI level wording
    return _numbers(c)


def _num_in(v: float, pool: list[float]) -> bool:
    return any(abs(v - x) <= 1e-9 or (abs(v) < 100 and abs(v - x) < 0.0051 and round(v, 2) == round(x, 2)) for x in pool)


class Verifier:
    def __init__(self, tagger=None, nli=None, checks: tuple[str, ...] = ("citation", "numbers", "entities", "nli"),
                 nli_mode: str = "gate"):
        self.tagger, self.nli, self.enabled, self.nli_mode = tagger, nli, set(checks), nli_mode

    def _trials_in(self, text: str) -> tuple[set[str], list[str]]:
        if not self.tagger:
            return set(re.findall(r"NCT\d{8}", text)), []
        ents = [e for e in self.tagger.tag(text) if e.label == "TRIAL"]
        return {e.canonical for e in ents}, [e.text for e in ents]

    def check_claim(self, claim: str, sources: dict, missing_text: str = "", abstaining: bool = False) -> ClaimCheck:
        cited = [c for c in CITE_RE.findall(claim)]
        trials, trial_tokens = self._trials_in(CITE_RE.sub(" ", claim))
        nums = _claim_numbers(claim, trial_tokens)
        if ABSENCE_RE.search(claim):
            cc = ClaimCheck(claim, cited, "absence")
            if trials:
                ok = abstaining or any(t in missing_text or t in missing_text.replace(" ", "") for t in trials) or \
                    any(tok.lower() in missing_text.lower() for tok in trial_tokens)
            else:
                ok = abstaining or bool(missing_text)
            cc.checks["absence"] = ok
            if not ok:
                cc.reasons.append("says information is missing, but the missing-information check found no such gap")
            return cc
        if not nums and not trials:
            words = re.findall(r"[A-Za-z]{2,}", CITE_RE.sub(" ", claim))
            if len(words) < 6:                    # "Yes.", "In summary:" -> nothing to check
                return ClaimCheck(claim, cited, "connective", {"citation": None})
            # P8c: a qualitative statement ("Yes, the drug helped people whose heart still pumps normally") passed
            # unchecked before. It must now cite a source; its wording is only checked by NLI (advisory, see eval).
            cc = ClaimCheck(claim, cited, "qualitative")
            valid = [sources[c] for c in cited if c in sources]
            if "citation" in self.enabled:
                cc.checks["citation"] = bool(valid)
                if not valid:
                    cc.reasons.append("qualitative statement without a valid citation")
            if "nli" in self.enabled and self.nli is not None and valid:
                hyp = CITE_RE.sub("", claim).strip()
                score = max(self.nli.probs(best_premise(s.text, hyp), hyp).get("contradiction", 0.0) for s in valid)
                if self.nli_mode == "gate":
                    cc.checks["nli"] = score < NLI_THRESHOLD
                if score >= NLI_THRESHOLD:
                    cc.reasons.append(f"NLI{' warning' if self.nli_mode != 'gate' else ''}: the cited source may "
                                      f"contradict the claim (p={score:.2f})")
            return cc
        cc = ClaimCheck(claim, cited, "factual")
        valid = [sources[c] for c in cited if c in sources]
        if "citation" in self.enabled:
            cc.checks["citation"] = bool(valid)
            if not valid:
                cc.reasons.append("no valid citation" if not cited else f"cites unknown source(s) {cited}")
        # numbers and entities are checked against the cited sources; with the citation check off (ablation) the
        # claim is checked against ALL sources, i.e. "is it anywhere in the evidence"
        pool_sources = valid if valid else (list(sources.values()) if "citation" not in self.enabled else [])
        if "numbers" in self.enabled and nums:
            pool = [x for s in pool_sources for x in _numbers(s.heading + " " + s.text)]   # heading: "Week 12", "Day 30"
            bad = [v for v in nums if not _num_in(v, pool)]
            cc.checks["numbers"] = not bad
            if bad:
                cc.reasons.append("number(s) not in the cited source: " + ", ".join(f"{b:g}" for b in bad))
        if "entities" in self.enabled and trials:
            have = set()
            for s in pool_sources:
                have |= set(s.trial_ids) | self._trials_in(s.text)[0]
            bad_t = sorted(trials - have)
            cc.checks["entities"] = not bad_t
            if bad_t:
                cc.reasons.append("trial not in the cited source: " + ", ".join(bad_t))
        if "nli" in self.enabled and self.nli is not None and pool_sources:
            hyp = CITE_RE.sub("", claim).strip()
            score = max(self.nli.probs(best_premise(s.text, hyp), hyp).get("contradiction", 0.0) for s in pool_sources)
            if self.nli_mode == "gate":
                cc.checks["nli"] = score < NLI_THRESHOLD
            if score >= NLI_THRESHOLD:
                cc.reasons.append(f"NLI{' warning' if self.nli_mode != 'gate' else ''}: the cited source may contradict "
                                  f"the claim (p={score:.2f})")
        return cc

    def verify_answer(self, answer: str, sources: list, missing: list[str]) -> dict:
        srcs = {s.sid: s for s in sources}
        missing_text = " ".join(missing)
        claims = split_claims(answer)
        abstaining = len(claims) <= 2 and any(ABSENCE_RE.search(c) for c in claims) and not any(
            CITE_RE.search(c) for c in claims)
        checked = [self.check_claim(c, srcs, missing_text, abstaining) for c in claims]
        factual = [c for c in checked if c.kind in ("factual", "qualitative")]
        supported = [c for c in factual if c.supported]
        return {"claims": checked, "n_factual": len(factual), "n_supported": len(supported),
                "n_unsupported": sum(1 for c in checked if not c.supported),
                "support_rate": (len(supported) / len(factual)) if factual else None,
                "shown_answer": " ".join(c.text for c in checked if c.supported),
                "abstains": abstaining}


def claim_rows(result: dict) -> list[dict]:
    return [{"claim": c.text, "type": c.kind, "supported": "yes" if c.supported else "NO",
             "checks": ", ".join(f"{k}:{'ok' if v else 'fail'}" for k, v in c.checks.items() if v is not None) or "–",
             "why not": "; ".join(c.reasons)} for c in result["claims"]]
