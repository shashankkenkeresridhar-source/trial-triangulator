"""P1b: download the approved corpus, strip personal data, confirm FDA reviews, write manifest + dataset card.

Run from the repo root (venv active):
    python -m scripts.fetch_corpus

Inputs:  configs/corpus.yaml (approved trials), results/p1_discovery/<space>.csv (open-access candidates from P1a)
Outputs:
  data/raw/registry/<NCT>.json        registry record with personal-data fields removed      (gitignored)
  data/raw/publications/<PMCID>.xml   open-access full text (JATS XML)                         (gitignored)
  data/raw/fda/<file>.pdf             FDA review PDFs that mention a corpus trial              (gitignored)
  data/manifest.csv                   one row per document: source URL, date, licence, SHA-256  (committed)
  data/DATASET_CARD.md                provenance, scope, licences, personal data, limitations   (committed)
  results/p1_corpus/corpus_report.md  what was found per trial (for the student to check)       (committed)

How an FDA review is linked to a trial: its extracted text must contain the trial's NCT id, its acronym,
or the sponsor's own study number from the registry (FDA reviews usually cite e.g. "Study 1245.110").
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

import yaml
from lxml import etree, html as lxml_html

from scripts.discover_candidates import (CTGOV_STUDIES, EUTILS, OPEN_LICENCE_MARKERS, PmcChecker, _licence_text,
                                         _local, dig, fda_reviews_for_drug, norm_date)
from src.ingest.pdf_text import extract_pdf
from src.utils.config import REPO_ROOT, config_hash, get_env, load_config, resolve_path
from src.utils.http import PoliteClient
from src.utils.logging_setup import get_logger, setup_logging

logger = get_logger("fetch_corpus")
NOW = datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------
def strip_pii(study: dict, paths: list[str]) -> list[str]:
    """Delete the listed fields in place. 'a.b[].c' means: field c inside every element of list a.b.
    Returns the paths that were actually present and removed (for the manifest notes)."""
    removed = []
    for path in paths:
        parts = path.split(".")
        if _delete(study, parts):
            removed.append(path)
    return removed


def _delete(obj, parts: list[str]) -> bool:
    if not parts or not isinstance(obj, dict):
        return False
    head, rest = parts[0], parts[1:]
    if head.endswith("[]"):
        items = obj.get(head[:-2])
        if not isinstance(items, list):
            return False
        return any([_delete(item, rest) for item in items])
    if not rest:
        return obj.pop(head, None) is not None
    return _delete(obj.get(head), rest)


def fetch_registry(client: PoliteClient, trial: dict, pii_paths: list[str], out_dir: Path) -> dict | None:
    status, data = client.get_json(f"{CTGOV_STUDIES}/{trial['nct']}")
    if status != 200 or not data:
        logger.error("Registry record %s not retrievable (HTTP %s)", trial["nct"], status)
        return None
    removed = strip_pii(data, pii_paths)
    body = json.dumps(data, indent=2, ensure_ascii=False).encode("utf-8")
    path = out_dir / f"{trial['nct']}.json"
    path.write_bytes(body)

    ident = dig(data, "protocolSection", "identificationModule", default={})
    study_ids = [dig(ident, "orgStudyIdInfo", "id", default="")]
    study_ids += [s.get("id", "") for s in ident.get("secondaryIdInfos", []) or []]
    return {
        "doc_id": f"registry:{trial['nct']}", "source_type": "registry", "trial_ids": trial["nct"],
        "title": ident.get("officialTitle") or ident.get("briefTitle", ""),
        "url": f"https://clinicaltrials.gov/study/{trial['nct']}", "api_url": f"{CTGOV_STUDIES}/{trial['nct']}",
        "local_path": str(path.relative_to(REPO_ROOT)), "retrieved_at": NOW,
        "licence": "ClinicalTrials.gov terms (attribute ClinicalTrials.gov; show processing date)",
        "sha256": sha256(body), "bytes": len(body),
        "notes": f"hasResults={data.get('hasResults')}; PII removed: {', '.join(removed) or 'none present'}",
        # used later, not written to the manifest
        "_has_results": bool(data.get("hasResults")),
        "_study_ids": [s for s in study_ids if s and len(s) >= 4],
        "_acronym": ident.get("acronym", ""),
        "_status": dig(data, "protocolSection", "statusModule", "overallStatus", default=""),
        "_primary_completion": norm_date(dig(data, "protocolSection", "statusModule",
                                             "primaryCompletionDateStruct", "date")),
    }


# ---------------------------------------------------------------------------
# Publications (E-utilities efetch only)
# ---------------------------------------------------------------------------
def candidate_pmcids(discovery_csv: Path) -> dict[str, list[tuple[str, str]]]:
    """NCT -> [(PMCID, RESULT|DERIVED)] from the P1a discovery CSV (only open-licensed, full-text ones)."""
    out: dict[str, list[tuple[str, str]]] = {}
    if not discovery_csv.exists():
        logger.error("%s not found: run P1a (scripts.discover_candidates) first", discovery_csv)
        return out
    with discovery_csv.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            pairs = re.findall(r"(PMC\d+)\((RESULT|DERIVED)\)", row.get("oa_pmcids", ""))
            out[row["nct_id"]] = pairs
    return out


def discover_pmcids_from_registry(registry_json: Path, client: PoliteClient, email: str,
                                  api_key: str | None) -> list[tuple[str, str]]:
    """Same logic as P1a for a trial that was not in the P1a results: registry PubMed ids -> open PMC ids."""
    if not registry_json.exists():
        return []
    data = json.loads(registry_json.read_text(encoding="utf-8"))
    refs = dig(data, "protocolSection", "referencesModule", "references", default=[]) or []
    checker = PmcChecker(client, email, api_key)
    out = []
    for ref in refs:
        if ref.get("pmid") and ref.get("type") in ("RESULT", "DERIVED"):
            uid = checker.pmc_id(ref["pmid"])
            if uid:
                art = checker.article(uid)
                if art["full_text"] and art["open_licence"]:
                    out.append((art["pmcid"], ref["type"]))
    logger.info("%s: %d open-access PMC papers found from registry references", registry_json.stem, len(out))
    return out


def fetch_pmc_xml(client: PoliteClient, pmcid: str, email: str, api_key: str | None) -> bytes | None:
    params = {"db": "pmc", "id": pmcid.replace("PMC", ""), "retmode": "xml", "tool": "trial-triangulator", "email": email}
    if api_key:
        params["api_key"] = api_key
    status, body = client.get(f"{EUTILS}/efetch.fcgi", params)
    return body if status == 200 and body else None


def describe_article(xml: bytes) -> dict:
    root = etree.fromstring(xml, parser=etree.XMLParser(recover=True, huge_tree=True))
    title = ""
    for el in root.iter():
        if _local(el) == "article-title":
            title = " ".join(el.itertext()).strip()
            break
    body_text = " ".join(" ".join(el.itertext()) for el in root.iter() if _local(el) == "body")
    licence = _licence_text(root)
    return {"title": title, "body": body_text, "licence": licence,
            "full_text": bool(body_text.strip()),
            "open_licence": any(m in licence.lower() for m in OPEN_LICENCE_MARKERS)}


def name_forms(name: str) -> list[str]:
    """Case-SENSITIVE spellings of a trial name: 'EMPEROR-Reduced' -> EMPEROR-Reduced, EMPEROR Reduced,
    EMPEROR-REDUCED, EMPEROR REDUCED. Case matters because DELIVER and DETERMINE are also ordinary English
    words ('deliver', 'determine'); trial names are written in capitals."""
    forms = {name, name.replace("-", " "), name.upper(), name.upper().replace("-", " ")}
    return sorted(forms)


def count_name(text: str, name: str) -> int:
    return sum(text.count(form) for form in name_forms(name))


def score_publication(art: dict, kind: str, trial_name: str) -> float:
    """Higher = better source for triangulating this trial's main results."""
    title, body = art["title"], art["body"]
    score = 10.0 if kind == "RESULT" else 0.0
    if count_name(title, trial_name):
        score += 5
    score += min(count_name(body, trial_name), 20) * 0.2
    body = body.lower()
    if "primary outcome" in body or "primary end point" in body or "primary endpoint" in body:
        score += 2
    if "hazard ratio" in body:
        score += 1
    if "/by/" in art["licence"] and "-nd" not in art["licence"]:
        score += 1   # prefer CC BY (allows adaptation) over No-Derivatives licences
    return score


