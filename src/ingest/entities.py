"""Named entity recognition and relation extraction (brief 4A).

Two complementary methods:
  1. Dictionary matching (configs/domain_terms.yaml + sponsor study numbers read from the registry):
     TRIAL, DRUG, OUTCOME, POPULATION, ANALYSIS_SET. Each match gets a `canonical` id, e.g.
     "CV death or HHF" -> cv_death_or_hhf. This canonical id is what makes terminology differences
     comparable later (4E) and drives graph retrieval (4B).
  2. spaCy en_core_web_sm (statistical NER) for generic types: DATE, PERCENT, ORG, GPE.
     PERSON entities are deliberately NOT stored (privacy). spaCy alone is weak on clinical numbers
     (it tagged the patient count "4744" as a DATE in our environment check), so statistics are
     found with a dedicated regular expression instead.
  3. STATISTIC: effect estimates like "hazard ratio, 0.75; 95% CI, 0.65 to 0.86" (regex, see frames.py).

Relations (subject, predicate, object), each with the chunk it came from:
  structured (registry): drug -tested_in-> trial, trial -compared_with-> comparator,
                         trial -has_primary_outcome / has_secondary_outcome-> outcome,
                         trial -sponsored_by-> sponsor, trial -enrolled-> population
  provenance (manifest): trial -reported_in-> publication, trial -reviewed_in-> FDA review
  textual (sentences):   trial -reports_effect_on-> outcome (a trial, an outcome and an effect estimate
                         in the same sentence), trial -mentions_drug-> drug
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

from src.utils.config import REPO_ROOT

SPACY_KEEP = {"DATE", "PERCENT"}   # PERSON excluded (privacy). ORG and GPE dropped: on this corpus the small model
                                    # tagged "KCCQ", "CI", "LVEF >" as ORG and "hf", "kansas city" (from the KCCQ
                                    # questionnaire name), "abbott" as GPE: noise (see P2 report).
DATE_LIKE = re.compile(r"[A-Za-z]|\d{4}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4}")   # "5988" alone is not a date
# Composite outcomes are often written with extra words ("cardiovascular death or ADJUDICATED hospitalisation
# for heart failure"), which breaks exact dictionary matching. If both components occur, joined by "or",
# the text describes the composite.
COMPOSITES = [({"cv_death", "total_hhf"}, "total_hhf_and_cv_death"),                 # recurrent/total events + CV death
              # (P7: checked FIRST; "CV Death or Recurrent Heart Failure Event (Hospitalization ... or Urgent Visit)"
              #  also contains hhf + worsening_hf words, and was mis-mapped to the time-to-first-event composite)
              ({"cv_death", "hhf", "worsening_hf"}, "cv_death_or_worsening_hf"),   # DAPA-HF: CV death, HHF or urgent HF visit
              ({"cv_death", "worsening_hf"}, "cv_death_or_worsening_hf"),
              ({"cv_death", "hhf"}, "cv_death_or_hhf")]
OUTCOME_PRIORITY = ["cv_death_or_hhf", "cv_death_or_worsening_hf", "total_hhf_and_cv_death", "total_hhf", "clinical_benefit",
                    "kccq_tss", "kccq_pls", "kccq_css", "kccq_oss", "kccq",
                    "six_min_walk", "nt_probnp", "egfr", "physical_activity", "stroke", "serious_adverse_events", "all_cause_death", "worsening_hf", "hhf", "cv_death"]


@dataclass
class Entity:
    label: str
    text: str
    canonical: str
    start: int      # offset inside the chunk text
    end: int
    method: str


@lru_cache(maxsize=1)
def load_terms(path: str = "configs/domain_terms.yaml") -> dict:
    return yaml.safe_load((REPO_ROOT / path).read_text(encoding="utf-8"))


def _pattern(term: str) -> re.Pattern:
    """Short or all-caps terms: case-sensitive (HHF, ITT, KCCQ, DELIVER). Others: case-insensitive."""
    escaped = re.escape(term).replace(r"\ ", r"\s+")
    case_sensitive = len(term) <= 5 or term.upper() == term
    return re.compile(rf"(?<![\w-]){escaped}(?![\w-])", 0 if case_sensitive else re.IGNORECASE)


class DictionaryTagger:
    LABELS = {"trials": "TRIAL", "drugs": "DRUG", "outcomes": "OUTCOME", "populations": "POPULATION",
              "analysis_sets": "ANALYSIS_SET"}

    def __init__(self, extra_trial_terms: dict[str, list[str]] | None = None):
        terms = load_terms()
        self.patterns: list[tuple[str, str, str, re.Pattern]] = []
        for group, label in self.LABELS.items():
            entries = {k: list(v) for k, v in (terms.get(group) or {}).items()}
            if group == "trials" and extra_trial_terms:
                for nct, extra in extra_trial_terms.items():
                    entries.setdefault(nct, []).extend(t for t in extra if t)
            if group == "trials":
                for nct in list(entries):
                    entries[nct].append(nct)
            for canonical, synonyms in entries.items():
                for syn in sorted(set(synonyms), key=len, reverse=True):     # longest first
                    self.patterns.append((label, canonical, syn, _pattern(syn)))
        self.nct_re = re.compile(r"\bNCT\d{8}\b")

    def tag(self, text: str) -> list[Entity]:
        found: list[Entity] = []
        taken: list[tuple[int, int]] = []
        for label, canonical, _, pat in self.patterns:
            for m in pat.finditer(text):
                if any(m.start() < e and m.end() > s for s, e in taken):
                    continue            # overlapping a longer match already taken
                found.append(Entity(label, m.group(0), canonical, m.start(), m.end(), "dictionary"))
                taken.append((m.start(), m.end()))
        for m in self.nct_re.finditer(text):
            if not any(m.start() < e and m.end() > s for s, e in taken):
                found.append(Entity("TRIAL", m.group(0), m.group(0), m.start(), m.end(), "regex"))
        return sorted(found, key=lambda e: e.start)


class SpacyTagger:
    def __init__(self, model: str = "en_core_web_sm"):
        import spacy

        self.nlp = spacy.load(model, disable=["parser", "lemmatizer", "attribute_ruler", "tagger"])
        self.nlp.max_length = 3_000_000

    def tag_many(self, texts: list[str]) -> list[list[Entity]]:
        out = []
        for doc in self.nlp.pipe(texts, batch_size=64):
            out.append([Entity(e.label_, e.text, e.text.lower(), e.start_char, e.end_char, "spacy")
                        for e in doc.ents if e.label_ in SPACY_KEEP
                        and (e.label_ != "DATE" or DATE_LIKE.search(e.text))])
        return out


def canonical_outcome(text: str, tagger: "DictionaryTagger") -> tuple[str, str]:
    """(canonical outcome id, matched text) for a phrase such as a registry outcome title or the part of a
    sentence before an effect estimate. Composite rules first, then a fixed priority (specific before generic)."""
    # Registry titles break phrase matching in two ways (both found on the real corpus):
    #   "Cardiovascular (CV) Death"                          -> a bracketed abbreviation inside the phrase
    #   "Kansas-City Cardiomyopathy Questionnaire-Physical"  -> words glued together with hyphens
    # So three versions of the text are matched and their outcome entities are combined.
    variants = [text,
                re.sub(r"\s*\([A-Za-z]{1,8}\)", "", text),          # drop "(CV)", "(HF)"; keep "(KCCQ-PLS)"
                re.sub(r"(?<=[A-Za-z])-(?=[A-Za-z])", " ", text)]      # "Questionnaire-Physical" -> "Questionnaire Physical"
    ents = [e for v in variants for e in tagger.tag(v) if e.label == "OUTCOME"]
    found = {e.canonical for e in ents}
    # P7: "(First and Recurrent)", "Recurrent Heart Failure Event", "total ... events" count ALL events, not the first
    # one: a different estimand (rate ratio of event counts) from time-to-first-event (hazard ratio). Without this
    # rule they were mapped to the first-event outcomes and would be compared with them.
    if found & {"hhf", "worsening_hf"} and re.search(r"\brecurrent\b|\btotal (number of )?(hf|heart failure|events)",
                                                     text, re.IGNORECASE):
        found = (found - {"hhf", "worsening_hf"}) | {"total_hhf"}
    for parts, composite in COMPOSITES:
        if parts <= found and re.search(r"\bor\b|\band\b|,|composite", text, re.IGNORECASE):
            return composite, text.strip()[:200]
    for canon in OUTCOME_PRIORITY:
        if canon in found:
            return canon, next((e.text for e in ents if e.canonical == canon), text.strip()[:200])
    return (ents[0].canonical, ents[0].text) if ents else ("", "")


def sentences(text: str) -> list[tuple[int, int]]:
    """Cheap sentence splitter returning (start, end) spans. Avoids running a parser over 1,000+ pages.
    Boundaries: '. ' + capital letter, a blank line, or a line break after . : ; | (row-text lines).
    A single line break inside a sentence is PDF layout, not a boundary."""
    boundary = re.compile(r"(?<=[.!?])\s+(?=[A-Z(\[])|\n\s*\n|(?<=[.:;|])\n")
    spans, start = [], 0
    for m in boundary.finditer(text):
        if m.start() > start:
            spans.append((start, m.start()))
        start = m.end()
    if start < len(text):
        spans.append((start, len(text)))
    return spans
