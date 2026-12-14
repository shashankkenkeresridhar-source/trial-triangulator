"""Evidence Frames: the structured "who / what / when / how much / where from" record of one result.

    trial | population + analysis set | intervention vs comparator | outcome (canonical id, primary/secondary)
          | timepoint | statistic type | value | CI low-high | p | unit | evidence text | source document/chunk

Two ways to get them:
  1. Registry (method="registry_structured"): read directly from the results JSON (`analyses` of each
     outcome measure). Highest trust: these are the numbers the sponsor submitted to the registry.
  2. Text (method="regex_sentence"): publications and FDA reviews. A sentence with an effect estimate
     ("HR 0.79; 95% CI 0.69-0.90") is turned into a frame. Outcome, population, analysis set and
     timepoint come from dictionary matches IN THE SAME SENTENCE (the outcome preferably from the text
     BEFORE the estimate; if the sentence names none, from the previous sentence, and the method then says
     so); the trial comes from the sentence, or else from the document if it belongs to exactly one
     trial. Anything not found stays empty.
     Missing slots are what the contradiction checker later treats as "cannot compare", never a guess.

P7 fixes (problems found while drafting the evaluation set, P5, and in the app, P4b):
  * effect direction: intervention = the non-placebo arm, comparator = placebo (the registry lists groups in
    arbitrary order, e.g. "Placebo vs 10 mg Empagliflozin");
  * statistic: a registry "Rate Ratio" whose method is "Win Ratio" is a win ratio (DELIVER KCCQ);
  * ci_level: the stated confidence level (EMPEROR: 95.04 / 95.03, alpha spending), not assumed 95;
  * scope: "overall" vs "subpopulation"/"subgroup" (DELIVER "for LVEF <60% Subpopulation"; text sentences about
    HFimpEF, tertiles, regions ...), so a subgroup estimate is never compared with the overall one as if equal;
  * text frames: the outcome is taken from the text between the previous estimate and this one (a sentence with
    three estimates for three outcomes no longer gives all three the first outcome), and the trial from the
    nearest trial named before the sentence when the chunk names several.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict

from src.ingest.entities import Entity, canonical_outcome, sentences

# Long names: any case. Abbreviations HR/OR/RR: capitals only, as whole words, so the word "or"
# in "death or HHF" is never read as an odds ratio.
STAT_NAMES = (r"(?P<stat>\b(?i:hazard ratio|odds ratio|relative risk|risk ratio|rate ratio|win ratio|"
              r"(?:adjusted |placebo-corrected )?mean difference)\b|\b(?:HR|OR|RR)\b)")
EFFECT_RE = re.compile(
    STAT_NAMES + r"[^0-9]{0,40}?(?P<val>-?\d+\.\d+)"                         # name ... value
    r"[^0-9]{0,25}?(?:(?P<pct>9[05])\s*%\s*(?i:CI|confidence interval|CrI))?"   # optional "95% CI"
    r"[^0-9-]{0,12}?(?P<lo>-?\d+\.\d+)\s*(?:-|to|,)\s*(?P<hi>-?\d+\.\d+)")
P_RE = re.compile(r"\b[Pp]\s*(?:value)?\s*(?P<op>[<=>≤])\s*(?P<p>0?\.\d+|1\.0|<0\.001)")
SUBGROUP_RE = re.compile(
    r"\b(?:in|among|for)\s+(?:the\s+)?(?:participants|patients|those|individuals|subjects|people|women|men)\s+"
    r"(?:who|with|without|aged|in|from|whose)\b[^,;()]{0,60}"
    r"|\bsub-?groups?\b|\bsub-?populations?\b|\btertiles?\b|\bquartiles?\b|\bHFimpEF\b"
    r"|\bLVEF\s*(?:of\s*)?[<>≤≥]|\b(?:Europe|Asia|North America|Latin America)\b|\baccording to\b[^,;()]{0,40}status",
    re.IGNORECASE)
PRIMARY_RE = re.compile(r"\bprimary (?:composite |efficacy )?(?:end ?-?points?|outcomes?)\b"
                        r"|\bthe composite end ?-?points?\b(?!\s+of)", re.IGNORECASE)   # P7g: FDA "the composite endpoint"
OVERALL_RE = re.compile(r"\b(?:in the (?:trial|study) overall|overall population|whole (?:trial )?population|full analysis set|all randomi[sz]ed)\b", re.IGNORECASE)
INTERACTION_RE = re.compile(r"\binteraction\b", re.IGNORECASE)   # a P for interaction = a subgroup comparison
SENSITIVITY_RE = re.compile(r"sensitivity analys|worst\W{0,3}case|per[- ]protocol analys|on[- ]treatment analys|"
                            r"excluded from the primary (?:composite )?end ?point", re.IGNORECASE)
PRIMARY_PLACEHOLDER = "primary_endpoint"   # resolved to the trial's registry primary outcome in the pipeline
BULLET_RE = re.compile(r"^\s*[xo\u2022\u25aa-]\s+[A-Z]")   # PDF bullets come out as "x " / "o " before a capital


def _is_fragment(sent: str) -> bool:
    """A sentence cut in the middle: starts lower-case, and is not a bullet ("x A worst case scenario ...")."""
    return sent.lstrip()[:1].islower() and not BULLET_RE.match(sent)


# P7g: prognostic / association estimates compare PATIENTS with each other (top vs bottom fifth of NT-proBNP, a doubling
# of ET-1, HFimpEF vs EF>40% "(REF)"), not drug vs placebo. In a sentence without a study drug they are not treatment effects.
ASSOC_RE = re.compile(r"\bassociated with\b|\bdoubling\b|\bper (?:1[- ]?)?(?:SD|unit|log)\b|\brisk gradient\b|"
                      r"\b(?:top|bottom|highest|lowest) (?:fifth|quintile|quartile|tertile|third)\b|\bas compared to those\b|"
                      r"\(REF\)|\bindependent(?:ly)? predict", re.IGNORECASE)
TOTAL_EVENTS_RE = re.compile(r"\brecurrent\b|\btotal (?:number of )?(?:\w+ ){0,3}events?\b|first and recurrent", re.IGNORECASE)
# P8b: PDF text keeps its line breaks ("the composite\nendpoint"), so a literal space in these patterns missed real
# sentences. Every space in them now matches any whitespace run.
def _ws(rx: re.Pattern) -> re.Pattern:
    return re.compile(rx.pattern.replace(" ?", r"\s*").replace(" ", r"\s+"), rx.flags)   # "end ?point" stays optional


SUBGROUP_RE, PRIMARY_RE, OVERALL_RE, SENSITIVITY_RE, ASSOC_RE, TOTAL_EVENTS_RE = map(
    _ws, (SUBGROUP_RE, PRIMARY_RE, OVERALL_RE, SENSITIVITY_RE, ASSOC_RE, TOTAL_EVENTS_RE))
TIME_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s*(weeks?|months?|days?|years?)\b", re.IGNORECASE)
STAT_CANON = {"hazard ratio": "hazard_ratio", "hr": "hazard_ratio", "odds ratio": "odds_ratio", "or": "odds_ratio",
              "relative risk": "relative_risk", "risk ratio": "relative_risk", "rr": "relative_risk",
              "rate ratio": "rate_ratio", "win ratio": "win_ratio", "mean difference": "mean_difference"}


@dataclass
class Frame:
    trial_id: str = ""
    source_type: str = ""
    doc_id: str = ""
    chunk_id: int | None = None
    population: str = ""
    analysis_set: str = ""
    intervention: str = ""
    comparator: str = ""
    outcome: str = ""
    outcome_canonical: str = ""
    outcome_type: str = ""
    timepoint: str = ""
    statistic_type: str = ""
    value: float | None = None
    ci_low: float | None = None
    ci_high: float | None = None
    p_value: str = ""
    unit: str = ""
    evidence: str = ""
    method: str = ""
    ci_level: float | None = None      # P7
    scope: str = "overall"             # P7: overall | subpopulation | subgroup

    def row(self) -> dict:
        return asdict(self)


def _float(x) -> float | None:
    try:
        return float(str(x).replace(",", ""))
    except (TypeError, ValueError):
        return None


def _canon_stat(param_type: str) -> str:
    low = (param_type or "").lower()
    for key, canon in STAT_CANON.items():
        if len(key) > 2 and key in low:
            return canon
    return re.sub(r"[^a-z]+", "_", low).strip("_")


def registry_frames(data: dict, doc_id: str, tagger, outcome_text_fn) -> list[Frame]:
    """One frame per statistical analysis in the registry results (+ outcome canonicalised by the tagger)."""
    from src.ingest.loaders import _dig  # local import: avoids a cycle at module load

    nct = _dig(data, "protocolSection", "identificationModule", "nctId", default="")
    frames = []
    for om in _dig(data, "resultsSection", "outcomeMeasuresModule", "outcomeMeasures", default=[]) or []:
        groups = {g.get("id"): g.get("title", "") for g in om.get("groups", []) or []}
        outcome_canon, _ = canonical_outcome(om.get("title", ""), tagger)
        pop_ents = tagger.tag(om.get("populationDescription", "") or "")
        evidence = outcome_text_fn(om)
        scope_text = f"{om.get('title', '')} {om.get('populationDescription', '') or ''}"
        scope = "subpopulation" if re.search(r"sub-?population|subgroup|\bLVEF\s*[<>≤≥]", scope_text, re.IGNORECASE) else "overall"
        for an in om.get("analyses", []) or []:
            arms = [groups.get(g, g) for g in an.get("groupIds", []) or []]
            placebo = [a for a in arms if "placebo" in a.lower()]
            active = [a for a in arms if "placebo" not in a.lower()]
            stat = _canon_stat(an.get("paramType", ""))
            if "win ratio" in (an.get("statisticalMethod") or "").lower():
                stat = "win_ratio"          # DELIVER KCCQ: paramType "Rate Ratio", method "Win Ratio"
            frames.append(Frame(
                trial_id=nct, source_type="registry", doc_id=doc_id,
                population=next((e.canonical for e in pop_ents if e.label == "POPULATION"), ""),
                analysis_set=next((e.canonical for e in pop_ents if e.label == "ANALYSIS_SET"), "")
                             or (om.get("populationDescription", "") or "")[:200],
                intervention=" / ".join(active) if placebo else (arms[0] if arms else ""),
                comparator=" / ".join(placebo) if placebo else " / ".join(arms[1:]),
                outcome=om.get("title", ""), outcome_canonical=outcome_canon,
                outcome_type=(om.get("type") or "").lower(), timepoint=om.get("timeFrame", ""),
                statistic_type=stat, value=_float(an.get("paramValue")), ci_level=_float(an.get("ciPctValue")),
                scope=scope,
                ci_low=_float(an.get("ciLowerLimit")), ci_high=_float(an.get("ciUpperLimit")),
                p_value=str(an.get("pValue", "") or ""), unit=om.get("unitOfMeasure", ""),
                evidence=evidence[:2000], method="registry_structured"))
    return frames


def text_frames(text: str, entities: list[Entity], doc_id: str, source_type: str,
                doc_trials: list[str], tagger=None) -> list[Frame]:
    """Regex frames from one chunk. `entities` are the dictionary entities of the same chunk."""
    frames = []
    spans = sentences(text)
    trial_mentions = sorted((e.start, e.canonical) for e in entities if e.label == "TRIAL")
    for idx, (s_start, s_end) in enumerate(spans):
        sent = text[s_start:s_end]
        prev_end = 0
        if idx == 0 and s_start == 0 and _is_fragment(sent):
            continue   # P7f: cut-off sentence at a chunk start (overlap): the full sentence is in the previous chunk
        sub = SUBGROUP_RE.search(sent)
        for m in EFFECT_RE.finditer(sent):
            lo, hi, val = _float(m.group("lo")), _float(m.group("hi")), _float(m.group("val"))
            if lo is None or hi is None or val is None or not (lo <= val <= hi):
                continue        # not a point estimate with its interval -> skip (avoids false frames)
            ents = [e for e in entities if s_start <= e.start < s_end]
            if ASSOC_RE.search(sent) and not any(e.label == "DRUG" and e.canonical != "placebo" for e in ents):
                continue    # P7g: an association between patient characteristics and risk, not a drug effect

            def first(label: str) -> str:
                return next((e.canonical for e in ents if e.label == label), "")

            chunk_trials = {e.canonical for e in entities if e.label == "TRIAL"}
            nearest = [c for pos, c in trial_mentions if pos < s_start + m.start()]
            trial = (first("TRIAL")
                     or (next(iter(chunk_trials)) if len(chunk_trials) == 1 else "")   # the one trial this chunk names
                     or (doc_trials[0] if len(doc_trials) == 1 else "")              # the one trial this document is about
                     or (nearest[-1] if nearest else ""))                            # P7: nearest trial named before
            # the outcome is named BEFORE its estimate, after the previous estimate (P7):
            # "reduced the primary composite (HR 0.74 ...), first worsening HF event (HR 0.60 ...) and CV death (HR 0.62 ...)"
            outcome_canon, outcome_text = canonical_outcome(sent[prev_end:m.start()], tagger) if tagger else ("", "")
            if not outcome_canon and tagger:
                outcome_canon, outcome_text = canonical_outcome(sent[:m.start()], tagger)
            if not outcome_canon and tagger:
                outcome_canon, outcome_text = canonical_outcome(sent, tagger)
            method = "regex_sentence"
            # P7d: "sensitivity analyses for the primary endpoint ...: Deaths adjudicated as undetermined were excluded
            # (HR 0.72 ...)" and "a subgroup analysis of the primary composite endpoint by NYHA class (HR 0.90 ...)":
            # the nearest outcome WORD is "death", but the estimate is for the trial's PRIMARY endpoint.
            seg_before = sent[prev_end:m.start()]
            if prev_end == 0 and idx > 0 and _is_fragment(sent) and tagger:   # P7e: a fragment
                joined = text[spans[idx - 1][0]:spans[idx - 1][1]] + " " + sent[:m.start()]
                jc = canonical_outcome(joined, tagger)[0]
                if jc and (PRIMARY_RE.search(joined) or jc != outcome_canon):
                    outcome_canon, outcome_text, method = (PRIMARY_PLACEHOLDER if PRIMARY_RE.search(joined) else jc), joined[-200:], "regex_sentence+fragment_join"
            if PRIMARY_RE.search(seg_before) or (not canonical_outcome(seg_before, tagger)[0] if tagger else True) \
                    and PRIMARY_RE.search(sent[:m.start()]):
                outcome_canon, outcome_text, method = PRIMARY_PLACEHOLDER, PRIMARY_RE.search(sent[:m.start()]).group(0), "regex_sentence+primary_endpoint"
            if not outcome_canon and tagger and idx > 0:
                # "The primary endpoint was CV death or HHF. In the per-protocol analysis the HR was 0.78 (...)"
                prev = text[spans[idx - 1][0]:spans[idx - 1][1]]
                outcome_canon, outcome_text = canonical_outcome(prev, tagger)
                if outcome_canon:
                    method = "regex_sentence+previous_sentence_outcome"
            # P7c: "...hospitalizations for HF (first and recurrent) events and CV death ... (Rate Ratio 0.75 ...)": the
            # words right before the number say "CV death", but the estimate counts ALL events. A rate ratio, or a
            # sentence about recurrent/total events, with an HF/CV-death outcome -> the total-events outcome.
            stat_now = _canon_stat(m.group("stat")) if len(m.group("stat")) > 2 else STAT_CANON[m.group("stat").lower()]
            if outcome_canon in ("cv_death", "hhf", "worsening_hf", "cv_death_or_hhf", "cv_death_or_worsening_hf") and \
                    (TOTAL_EVENTS_RE.search(sent) and (stat_now == "rate_ratio" or TOTAL_EVENTS_RE.search(sent[prev_end:m.start()]))):
                outcome_canon = "total_hhf_and_cv_death" if re.search(r"\b(?:CV|cardiovascular) death\b", sent, re.I) else "total_hhf"
                method += "+total_events_rule"
            # P7e: scope per ESTIMATE, not per sentence. "primary end point (HR 0.74 [0.65-0.85] in the trial overall) was
            # consistent in patients with (HR 0.74 [0.58-0.92]) and without (HR 0.81 ...) iron deficiency (interaction P=0.59)"
            # has one overall and two subgroup estimates; the whole-sentence rule called all three "subgroup".
            # P7f: a subgroup phrase anywhere BEFORE the estimate in the same sentence applies to it ("In participants
            # with HFimpEF, dapagliflozin reduced the primary (HR 0.74 ...), first worsening HF (HR 0.84 ...), CV death
            # (HR 0.62 ...) and total events (RR 0.68 ...)": all four are HFimpEF). After the estimate, only a phrase that
            # follows it directly ("HR 0.83 (...) for patients with LVEF <60%") counts.
            before = list(SUBGROUP_RE.finditer(sent[:m.start()]))
            after = SUBGROUP_RE.match(sent, m.end() + len(sent[m.end():]) - len(sent[m.end():].lstrip(" ,;)]")))
            sub = before[-1] if before else (after if after and after.start() - m.end() <= 6 else None)
            if OVERALL_RE.search(sent[m.start():m.end() + 40]):
                scope_here, sub = "overall", None
            elif sub:
                scope_here = "subgroup"
            elif INTERACTION_RE.search(sent):
                scope_here = "subgroup"
            elif SENSITIVITY_RE.search(sent):
                scope_here = "sensitivity"
            else:
                scope_here = "overall"
            p = P_RE.search(sent[m.end():m.end() + 60])
            t = TIME_RE.search(sent)
            frames.append(Frame(
                trial_id=trial, source_type=source_type, doc_id=doc_id, population=first("POPULATION"),
                analysis_set=first("ANALYSIS_SET"),
                intervention=next((e.canonical for e in ents if e.label == "DRUG" and e.canonical != "placebo"), ""),
                comparator="placebo" if any(e.canonical == "placebo" for e in ents) else "",
                outcome=outcome_text, outcome_canonical=outcome_canon,
                timepoint=t.group(0) if t else "", statistic_type=_canon_stat(m.group("stat")) if len(m.group("stat")) > 2 else STAT_CANON[m.group("stat").lower()],
                value=val, ci_low=lo, ci_high=hi, p_value=(p.group("op") + p.group("p")) if p else "",
                evidence=sent.strip()[:1000], method=method,
                ci_level=_float(m.group("pct")) if m.group("pct") else None,
                scope=scope_here))
            if sub and not frames[-1].population:
                frames[-1].population = sub.group(0).strip()[:80]
            prev_end = m.end()
    return frames
