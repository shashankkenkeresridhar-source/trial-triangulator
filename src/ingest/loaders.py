"""Loaders: turn each file format into one common structure, a Document with Sections.

Every loader returns the same shape, so chunking, classification and entity extraction don't care
where a document came from:
    Document(doc_id, source_type, title, sections=[Section(heading, text, page_start, page_end)], ...)

Formats (brief 4A: at least three):
  registry JSON  ClinicalTrials.gov API v2 record. The protocol becomes readable text; RESULTS tables become
                 "row-text" ("Empagliflozin: 415 events | Placebo: 502 events"), because retrievers and
                 the LLM read text, not nested JSON. The raw JSON is also kept (`structured`) for Evidence Frames.
  JATS XML       PMC articles: title, abstract, nested <sec> sections, tables as row-text, figure captions.
                 Author lists and the reference list are NOT indexed (privacy + noise).
  PDF            FDA reviews: page text (quality-checked), repeated headers/footers removed, sections split
                 at numbered headings ("8.1 Review of Relevant Individual Trials"), page numbers kept.
  HTML / TXT     for uploads in the UI.
  other JSON     flattened key: value lines (uploads).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup
from lxml import etree

from src.ingest.normalize import dehyphenate, normalize_text, remove_repeated_lines
from src.ingest.pdf_text import extract_pdf


@dataclass
class Section:
    heading: str
    text: str
    page_start: int | None = None
    page_end: int | None = None
    kind_hint: str = ""        # set when the format tells us the section type for sure (registry)


@dataclass
class Document:
    doc_id: str
    source_type: str           # registry | publication | regulatory_review | upload
    title: str
    file_format: str           # json | xml | pdf | html | txt
    sections: list[Section]
    trial_ids: list[str] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)
    structured: dict | None = None   # raw registry JSON (for frames)


def _clean(text: str) -> str:
    return normalize_text(text or "")


def _dig(obj: Any, *keys: str, default: Any = None) -> Any:
    for k in keys:
        if not isinstance(obj, dict) or k not in obj:
            return default
        obj = obj[k]
    return obj


# ---------------------------------------------------------------------------
# Registry JSON
# ---------------------------------------------------------------------------
def _groups(module: dict) -> dict[str, str]:
    return {g.get("id", ""): g.get("title", "") for g in module.get("groups", []) or []}


def _measurement_text(m: dict) -> str:
    value = m.get("value", "")
    if m.get("spread"):
        value += f" (spread {m['spread']})"
    if m.get("lowerLimit") or m.get("upperLimit"):
        value += f" ({m.get('lowerLimit', '?')} to {m.get('upperLimit', '?')})"
    return value


def registry_outcome_text(om: dict) -> str:
    """One outcome measure as row-text (also used verbatim as evidence for registry frames)."""
    groups = _groups(om)
    lines = [f"Outcome measure ({om.get('type', '').lower()}): {om.get('title', '')}",
             f"Time frame: {om.get('timeFrame', '')}",
             f"Analysis population: {om.get('populationDescription', '')}",
             f"Measure: {om.get('paramType', '')} {('(' + om['unitOfMeasure'] + ')') if om.get('unitOfMeasure') else ''}"]
    if om.get("description"):
        lines.append(f"Description: {om['description']}")
    for denom in om.get("denoms", []) or []:
        counts = "; ".join(f"{groups.get(c.get('groupId'), c.get('groupId'))}: {c.get('value')}" for c in denom.get("counts", []))
        lines.append(f"Number analysed ({denom.get('units', 'participants')}): {counts}")
    for cls in om.get("classes", []) or []:
        for cat in cls.get("categories", []) or []:
            label = " / ".join(x for x in (cls.get("title"), cat.get("title")) if x)
            vals = " | ".join(f"{groups.get(m.get('groupId'), m.get('groupId'))}: {_measurement_text(m)}"
                              for m in cat.get("measurements", []) or [])
            lines.append(f"{label + ': ' if label else ''}{vals}")
    for an in om.get("analyses", []) or []:
        arms = " vs ".join(groups.get(g, g) for g in an.get("groupIds", []) or [])
        ci = ""
        if an.get("ciLowerLimit") or an.get("ciUpperLimit"):
            ci = f" ({an.get('ciPctValue', '95')}% CI {an.get('ciLowerLimit', '?')} to {an.get('ciUpperLimit', '?')})"
        lines.append(f"Statistical analysis ({arms}): {an.get('paramType', 'estimate')} {an.get('paramValue', '')}{ci}"
                     f"{'; p-value ' + str(an['pValue']) if an.get('pValue') else ''}"
                     f"{'; method ' + an['statisticalMethod'] if an.get('statisticalMethod') else ''}")
    return "\n".join(l for l in lines if l.split(":", 1)[-1].strip())


def load_registry(path: Path, doc_id: str) -> Document:
    data = json.loads(path.read_text(encoding="utf-8"))
    ps, rs = data.get("protocolSection", {}), data.get("resultsSection", {}) or {}
    ident = ps.get("identificationModule", {})
    nct = ident.get("nctId", "")
    secs: list[Section] = []

    def add(heading: str, text: str, kind: str) -> None:
        text = _clean(text)
        if text:
            secs.append(Section(heading, text, kind_hint=kind))

    overview = []   # short administrative fields are merged into ONE section: on the real corpus they produced
                    # useless 3-word chunks such as "Conditions: Heart Failure"
    add("Detailed description", _dig(ps, "descriptionModule", "detailedDescription", default=""), "background")
    cond = ps.get("conditionsModule", {})
    overview.append(f"Trial: {ident.get('acronym', '')} ({nct}). {ident.get('briefTitle', '')}")
    overview.append("Conditions: " + "; ".join(cond.get("conditions", []) or []) +
                    ("\nKeywords: " + "; ".join(cond["keywords"]) if cond.get("keywords") else ""))
    design = ps.get("designModule", {})
    info = design.get("designInfo", {}) or {}
    overview.append("\n".join([
        f"Study type: {design.get('studyType', '')}", f"Phases: {', '.join(design.get('phases', []) or [])}",
        f"Allocation: {info.get('allocation', '')}", f"Intervention model: {info.get('interventionModel', '')}",
        f"Masking: {_dig(info, 'maskingInfo', 'masking', default='')}",
        f"Enrollment: {_dig(design, 'enrollmentInfo', 'count', default='')} ({_dig(design, 'enrollmentInfo', 'type', default='')})"]))
    arms = ps.get("armsInterventionsModule", {})
    add("Arms and interventions", "\n".join(
        [f"Arm: {a.get('label', '')} ({a.get('type', '')}): {a.get('description', '')}" for a in arms.get("armGroups", []) or []] +
        [f"Intervention: {i.get('name', '')} ({i.get('type', '')}): {i.get('description', '')}" for i in arms.get("interventions", []) or []]),
        "methods")
    outs = ps.get("outcomesModule", {})
    add("Planned outcomes", "\n".join(
        [f"Primary outcome: {o.get('measure', '')}. Time frame: {o.get('timeFrame', '')}. {o.get('description', '')}" for o in outs.get("primaryOutcomes", []) or []] +
        [f"Secondary outcome: {o.get('measure', '')}. Time frame: {o.get('timeFrame', '')}." for o in outs.get("secondaryOutcomes", []) or []]),
        "methods")
    elig = ps.get("eligibilityModule", {})
    add("Eligibility", f"Sex: {elig.get('sex', '')}. Minimum age: {elig.get('minimumAge', '')}.\n{elig.get('eligibilityCriteria', '')}", "population")
    status = ps.get("statusModule", {})
    overview.append("\n".join(f"{k}: {v}" for k, v in [
        ("Overall status", status.get("overallStatus")), ("Start date", _dig(status, "startDateStruct", "date")),
        ("Primary completion date", _dig(status, "primaryCompletionDateStruct", "date")),
        ("Completion date", _dig(status, "completionDateStruct", "date")),
        ("Results first posted", _dig(status, "resultsFirstPostDateStruct", "date")),
        ("Last update posted", _dig(status, "lastUpdatePostDateStruct", "date"))] if v))
    sponsor = _dig(ps, "sponsorCollaboratorsModule", "leadSponsor", "name", default="")
    if sponsor:
        overview.append(f"Sponsor: {sponsor}")
    secs.insert(0, Section("Study overview", _clean("\n".join(o for o in overview if o.strip())), kind_hint="background"))
    add("Brief summary", _dig(ps, "descriptionModule", "briefSummary", default=""), "background")

    # ---- results ----
    flow = rs.get("participantFlowModule", {})
    if flow:
        g = _groups(flow)
        lines = []
        for period in flow.get("periods", []) or []:
            for ms in period.get("milestones", []) or []:
                vals = " | ".join(f"{g.get(a.get('groupId'), a.get('groupId'))}: {a.get('numSubjects')}" for a in ms.get("achievements", []) or [])
                lines.append(f"{period.get('title', '')} / {ms.get('type', '')}: {vals}")
        add("Results: participant flow", "\n".join(lines), "population")
    base = rs.get("baselineCharacteristicsModule", {})
    if base:
        g = _groups(base)
        lines = []
        for meas in base.get("measures", []) or []:
            for cls in meas.get("classes", []) or []:
                for cat in cls.get("categories", []) or []:
                    label = " / ".join(x for x in (meas.get("title"), cls.get("title"), cat.get("title")) if x)
                    vals = " | ".join(f"{g.get(m.get('groupId'), m.get('groupId'))}: {_measurement_text(m)}" for m in cat.get("measurements", []) or [])
                    lines.append(f"{label} [{meas.get('paramType', '')} {meas.get('unitOfMeasure', '')}]: {vals}")
        add("Results: baseline characteristics", "\n".join(lines), "population")
    for om in _dig(rs, "outcomeMeasuresModule", "outcomeMeasures", default=[]) or []:
        add(f"Results: {om.get('type', '').lower()} outcome: {om.get('title', '')[:120]}", registry_outcome_text(om), "efficacy_results")
    ae = rs.get("adverseEventsModule", {})
    if ae:
        lines = [f"Adverse event time frame: {ae.get('timeFrame', '')}"]
        for eg in ae.get("eventGroups", []) or []:
            lines.append(f"{eg.get('title', '')}: deaths {eg.get('deathsNumAffected', '?')}/{eg.get('deathsNumAtRisk', '?')}, "
                         f"serious adverse events {eg.get('seriousNumAffected', '?')}/{eg.get('seriousNumAtRisk', '?')}, "
                         f"other adverse events {eg.get('otherNumAffected', '?')}/{eg.get('otherNumAtRisk', '?')}")
        gmap = {eg.get("id"): eg.get("title", "") for eg in ae.get("eventGroups", []) or []}
        serious = sorted(ae.get("seriousEvents", []) or [], key=lambda e: -sum(s.get("numAffected", 0) or 0 for s in e.get("stats", [])))
        for ev in serious[:40]:   # the 40 most frequent serious events; the full list is in the raw JSON
            vals = " | ".join(f"{gmap.get(s.get('groupId'), s.get('groupId'))}: {s.get('numAffected')}/{s.get('numAtRisk')}" for s in ev.get("stats", []))
            lines.append(f"Serious adverse event: {ev.get('term', '')} ({ev.get('organSystem', '')}): {vals}")
        add("Results: adverse events", "\n".join(lines), "safety")
    more = rs.get("moreInfoModule", {})
    if more:
        add("Results: limitations and caveats", _dig(more, "limitationsAndCaveats", "description", default=""), "discussion")

    return Document(doc_id=doc_id, source_type="registry", title=_clean(ident.get("officialTitle") or ident.get("briefTitle", "")),
                    file_format="json", sections=secs, trial_ids=[nct] if nct else [],
                    meta={"acronym": ident.get("acronym", ""), "nct_id": nct,
                          "org_study_id": _dig(ident, "orgStudyIdInfo", "id", default=""),
                          "doc_date": _dig(status, "resultsFirstPostDateStruct", "date", default="")
                                      or _dig(status, "lastUpdatePostDateStruct", "date", default="")},
                    structured=data)


# ---------------------------------------------------------------------------
# JATS XML (PMC)
# ---------------------------------------------------------------------------
def _local(el) -> str:
    return etree.QName(el).localname if isinstance(el.tag, str) else ""


def _text(el) -> str:
    return " ".join(" ".join(el.itertext()).split())


def _table_rows(table_wrap) -> str:
    parts = []
    for child in table_wrap.iter():
        name = _local(child)
        if name in ("label", "caption") and child.getparent() is table_wrap:
            parts.append(_text(child))
        elif name == "tr":
            cells = [_text(c) for c in child if _local(c) in ("td", "th")]
            if any(cells):
                parts.append(" | ".join(cells))
        elif name == "table-wrap-foot":
            parts.append(_text(child))
    return "\n".join(p for p in parts if p)


def _walk_sec(sec, path: list[str], out: list[Section]) -> None:
    title_el = next((c for c in sec if _local(c) == "title"), None)
    heading = " > ".join(path + ([_text(title_el)] if title_el is not None else []))
    paras = []
    for child in sec:
        name = _local(child)
        if name == "p":
            # tables/figures embedded inside a paragraph are handled separately
            paras.append(_text(child))
        elif name == "table-wrap":
            paras.append("Table: " + _table_rows(child))
        elif name == "fig":
            paras.append("Figure: " + _text(child))
        elif name == "list":
            paras.append(_text(child))
    text = _clean("\n\n".join(p for p in paras if p))
    if text:
        out.append(Section(heading or "Body", text))
    for child in sec:
        if _local(child) == "sec":
            _walk_sec(child, path + ([_text(title_el)] if title_el is not None else []), out)


def load_jats(path: Path, doc_id: str) -> Document:
    root = etree.fromstring(path.read_bytes(), parser=etree.XMLParser(recover=True, huge_tree=True))
    article = next((el for el in root.iter() if _local(el) == "article"), root)
    title = next((_text(el) for el in article.iter() if _local(el) == "article-title"), "")
    secs: list[Section] = []
    for abstract in (el for el in article.iter() if _local(el) == "abstract"):
        subsecs = [c for c in abstract if _local(c) == "sec"]
        if subsecs:
            for s in subsecs:
                t = next((_text(c) for c in s if _local(c) == "title"), "")
                body = _clean(" ".join(_text(c) for c in s if _local(c) == "p"))
                if body:
                    secs.append(Section(f"Abstract > {t}" if t else "Abstract", body))
        else:
            body = _clean(" ".join(_text(c) for c in abstract.iter() if _local(c) == "p"))
            if body:
                secs.append(Section("Abstract", body))
        break   # first abstract only (others are often graphical/teaser abstracts)
    body = next((el for el in article.iter() if _local(el) == "body"), None)
    if body is not None:
        _walk_sec(body, [], secs)   # loose paragraphs become "Body"; nested <sec> keep their title path
    # tables placed at the end of the article (floats-group) are often the results tables
    for fg in (el for el in article.iter() if _local(el) == "floats-group"):
        for tw in (c for c in fg.iter() if _local(c) == "table-wrap"):
            secs.append(Section("Tables", _clean("Table: " + _table_rows(tw))))
    meta = {"journal": next((_text(el) for el in article.iter() if _local(el) == "journal-title"), ""),
            "year": next((_text(el) for el in article.iter() if _local(el) == "year"), "")}
    meta["doc_date"] = meta["year"]   # publication year (month/day are inconsistent across PMC records)
    return Document(doc_id=doc_id, source_type="publication", title=_clean(title), file_format="xml", sections=secs, meta=meta)


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------
HEADING = re.compile(r"^(\d{1,2}(?:\.\d{1,2}){0,3})\.?\s+([A-Z][A-Za-z0-9 ,;/&()'\-:]{2,100})$")
TOC_LINE = re.compile(r"\.{4,}|\s\d{1,3}$")


def load_pdf(path: Path, doc_id: str, source_type: str = "regulatory_review", min_quality: float = 0.35) -> Document:
    extraction = extract_pdf(path.read_bytes(), min_quality=min_quality)
    pages = remove_repeated_lines([normalize_text(p) for p in extraction.pages])
    pages = [dehyphenate(p) for p in pages]
    secs: list[Section] = []
    heading, buf, start_page = "Front matter", [], 1
    for page_no, page in enumerate(pages, start=1):
        for line in page.splitlines():
            m = HEADING.match(line.strip())
            if m and not TOC_LINE.search(line) and len(line.split()) <= 14:
                if "".join(buf).strip():
                    secs.append(Section(heading, _clean("\n".join(buf)), start_page, page_no))
                heading, buf, start_page = f"{m.group(1)} {m.group(2)}", [], page_no
            else:
                buf.append(line)
    if "".join(buf).strip():
        secs.append(Section(heading, _clean("\n".join(buf)), start_page, len(pages)))
    title = next((l.strip() for l in (pages[0].splitlines() if pages else []) if len(l.strip()) > 10), path.stem)
    return Document(doc_id=doc_id, source_type=source_type, title=title[:200], file_format="pdf", sections=secs,
                    meta={"pages": len(pages), "pdf_method": extraction.method,
                          "pdf_quality": round(extraction.quality, 3), "pdf_readable": extraction.readable})


# ---------------------------------------------------------------------------
# HTML / TXT / generic JSON (uploads)
# ---------------------------------------------------------------------------
def load_html(path: Path, doc_id: str, source_type: str = "upload") -> Document:
    soup = BeautifulSoup(path.read_bytes(), "lxml")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    title = soup.title.get_text(strip=True) if soup.title else path.stem
    secs, heading, buf = [], "Body", []
    for el in soup.find_all(["h1", "h2", "h3", "h4", "p", "li", "tr"]):
        if el.name in ("h1", "h2", "h3", "h4"):
            if buf:
                secs.append(Section(heading, _clean("\n".join(buf))))
            heading, buf = el.get_text(" ", strip=True), []
        elif el.name == "tr":
            buf.append(" | ".join(c.get_text(" ", strip=True) for c in el.find_all(["td", "th"])))
        else:
            buf.append(el.get_text(" ", strip=True))
    if buf:
        secs.append(Section(heading, _clean("\n".join(buf))))
    return Document(doc_id=doc_id, source_type=source_type, title=_clean(title), file_format="html", sections=secs)


def load_txt(path: Path, doc_id: str, source_type: str = "upload") -> Document:
    text = _clean(path.read_text(encoding="utf-8", errors="replace"))
    blocks = [b for b in re.split(r"\n\s*\n", text) if b.strip()]
    title = blocks[0].splitlines()[0][:200] if blocks else path.stem
    return Document(doc_id=doc_id, source_type=source_type, title=title, file_format="txt",
                    sections=[Section("Body", "\n\n".join(blocks))])


def _flatten(obj: Any, prefix: str = "") -> list[str]:
    if isinstance(obj, dict):
        return [l for k, v in obj.items() for l in _flatten(v, f"{prefix}{k}.")]
    if isinstance(obj, list):
        return [l for i, v in enumerate(obj) for l in _flatten(v, f"{prefix}{i}.")]
    return [f"{prefix.rstrip('.')}: {obj}"] if str(obj).strip() else []


def load_any(path: Path, doc_id: str, source_type: str | None = None) -> Document:
    """Dispatch on file extension (and on content for JSON)."""
    ext = path.suffix.lower()
    if ext == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "protocolSection" in data:
            return load_registry(path, doc_id)
        return Document(doc_id, source_type or "upload", path.stem, "json",
                        [Section("Body", _clean("\n".join(_flatten(data))))])
    if ext in (".xml", ".nxml"):
        doc = load_jats(path, doc_id)
        doc.source_type = source_type or "publication"
        return doc
    if ext == ".pdf":
        return load_pdf(path, doc_id, source_type or "upload")
    if ext in (".html", ".htm"):
        return load_html(path, doc_id, source_type or "upload")
    if ext in (".txt", ".md"):
        return load_txt(path, doc_id, source_type or "upload")
    raise ValueError(f"Unsupported file type: {ext}")