# ---------------------------------------------------------------------------
# FDA reviews
# ---------------------------------------------------------------------------
def review_pdf_links(client: PoliteClient, url: str, markers: list[str]) -> list[str]:
    """A review 'document' in openFDA is either a PDF or a table-of-contents page listing PDFs."""
    if url.lower().endswith(".pdf"):
        return [url]
    status, body = client.get(url)
    if status != 200 or not body:
        logger.warning("FDA page not retrievable (HTTP %s): %s", status, url)
        return []
    page = lxml_html.fromstring(body)
    links = {urljoin(url, href) for href in page.xpath("//a/@href") if href.lower().endswith(".pdf")}
    wanted = [l for l in links if any(m.lower() in l.lower() for m in markers)]
    return sorted(wanted, key=lambda l: next(i for i, m in enumerate(markers) if m.lower() in l.lower()))


def _suppl_number(submission: str) -> int:
    """'SUPPL-26' -> 26 (ORIG-1 -> 1). Higher supplement numbers are newer."""
    digits = re.findall(r"\d+", submission or "")
    return int(digits[-1]) if digits else 0


def pdf_text(data: bytes) -> tuple[str, int, str, float]:
    """Text with quality check + pdfminer fallback (src/ingest/pdf_text.py). Returns text, pages, method, quality."""
    ex = extract_pdf(data)
    return "\n".join(ex.pages), len(ex.pages), ex.method, ex.quality


