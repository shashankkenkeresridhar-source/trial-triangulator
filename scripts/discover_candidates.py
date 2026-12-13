"""P1 step 2: measure which clinical trials have ALL THREE source types, for each candidate evidence space.

Run from the repo root (venv active):
    python -m scripts.discover_candidates                  # all spaces in configs/evidence_spaces.yaml
    python -m scripts.discover_candidates --space sglt2_heart_failure

For every candidate space it:
  1. Registry  - searches ClinicalTrials.gov API v2 for completed phase-3 trials of the drugs in the condition,
                 keeps those with posted results (hasResults) and enough participants.
  2. Publication - takes the PubMed ids the registry record links (references of type RESULT / DERIVED),
                 maps them to PMC ids with NCBI E-utilities (elink), and fetches each PMC record with
                 E-utilities (efetch) to check: is the full text available, and under which licence?
                 Only E-utilities is used: NCBI allows only E-utilities, OAI-PMH, BioC and the PMC Cloud
                 Service for automated PMC retrieval.
  3. Regulator - asks openFDA's drugsfda endpoint which FDA applications exist for the drug and whether they
                 list "Review" documents dated AFTER the trial's primary completion (a review that could
                 contain this trial). Whether the review really discusses the trial is confirmed in P1b by
                 searching the review text for the NCT id / acronym.

Output:
  results/p1_discovery/<space>.csv   one row per trial with all evidence
  results/p1_discovery/summary.md    counts per space + the best candidates (for the student's decision)
Raw API responses are cached in data/raw/http_cache/ (gitignored).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml
from lxml import etree

from src.utils.config import REPO_ROOT, config_hash, get_env, load_config, resolve_path
from src.utils.http import PoliteClient
from src.utils.logging_setup import get_logger, setup_logging

logger = get_logger("discover_candidates")

CTGOV_STUDIES = "https://clinicaltrials.gov/api/v2/studies"
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
OPENFDA_DRUGSFDA = "https://api.fda.gov/drug/drugsfda.json"
OPEN_LICENCE_MARKERS = ("creativecommons.org", "cc by", "cc-by", "cc0", "open access", "openaccess")


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def norm_date(text: str | None) -> str | None:
    """Turn '2019-07', '2019-07-17' or '20190717' into 'YYYY-MM-DD' so dates can be compared as strings."""
    if not text:
        return None
    text = text.strip()
    if re.fullmatch(r"\d{8}", text):
        return f"{text[:4]}-{text[4:6]}-{text[6:]}"
    if re.fullmatch(r"\d{4}-\d{2}", text):
        return text + "-01"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    return None


def dig(obj: Any, *keys: str, default: Any = None) -> Any:
    """Safely walk nested dicts: dig(study, 'protocolSection', 'identificationModule', 'nctId')."""
    for key in keys:
        if not isinstance(obj, dict) or key not in obj:
            return default
        obj = obj[key]
    return obj


# ---------------------------------------------------------------------------
# 1. Registry: ClinicalTrials.gov API v2
# ---------------------------------------------------------------------------
def search_registry(client: PoliteClient, space: dict, filters: dict) -> list[dict]:
    """Return slimmed-down study records that pass the filters."""
    params = {
        "query.cond": space["condition"],
        "query.intr": " OR ".join(space["interventions"]),
        "filter.overallStatus": ",".join(filters["overall_status"]),
        "pageSize": 100,
        "countTotal": "true",
    }
    studies, page = [], 0
    while True:
        status, data = client.get_json(CTGOV_STUDIES, params)
        if status != 200 or data is None:
            logger.error("ClinicalTrials.gov request failed (HTTP %s). Params: %s", status, params)
            break
        if page == 0:
            logger.info("ClinicalTrials.gov: %s studies match the search", data.get("totalCount", "?"))
        studies.extend(data.get("studies", []))
        page += 1
        token = data.get("nextPageToken")
        if not token or len(studies) >= filters["max_studies_per_space"]:
            break
        params["pageToken"] = token

    kept = []
    for study in studies:
        ps = study.get("protocolSection", {})
        phases = dig(ps, "designModule", "phases", default=[]) or []
        enrollment = dig(ps, "designModule", "enrollmentInfo", "count", default=0) or 0
        has_results = bool(study.get("hasResults"))
        if not any(p in phases for p in filters["phases"]):
            continue
        if enrollment < filters["min_enrollment"]:
            continue
        if filters["require_posted_results"] and not has_results:
            continue

        interventions = [i.get("name", "") for i in dig(ps, "armsInterventionsModule", "interventions", default=[]) or []]
        drugs = sorted({d for d in space["interventions"] if any(d.lower() in name.lower() for name in interventions)})
        references = dig(ps, "referencesModule", "references", default=[]) or []
        kept.append({
            "nct_id": dig(ps, "identificationModule", "nctId"),
            "acronym": dig(ps, "identificationModule", "acronym", default=""),
            "title": dig(ps, "identificationModule", "briefTitle", default=""),
            "sponsor": dig(ps, "sponsorCollaboratorsModule", "leadSponsor", "name", default=""),
            "phases": "/".join(phases),
            "enrollment": enrollment,
            "primary_completion": norm_date(dig(ps, "statusModule", "primaryCompletionDateStruct", "date")),
            "results_first_posted": norm_date(dig(ps, "statusModule", "resultsFirstPostDateStruct", "date")),
            "has_results": has_results,
            "drugs": drugs,
            "result_pmids": [r["pmid"] for r in references if r.get("pmid") and r.get("type") == "RESULT"],
            "derived_pmids": [r["pmid"] for r in references if r.get("pmid") and r.get("type") == "DERIVED"],
        })
    logger.info("Registry: %d of %d studies pass the filters", len(kept), len(studies))
    return kept


# ---------------------------------------------------------------------------
# 2. Publication: NCBI E-utilities (elink + efetch on PMC)
# ---------------------------------------------------------------------------
class PmcChecker:
    """PubMed id -> PMC id -> (full text available?, licence). Results are memoised per id."""

    def __init__(self, client: PoliteClient, email: str | None, api_key: str | None):
        self.client = client
        self.base = {"tool": "trial-triangulator", "email": email or ""}
        if api_key:
            self.base["api_key"] = api_key
        self._pmc_for_pmid: dict[str, str | None] = {}
        self._article: dict[str, dict] = {}

    def pmc_id(self, pmid: str) -> str | None:
        if pmid in self._pmc_for_pmid:
            return self._pmc_for_pmid[pmid]
        params = {**self.base, "dbfrom": "pubmed", "db": "pmc", "id": pmid,
                  "linkname": "pubmed_pmc", "retmode": "json"}
        status, data = self.client.get_json(f"{EUTILS}/elink.fcgi", params)
        pmc = None
        if status == 200 and data:
            for linkset in data.get("linksets", []):
                for db in linkset.get("linksetdbs", []) or []:
                    if db.get("links"):
                        pmc = str(db["links"][0])
        self._pmc_for_pmid[pmid] = pmc
        return pmc

    def article(self, pmc_uid: str) -> dict:
        """Fetch the PMC record and report full-text availability and the licence statement."""
        if pmc_uid in self._article:
            return self._article[pmc_uid]
        params = {**self.base, "db": "pmc", "id": pmc_uid, "retmode": "xml"}
        status, body = self.client.get(f"{EUTILS}/efetch.fcgi", params)
        info = {"pmcid": f"PMC{pmc_uid}", "full_text": False, "licence": "", "open_licence": False,
                "journal": "", "year": "", "http_status": status}
        if status == 200 and body:
            try:
                root = etree.fromstring(body, parser=etree.XMLParser(recover=True, huge_tree=True))
            except etree.XMLSyntaxError:
                root = None
            if root is not None:
                info["full_text"] = any(_local(el) == "body" for el in root.iter())
                info["licence"] = _licence_text(root)
                low = info["licence"].lower()
                info["open_licence"] = any(marker in low for marker in OPEN_LICENCE_MARKERS)
                info["journal"] = _first_text(root, "journal-title")
                info["year"] = _first_text(root, "year")
        self._article[pmc_uid] = info
        return info


def _local(el: Any) -> str:
    """Tag name without XML namespace (comments/processing instructions return '')."""
    return etree.QName(el).localname if isinstance(el.tag, str) else ""


def _first_text(root: Any, local_name: str) -> str:
    for el in root.iter():
        if _local(el) == local_name and el.text:
            return el.text.strip()
    return ""


def _licence_text(root: Any) -> str:
    """Collect the licence URL / type / text from <license> and <ali:license_ref> elements."""
    parts = []
    for el in root.iter():
        name = _local(el)
        if name == "license":
            parts.extend(v for k, v in el.attrib.items() if k.endswith("href"))  # licence URL first
            parts.extend(v for k, v in el.attrib.items() if k == "license-type")
            parts.append(" ".join(el.itertext()).strip()[:300])
        elif name == "license_ref" and el.text:
            parts.append(el.text.strip())
    return " | ".join(p for p in parts if p)


# ---------------------------------------------------------------------------
# 3. Regulator: openFDA drugsfda (FDA applications and their review documents)
# ---------------------------------------------------------------------------
def fda_reviews_for_drug(client: PoliteClient, drug: str, api_key: str | None) -> list[dict]:
    """All 'Review' documents listed for FDA applications whose generic name contains the drug."""
    params = {"search": f'openfda.generic_name:"{drug}"', "limit": 100}
    if api_key:
        params["api_key"] = api_key
    status, data = client.get_json(OPENFDA_DRUGSFDA, params)
    if status == 404:
        return []  # openFDA answers 404 when nothing matches
    if status != 200 or data is None:
        logger.error("openFDA request failed for %s (HTTP %s)", drug, status)
        return []
    reviews = []
    for app in data.get("results", []):
        generic = ", ".join(dig(app, "openfda", "generic_name", default=[]) or [])
        for sub in app.get("submissions", []) or []:
            for doc in sub.get("application_docs", []) or []:
                if "review" in (doc.get("type") or "").lower():
                    reviews.append({
                        "application": app.get("application_number", ""),
                        "generic_name": generic,
                        "submission": f"{sub.get('submission_type', '')}-{sub.get('submission_number', '')}",
                        "submission_class": sub.get("submission_class_code_description", ""),
                        "date": norm_date(doc.get("date") or sub.get("submission_status_date")),
                        "url": doc.get("url", ""),
                    })
    return reviews


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def discover_space(name: str, space: dict, filters: dict, ctgov: PoliteClient, pmc: PmcChecker,
                   fda: PoliteClient, fda_key: str | None, fda_cache: dict) -> list[dict]:
    logger.info("=== Evidence space: %s ===", name)
    trials = search_registry(ctgov, space, filters)
    for trial in trials:
        # --- publications ---
        pubs = []
        for kind, pmids in (("RESULT", trial["result_pmids"]), ("DERIVED", trial["derived_pmids"])):
            for pmid in pmids:
                uid = pmc.pmc_id(pmid)
                if uid:
                    art = pmc.article(uid)
                    pubs.append({"pmid": pmid, "kind": kind, **art})
        usable = [p for p in pubs if p["full_text"] and p["open_licence"]]
        trial["pmc_records"] = len(pubs)
        trial["oa_usable"] = len(usable)
        trial["oa_usable_result_type"] = sum(1 for p in usable if p["kind"] == "RESULT")
        trial["oa_pmcids"] = ";".join(f"{p['pmcid']}({p['kind']})" for p in usable)
        trial["oa_licences"] = ";".join(sorted({p["licence"].split(' | ')[0][:60] for p in usable}))

        # --- regulator ---
        reviews = []
        for drug in trial["drugs"]:
            if drug not in fda_cache:
                fda_cache[drug] = fda_reviews_for_drug(fda, drug, fda_key)
            reviews.extend(fda_cache[drug])
        after = [r for r in reviews if r["date"] and trial["primary_completion"] and r["date"] >= trial["primary_completion"]]
        trial["fda_review_docs_total"] = len(reviews)
        trial["fda_review_docs_after_completion"] = len(after)
        trial["fda_first_review_after"] = min((r["date"] for r in after), default="")
        trial["fda_review_urls"] = ";".join(sorted({r["url"] for r in after})[:5])

        sources = int(trial["has_results"]) + int(trial["oa_usable"] > 0) + int(len(after) > 0)
        trial["sources_available"] = sources
        trial["status"] = {3: "ALL THREE", 2: "two of three"}.get(sources, "one")
    trials.sort(key=lambda t: (-t["sources_available"], -t["oa_usable_result_type"], -t["enrollment"]))
    return trials


COLUMNS = ["status", "nct_id", "acronym", "title", "drugs", "sponsor", "phases", "enrollment", "primary_completion",
           "results_first_posted", "has_results", "result_pmids", "derived_pmids", "pmc_records", "oa_usable",
           "oa_usable_result_type", "oa_pmcids", "oa_licences", "fda_review_docs_total",
           "fda_review_docs_after_completion", "fda_first_review_after", "fda_review_urls"]


def write_outputs(all_results: dict[str, list[dict]], out_dir: Path, run_info: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, trials in all_results.items():
        with (out_dir / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
            writer.writeheader()
            for t in trials:
                row = dict(t)
                for key in ("drugs", "result_pmids", "derived_pmids"):
                    row[key] = ";".join(row[key])
                writer.writerow(row)

    lines = ["# P1 candidate evidence spaces", "",
             f"Run: {run_info['time']} · config hash {run_info['config_hash']} · filters: {run_info['filters']}", "",
             "| Space | Trials passing filters | with posted results | with usable OA publication | with FDA review after completion | **all three** |",
             "|---|---|---|---|---|---|"]
    for name, trials in all_results.items():
        lines.append(f"| {name} | {len(trials)} | {sum(t['has_results'] for t in trials)} | "
                     f"{sum(t['oa_usable'] > 0 for t in trials)} | "
                     f"{sum(t['fda_review_docs_after_completion'] > 0 for t in trials)} | "
                     f"**{sum(t['sources_available'] == 3 for t in trials)}** |")
    for name, trials in all_results.items():
        lines += ["", f"## {name}: top candidates", "",
                  "| status | NCT | acronym | drug | N | primary completion | OA publications (licence) | FDA reviews after completion |",
                  "|---|---|---|---|---|---|---|---|"]
        for t in trials[:12]:
            lines.append(f"| {t['status']} | {t['nct_id']} | {t['acronym']} | {','.join(t['drugs'])} | {t['enrollment']} | "
                         f"{t['primary_completion']} | {t['oa_pmcids'] or '–'} {('(' + t['oa_licences'] + ')') if t['oa_licences'] else ''} | "
                         f"{t['fda_review_docs_after_completion']} (first {t['fda_first_review_after'] or '–'}) |")
    lines += ["", "FDA 'review after completion' only shows that a review COULD cover the trial; "
              "P1b confirms it by searching the review text for the NCT id / acronym."]
    (out_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="P1: measure source availability per evidence space")
    parser.add_argument("--space", help="only this space (name from configs/evidence_spaces.yaml)")
    args = parser.parse_args()

    config = load_config()
    setup_logging(config)
    spaces_cfg = yaml.safe_load((REPO_ROOT / "configs" / "evidence_spaces.yaml").read_text(encoding="utf-8"))
    spaces = spaces_cfg["spaces"]
    if args.space:
        if args.space not in spaces:
            logger.error("Unknown space %s. Options: %s", args.space, list(spaces))
            return 1
        spaces = {args.space: spaces[args.space]}

    src = config["sources"]
    email = get_env(src["publications"]["email_env"])
    if not email or "@" not in email:
        logger.error("NCBI_EMAIL is missing in .env (NCBI asks automated users to identify themselves).")
        return 1
    cache = resolve_path(config, "raw_data") / "http_cache"
    common = {"timeout": src["timeout_seconds"], "retries": src["retries"], "cache_dir": cache}
    ctgov = PoliteClient(src["registry"]["requests_per_second"], **common)
    ncbi_rate = 9 if get_env(src["publications"]["api_key_env"]) else src["publications"]["requests_per_second"]
    pmc = PmcChecker(PoliteClient(ncbi_rate, **common), email, get_env(src["publications"]["api_key_env"]))
    fda = PoliteClient(src["regulator"]["requests_per_second"], **common)
    fda_key = get_env(src["openfda"]["api_key_env"])

    all_results, fda_cache = {}, {}
    for name, space in spaces.items():
        all_results[name] = discover_space(name, space, spaces_cfg["filters"], ctgov, pmc, fda, fda_key, fda_cache)

    run_info = {"time": datetime.now().isoformat(timespec="seconds"), "config_hash": config_hash(config),
                "filters": json.dumps(spaces_cfg["filters"])}
    out_dir = resolve_path(config, "results_dir") / "p1_discovery"
    write_outputs(all_results, out_dir, run_info)
    logger.info("Wrote %s and one CSV per space", out_dir / "summary.md")
    print((out_dir / "summary.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
