"""Temporal query understanding (brief 4B: support temporal queries).

Two different kinds of "time" appear in clinical-trial questions, and they need different handling:
  1. Calendar time of the EVIDENCE: "what was known before 2022", "results published after 2021",
     "as of 2020" -> a filter on the document date (registry results-posting date, publication year).
  2. Time WITHIN the trial: "at 12 weeks", "week 12", "after 90 days", "at 8 months", "final analysis",
     "interim" -> a timepoint the chunk must mention -> a boost for chunks that mention the same timepoint
     (any spelling: "12 weeks", "week 12", "12-week").
Mixing them up is a classic error (a 2021 paper reporting 12-week results), which is why they are parsed
separately and shown separately in the UI.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

UNIT = {"week": "weeks", "weeks": "weeks", "wk": "weeks", "wks": "weeks", "day": "days", "days": "days",
        "month": "months", "months": "months", "mo": "months", "year": "years", "years": "years", "yr": "years"}
NUM_UNIT = re.compile(r"\b(\d+(?:\.\d+)?)[\s-]*(weeks?|wks?|wk|days?|months?|mo|years?|yrs?)\b", re.I)
UNIT_NUM = re.compile(r"\b(week|day|month|year)\s+(\d+(?:\.\d+)?)\b", re.I)
BEFORE = re.compile(r"\b(?:before|prior to|until|by|as of|up to)\s+((?:19|20)\d{2})\b", re.I)
AFTER = re.compile(r"\b(?:after|since|from)\s+((?:19|20)\d{2})\b", re.I)
IN_YEAR = re.compile(r"\b(?:in|during)\s+((?:19|20)\d{2})\b", re.I)
PHASE = re.compile(r"\b(interim|final|end of (?:the )?(?:study|trial)|baseline|long-term|follow-up)\b", re.I)


@dataclass
class TemporalInfo:
    date_from: str | None = None          # inclusive, "YYYY-MM-DD"
    date_to: str | None = None
    timepoints: list[tuple[float, str]] = field(default_factory=list)   # (12.0, "weeks")
    phases: list[str] = field(default_factory=list)
    matched: list[str] = field(default_factory=list)

    @property
    def is_temporal(self) -> bool:
        return bool(self.date_from or self.date_to or self.timepoints or self.phases)


def parse_temporal(query: str) -> TemporalInfo:
    info = TemporalInfo()
    if m := BEFORE.search(query):
        year = m.group(1)
        info.date_to = f"{year}-12-31" if m.group(0).lower().startswith(("as of", "by", "up to")) else f"{int(year) - 1}-12-31"
        info.matched.append(m.group(0))
    if m := AFTER.search(query):
        year = m.group(1)
        info.date_from = f"{year}-01-01" if m.group(0).lower().startswith(("since", "from")) else f"{int(year) + 1}-01-01"
        info.matched.append(m.group(0))
    if (m := IN_YEAR.search(query)) and not (info.date_from or info.date_to):
        info.date_from, info.date_to = f"{m.group(1)}-01-01", f"{m.group(1)}-12-31"
        info.matched.append(m.group(0))
    for m in NUM_UNIT.finditer(query):
        info.timepoints.append((float(m.group(1)), UNIT[m.group(2).lower()]))
        info.matched.append(m.group(0))
    for m in UNIT_NUM.finditer(query):
        info.timepoints.append((float(m.group(2)), UNIT[m.group(1).lower()]))
        info.matched.append(m.group(0))
    info.phases = [p.lower() for p in PHASE.findall(query)]
    info.matched += info.phases
    return info


def timepoint_pattern(value: float, unit: str) -> re.Pattern:
    """Regex matching '12 weeks', '12-week', 'week 12', 'Week 12' for (12, 'weeks')."""
    v = str(int(value)) if value == int(value) else str(value)
    singular = unit.rstrip("s")
    return re.compile(rf"\b{re.escape(v)}[\s-]*{singular}s?\b|\b{singular}\s+{re.escape(v)}\b", re.I)


def date_ok(doc_date: str | None, info: TemporalInfo) -> bool:
    """Documents without a known date are KEPT (unknown is not the same as outside the range)."""
    if not doc_date:
        return True
    d = doc_date if len(doc_date) >= 10 else (doc_date + "-01-01")[:10] if len(doc_date) == 4 else (doc_date + "-01")[:10]
    if info.date_from and d < info.date_from:
        return False
    if info.date_to and d > info.date_to:
        return False
    return True