DASHES = dict.fromkeys(map(ord, "\u2010\u2011\u2012\u2013\u2014\u2212\ufe63\uff0d"), "-")


def normalize_for_matching(text: str) -> str:
    """PDF text extraction often (a) uses Unicode dashes instead of '-', (b) inserts soft hyphens,
    and (c) breaks 'EMPEROR-' / 'Preserved' over two lines. Normalise all three, then collapse whitespace."""
    text = text.translate(DASHES).replace("\u00ad", "")
    text = re.sub(r"-\s+", "-", text)          # 'EMPEROR-\nPreserved' -> 'EMPEROR-Preserved'
    text = re.sub(r"(\d)\.\s+(\d)", r"\1.\2", text)   # 'Study 1245.\n110' -> 'Study 1245.110'
    return re.sub(r"\s+", " ", text)


def probe_counts(text: str, trials: list[dict]) -> dict[str, int]:
    """Diagnostics for EXCLUDED PDFs: how often the first word of each trial name and each sponsor id prefix occur."""
    words = {t["name"].split("-")[0] for t in trials} | {sid.split(".")[0] + "." for t in trials
                                                          for sid in t.get("_study_ids", []) if "." in sid}
    return {w: text.count(w) for w in sorted(words) if text.count(w)}


def match_trials(text: str, trials_for_drug: list[dict]) -> dict[str, dict[str, int]]:
    """For each trial: how often its NCT id, sponsor study ids (any case) and its name (case-sensitive) occur."""
    text = normalize_for_matching(text)
    low = text.lower()
    hits = {}
    for t in trials_for_drug:
        counts = {}
        for term in [t["nct"]] + t.get("_study_ids", []):          # ids: case-insensitive
            n = low.count(term.lower())
            if n:
                counts[term] = n
        n = count_name(text, t["name"])                             # names: case-sensitive
        if n:
            counts[t["name"]] = n
        if counts:
            hits[t["nct"]] = counts
    return hits


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main() -> int:
    config = load_config()
    setup_logging(config)
    corpus = yaml.safe_load((REPO_ROOT / "configs" / "corpus.yaml").read_text(encoding="utf-8"))
    src = config["sources"]
    email = get_env(src["publications"]["email_env"])
    if not email or "@" not in email:
        logger.error("NCBI_EMAIL missing in .env")
        return 1
    ncbi_key = get_env(src["publications"]["api_key_env"])
    fda_key = get_env(src["openfda"]["api_key_env"])

    raw = resolve_path(config, "raw_data")
    dirs = {k: raw / k for k in ("registry", "publications", "fda")}
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    cache = raw / "http_cache"
    common = {"timeout": src["timeout_seconds"], "retries": src["retries"], "cache_dir": cache,
              "user_agent": f"trial-triangulator/1.0 (university research project; mailto:{email})"}
    ctgov = PoliteClient(src["registry"]["requests_per_second"], **common)
    ncbi = PoliteClient(9 if ncbi_key else src["publications"]["requests_per_second"], **common)
    fda = PoliteClient(src["regulator"]["requests_per_second"], **{**common, "timeout": 120})

    trials = corpus["trials"]
    manifest: list[dict] = []
    report = [f"# P1b corpus report", "", f"Run {NOW} · config hash {config_hash(config)}", ""]

    # ---- 1. registry ------------------------------------------------------
    logger.info("Step 1/4: registry records")
    for t in trials:
        rec = fetch_registry(ctgov, t, corpus["registry_pii_paths"], dirs["registry"])
        if rec:
            t.update({k: v for k, v in rec.items() if k.startswith("_")})
            manifest.append(rec)
    check_lines = []
    for t in corpus.get("check_only", []):
        status, data = ctgov.get_json(f"{CTGOV_STUDIES}/{t['nct']}")
        if status == 200 and data:
            ps = data.get("protocolSection", {})
            check_lines.append(
                f"- **{t['name']} ({t['nct']})**: status {dig(ps, 'statusModule', 'overallStatus')}, "
                f"phases {dig(ps, 'designModule', 'phases')}, enrollment "
                f"{dig(ps, 'designModule', 'enrollmentInfo', 'count')}, hasResults={data.get('hasResults')}, "
                f"references with PMID: {len([r for r in dig(ps, 'referencesModule', 'references', default=[]) or [] if r.get('pmid')])}")
        else:
            check_lines.append(f"- **{t['name']} ({t['nct']})**: not retrievable (HTTP {status})")

    # ---- 2. publications --------------------------------------------------
    logger.info("Step 2/4: open-access publications")
    candidates = candidate_pmcids(REPO_ROOT / corpus["publications"]["discovery_csv"])
    chosen: dict[str, dict] = {}            # PMCID -> manifest row (shared papers listed once)
    pub_lines = []
    for t in trials:
        if t["nct"] not in candidates:
            candidates[t["nct"]] = discover_pmcids_from_registry(dirs["registry"] / f"{t['nct']}.json", ncbi, email, ncbi_key)
        scored = []
        for pmcid, kind in candidates.get(t["nct"], []):
            xml = fetch_pmc_xml(ncbi, pmcid, email, ncbi_key)
            if not xml:
                continue
            art = describe_article(xml)
            if not (art["full_text"] and art["open_licence"]):
                continue
            scored.append((score_publication(art, kind, t["name"]), pmcid, kind, art, xml))
        scored.sort(key=lambda s: -s[0])
        picked = scored[: corpus["publications"]["per_trial_max"]]
        if not picked:
            pub_lines.append(f"- **{t['name']}**: no usable open-access publication"
                             + (" (expected: deliberate gap)" if t.get("role") else ""))
        for score, pmcid, kind, art, xml in picked:
            pub_lines.append(f"- **{t['name']}** → {pmcid} ({kind}, score {score:.1f}): {art['title'][:110]} "
                             f"· licence: {art['licence'].split(' | ')[0][:70]}")
            if pmcid in chosen:
                chosen[pmcid]["trial_ids"] += f";{t['nct']}"
                continue
            path = dirs["publications"] / f"{pmcid}.xml"
            path.write_bytes(xml)
            chosen[pmcid] = {
                "doc_id": f"publication:{pmcid}", "source_type": "publication", "trial_ids": t["nct"],
                "title": art["title"], "url": f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/",
                "api_url": f"{EUTILS}/efetch.fcgi?db=pmc&id={pmcid.replace('PMC', '')}",
                "local_path": str(path.relative_to(REPO_ROOT)), "retrieved_at": NOW,
                "licence": art["licence"].split(" | ")[0][:200], "sha256": sha256(xml), "bytes": len(xml),
                "notes": f"registry link type {kind}; author names kept only as citation metadata",
            }
    manifest.extend(chosen.values())

    # ---- 3. FDA reviews ---------------------------------------------------
    logger.info("Step 3/4: FDA review documents")
    fda_cfg = corpus["fda"]
    by_drug: dict[str, list[dict]] = defaultdict(list)
    for t in trials:
        by_drug[t["drug"]].append(t)
    fda_lines, manual = [], []
    for drug, drug_trials in by_drug.items():
        all_reviews = fda_reviews_for_drug(fda, drug, fda_key)
        # Keep single-ingredient products only: combination products (e.g. empagliflozin + metformin)
        # were approved on diabetes trials, not on the heart-failure trials of this corpus.
        reviews = [r for r in all_reviews if r["generic_name"].strip().upper() == drug.upper()]
        # Heart-failure indications were added through EFFICACY supplements, which are the newest ones.
        # (openFDA document dates turned out to be posting dates, so they are not used for filtering.)
        reviews.sort(key=lambda r: ("efficacy" not in r["submission_class"].lower(), -_suppl_number(r["submission"])))
        logger.info("%s: %d review documents (%d single-ingredient)", drug, len(all_reviews), len(reviews))
        fda_lines.append(f"- {drug}: considered (in this order): " + ", ".join(
            f"{r['application']} {r['submission']} [{r['submission_class'] or '?'}]" for r in reviews[:15]))
        pdf_urls: list[str] = []
        for r in reviews:
            for link in review_pdf_links(fda, r["url"], fda_cfg["review_file_markers"]):
                if link not in pdf_urls:
                    pdf_urls.append(link)
        for url in pdf_urls[: fda_cfg["max_pdfs_per_drug"]]:
            status, data = fda.get(url)
            name = url.rsplit("/", 1)[-1]
            if status != 200 or not data or not data.startswith(b"%PDF"):
                fda_lines.append(f"- {drug}: {name}: download failed (HTTP {status})")
                manual.append(url)
                continue
            if len(data) > fda_cfg["max_pdf_megabytes"] * 1024 * 1024:
                fda_lines.append(f"- {drug}: {name}: skipped, larger than {fda_cfg['max_pdf_megabytes']} MB")
                continue
            text, n_pages, method, quality = pdf_text(data)
            chars_per_page = len(text) / max(n_pages, 1)
            if quality < config["ingest"]["pdf_min_quality"]:
                fda_lines.append(f"- {drug}: {name}: {n_pages} pages, text quality {quality:.2f} with {method} "
                                 "→ not machine-readable (needs OCR), EXCLUDED")
                continue
            if chars_per_page < fda_cfg["min_chars_per_page"]:
                fda_lines.append(f"- {drug}: {name}: {n_pages} pages, {chars_per_page:.0f} chars/page → "
                                 "probably a scan without text layer, EXCLUDED")
                continue
            hits = match_trials(text, drug_trials)
            if not hits:
                probes = probe_counts(normalize_for_matching(text), drug_trials)
                fda_lines.append(f"- {drug}: {name}: {n_pages} pages, {chars_per_page:.0f} chars/page, {method} quality {quality:.2f}, mentions none "
                                 f"of the corpus trials → EXCLUDED (probe counts: {probes or 'none'})")
                continue
            path = dirs["fda"] / name
            path.write_bytes(data)
            names = {t["nct"]: t["name"] for t in drug_trials}
            fda_lines.append(f"- {drug}: **{name}**: {n_pages} pages ({method}, quality {quality:.2f}) → mentions "
                             + "; ".join(f"{names[n]} {h}" for n, h in hits.items()))
            manifest.append({
                "doc_id": f"fda:{name.rsplit('.', 1)[0]}", "source_type": "regulatory_review",
                "trial_ids": ";".join(hits), "title": f"FDA review document {name}", "url": url, "api_url": "",
                "local_path": str(path.relative_to(REPO_ROOT)), "retrieved_at": NOW,
                "licence": "U.S. FDA public document (U.S. government work)", "sha256": sha256(data),
                "bytes": len(data), "notes": f"{n_pages} pages; trial mentions: {json.dumps(hits)}",
            })

    # ---- 4. manifest, report, dataset card -------------------------------
    logger.info("Step 4/4: manifest, report, dataset card")
    columns = ["doc_id", "source_type", "trial_ids", "title", "url", "api_url", "local_path",
               "retrieved_at", "licence", "sha256", "bytes", "notes"]
    manifest_path = resolve_path(config, "manifest")
    with manifest_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(manifest)

    per_trial = []
    for t in trials:
        docs = [m for m in manifest if t["nct"] in m["trial_ids"].split(";")]
        kinds = {m["source_type"] for m in docs}
        per_trial.append((t, docs, kinds))
    report += ["## Per trial", "", "| Trial | NCT | registry results | publications | FDA reviews | sources |",
               "|---|---|---|---|---|---|"]
    for t, docs, kinds in per_trial:
        n_pub = sum(m["source_type"] == "publication" for m in docs)
        n_fda = sum(m["source_type"] == "regulatory_review" for m in docs)
        report.append(f"| {t['name']} | {t['nct']} | {t.get('_has_results', '?')} | {n_pub} | {n_fda} | {len(kinds)}/3 |")
    totals = defaultdict(int)
    for m in manifest:
        totals[m["source_type"]] += 1
    report += ["", f"**Documents:** {dict(totals)} · total {len(manifest)}", "",
               "## Publications chosen", "", *pub_lines, "", "## FDA review PDFs", "", *(fda_lines or ["- none found"]),
               "", "## Check-only trials", "", *(check_lines or ["- none"])]
    if corpus.get("known_gaps"):
        report += ["", "## Known source gaps (verified by hand)", "", *[f"- {g}" for g in corpus["known_gaps"]]]
    if manual:
        report += ["", "## Manual download needed",
                   "These FDA PDFs could not be downloaded automatically. Open each in a browser, save it into "
                   "`data/raw/fda/` and re-run the script.", "", *[f"- {u}" for u in manual]]
    out_dir = resolve_path(config, "results_dir") / "p1_corpus"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "corpus_report.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    write_dataset_card(config, corpus, per_trial, totals, manifest)
    print("\n".join(report))
    return 0


def write_dataset_card(config: dict, corpus: dict, per_trial, totals, manifest) -> None:
    trial_rows = "\n".join(
        f"| {t['name']} | {t['nct']} | {t['drug']} | {t['population']} | {', '.join(sorted(k))} |"
        for t, _, k in per_trial)
    licences = sorted({m["licence"] for m in manifest if m["source_type"] == "publication"})
    card = f"""# Dataset card: TrialTriangulator corpus

*Generated by `scripts/fetch_corpus.py` on {NOW}. Re-generate rather than edit by hand.*

## Purpose and scope
Evidence space: **SGLT2 inhibitors (empagliflozin, dapagliflozin) in heart failure**, chosen from three candidate spaces by measured availability of all three source types (`results/p1_discovery/summary.md`).
The corpus is used to research NLP methods for multi-document evidence investigation. **It is not medical advice.**

| Trial | NCT | Drug | Population | Source types present |
|---|---|---|---|---|
{trial_rows}

Documents: {dict(totals)}, total {len(manifest)}. Every document, with source URL, retrieval date, licence and SHA-256, is in `data/manifest.csv`.

## Provenance and terms of use
| Source | Access route | Terms |
|---|---|---|
| ClinicalTrials.gov (registry, JSON) | API v2, `/api/v2/studies/<NCT>` | Data free to use; attribute ClinicalTrials.gov and show the date the data were processed (see `docs/REFERENCES.md`). |
| PubMed Central Open Access Subset (publications, JATS XML) | NCBI E-utilities `efetch` only. NCBI permits only E-utilities, OAI-PMH, BioC and the PMC Cloud Service for automated retrieval. | Per-article licence, recorded in the manifest. Licences present: {'; '.join(licences) or 'none'}. Used for non-commercial research only; no modified versions are redistributed. |
| U.S. FDA review documents (PDF) | Links listed by the openFDA `drugsfda` endpoint (openFDA data: CC0 unless noted) | U.S. government works. |

**Raw files are not committed** (`data/raw/` is gitignored). The dataset is rebuilt lawfully with `python -m scripts.discover_candidates` and `python -m scripts.fetch_corpus`, and checked against the SHA-256 values in the manifest.

## Personal data
- Registry records: these fields are removed before storage: {', '.join('`' + p + '`' for p in corpus['registry_pii_paths'])}.
- Publications: author names stay only in the citation metadata and are not indexed as content.
- FDA reviews: public documents; FDA redacts confidential information before publication.
No patient-level data is included; all results are aggregate.

## Known limitations and biases
- **Open-access selection bias:** the main results papers of the large trials are mostly in subscription journals and therefore excluded. The publication side often consists of secondary/sub-group analyses that restate the main results (registry link type DERIVED). Differences between these and the registry can be scope differences (subgroup vs overall), not contradictions.
- **Linkage:** registry→publication links come from the registry (sponsor-entered RESULT or automatically linked DERIVED). FDA reviews are linked to a trial only if their text mentions its NCT id, acronym or sponsor study number; reviews that refer to a trial differently are missed.
- **FDA redactions and PDF quality:** reviews contain redacted passages and complex tables; text extraction can lose table structure. Scanned PDFs without a text layer are excluded.
- **Known source gaps:** {' '.join(corpus.get('known_gaps', [])) or 'none'}
- **Small corpus:** {len(per_trial)} trials. Results do not generalise to other drug classes or conditions.
- **Time:** snapshot of {NOW[:10]}; registry records and articles can be updated later.
"""
    (REPO_ROOT / "data" / "DATASET_CARD.md").write_text(card, encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
