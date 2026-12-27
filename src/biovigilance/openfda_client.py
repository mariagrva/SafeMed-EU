"""Live openFDA FAERS & Drug Shortages API client with local disk caching and 2x2 background queries."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

from .signals import DisproportionalitySignal, compute_disproportionality

OPENFDA_EVENT_URL = "https://api.fda.gov/drug/event.json"
OPENFDA_SHORTAGE_URL = "https://api.fda.gov/drug/shortages.json"


@dataclass
class DrugSafetyProfile:
    """Aggregated FAERS safety surveillance summary and disproportionality signals for one drug."""

    drug_query: str
    search_field_used: str
    total_faers_reports: int
    total_drug_reports: int
    serious_reports: int
    non_serious_reports: int
    serious_pct: float
    outcome_counts: Dict[str, int]
    sex_counts: Dict[str, int]
    reporter_counts: Dict[str, int]
    yearly_counts: Dict[str, int]
    signals: List[DisproportionalitySignal]
    shortage_records: List[Dict[str, Any]]
    from_cache: bool = False


def _cache_key(prefix: str, params: Dict[str, Any]) -> str:
    raw = prefix + "|" + json.dumps(params, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _get_openfda_json(
    url: str,
    params: Dict[str, Any],
    cache_dir: Optional[Path] = None,
    timeout: int = 15,
) -> Optional[Dict[str, Any]]:
    """Execute a GET request to openFDA with transparent local JSON caching."""
    cache_file: Optional[Path] = None
    if cache_dir is not None:
        cache_dir.mkdir(parents=True, exist_ok=True)
        cache_file = cache_dir / f"{_cache_key(url, params)}.json"
        if cache_file.exists():
            try:
                return json.loads(cache_file.read_text(encoding="utf-8"))
            except Exception:
                pass

    try:
        resp = requests.get(url, params=params, timeout=timeout)
        if resp.status_code == 404:
            # openFDA returns 404 when a query has zero matches
            return {"meta": {"results": {"total": 0}}, "results": []}
        resp.raise_for_status()
        data = resp.json()
        if cache_file is not None:
            cache_file.write_text(json.dumps(data), encoding="utf-8")
        return data
    except requests.RequestException:
        return None


def _total_count(search: Optional[str], cache_dir: Optional[Path]) -> int:
    params: Dict[str, Any] = {"limit": 1}
    if search:
        params["search"] = search
    data = _get_openfda_json(OPENFDA_EVENT_URL, params, cache_dir=cache_dir)
    if not data:
        return 0
    return int(data.get("meta", {}).get("results", {}).get("total", 0))


def _count_facet(search: str, count_field: str, limit: int, cache_dir: Optional[Path]) -> List[Dict[str, Any]]:
    params = {"search": search, "count": count_field, "limit": limit}
    data = _get_openfda_json(OPENFDA_EVENT_URL, params, cache_dir=cache_dir)
    if not data:
        return []
    return list(data.get("results", []))


def _sanitize_term(term: str) -> str:
    return re.sub(r'["\\]', "", term.strip()).upper()


def fetch_drug_safety_profile(
    drug_inn: str,
    cache_dir: Optional[Path] = None,
    top_n_reactions: int = 15,
    expected_label_signals: Optional[List[str]] = None,
) -> DrugSafetyProfile:
    """Pull live FAERS counts and compute real ROR/PRR/IC disproportionality statistics for a drug."""
    clean_inn = _sanitize_term(drug_inn)

    # Check if full profile is already cached cleanly
    profile_cache: Optional[Path] = None
    if cache_dir is not None:
        cache_dir.mkdir(parents=True, exist_ok=True)
        safe_slug = re.sub(r"[^A-Z0-9]+", "_", clean_inn)
        profile_cache = cache_dir / f"profile_{safe_slug}_{top_n_reactions}.json"

    # 1. Determine total drug reports (try openfda.generic_name first, fallback to medicinalproduct)
    search_field = "patient.drug.openfda.generic_name"
    drug_search = f'{search_field}:"{clean_inn}"'
    n_drug = _total_count(drug_search, cache_dir)
    if n_drug == 0:
        search_field = "patient.drug.medicinalproduct"
        drug_search = f'{search_field}:"{clean_inn}"'
        n_drug = _total_count(drug_search, cache_dir)

    if n_drug == 0:
        raise ValueError(
            f"No FAERS reports found in openFDA for '{drug_inn}'. Check the generic INN spelling (e.g., TRASTUZUMAB, SEMAGLUTIDE)."
        )

    # 2. Total FAERS database denominator (all adverse event reports)
    n_total_faers = _total_count(None, cache_dir)
    if n_total_faers < n_drug:
        n_total_faers = max(n_drug * 50, 18_000_000)

    # 3. Seriousness breakdown
    serious_facets = _count_facet(drug_search, "serious", 5, cache_dir)
    serious_map = {str(item.get("term")): int(item.get("count", 0)) for item in serious_facets}
    serious_cnt = serious_map.get("1", 0)
    non_serious_cnt = serious_map.get("2", max(n_drug - serious_cnt, 0))
    serious_pct = round((serious_cnt / n_drug) * 100.0, 1) if n_drug > 0 else 0.0

    # 4. Specific ICH E2B seriousness outcomes
    outcome_fields = {
        "Hospitalization": "seriousnesshospitalization:1",
        "Death": "seriousnessdeath:1",
        "Life-Threatening": "seriousnesslifethreatening:1",
        "Disability": "seriousnessdisabling:1",
        "Other Medically Important": "seriousnessother:1",
    }
    outcome_counts: Dict[str, int] = {}
    for label, cond in outcome_fields.items():
        outcome_counts[label] = _total_count(f"{drug_search} AND {cond}", cache_dir)

    # 5. Sex & Reporter qualification distributions
    sex_labels = {"1": "Male", "2": "Female", "0": "Unknown"}
    sex_raw = _count_facet(drug_search, "patient.patientsex", 5, cache_dir)
    sex_counts = {sex_labels.get(str(x.get("term")), "Unknown"): int(x.get("count", 0)) for x in sex_raw}

    rep_labels = {
        "1": "Physician",
        "2": "Pharmacist",
        "3": "Other Health Professional",
        "4": "Lawyer",
        "5": "Consumer / Patient",
    }
    rep_raw = _count_facet(drug_search, "primarysource.qualification", 6, cache_dir)
    reporter_counts = {
        rep_labels.get(str(x.get("term")), "Other"): int(x.get("count", 0)) for x in rep_raw
    }

    # 6. Yearly reporting trend (aggregate YYYYMMDD receivedate -> YYYY)
    date_raw = _count_facet(drug_search, "receivedate", 1000, cache_dir)
    yearly: Dict[str, int] = {}
    for item in date_raw:
        t = str(item.get("time", ""))
        if len(t) >= 4 and t[:4].isdigit():
            yr = t[:4]
            if 2012 <= int(yr) <= 2027:
                yearly[yr] = yearly.get(yr, 0) + int(item.get("count", 0))
    yearly = dict(sorted(yearly.items()))

    # 7. Top MedDRA Preferred Terms + Targeted AESI (Adverse Events of Special Interest)
    rx_raw = _count_facet(
        drug_search,
        "patient.reaction.reactionmeddrapt.exact",
        limit=top_n_reactions + 6,
        cache_dir=cache_dir,
    )

    candidate_counts: Dict[str, int] = {}
    for item in rx_raw[:top_n_reactions]:
        pt = str(item.get("term", "")).strip().upper()
        cnt = int(item.get("count", 0))
        if pt and cnt >= 3:
            candidate_counts[pt] = cnt

    # Also query targeted label AESIs (e.g., EJECTION FRACTION DECREASED for Trastuzumab)
    # so hallmark drug-specific toxicities are always evaluated even when chemo noise dominates raw counts.
    for aesi in (expected_label_signals or []):
        aesi_clean = aesi.strip().upper().replace('"', "")
        if aesi_clean and aesi_clean not in candidate_counts:
            aesi_cnt = _total_count(
                f'{drug_search} AND patient.reaction.reactionmeddrapt.exact:"{aesi_clean}"',
                cache_dir,
            )
            if aesi_cnt >= 3:
                candidate_counts[aesi_clean] = aesi_cnt

    signals: List[DisproportionalitySignal] = []
    for pt, a_cnt in candidate_counts.items():
        escaped_pt = pt.replace('"', "")
        n_event_total = _total_count(f'patient.reaction.reactionmeddrapt.exact:"{escaped_pt}"', cache_dir)
        sig = compute_disproportionality(
            reaction_pt=pt,
            a=a_cnt,
            n_drug=n_drug,
            n_event_total=n_event_total,
            n_total_faers=n_total_faers,
            expected_label_signals=expected_label_signals,
        )
        if sig is not None:
            signals.append(sig)

    signals.sort(key=lambda s: (-s.ror_ci95_low, -s.a_drug_event))

    # 8. Check FDA Drug Shortages endpoint for supply-risk context
    shortage_data = _get_openfda_json(
        OPENFDA_SHORTAGE_URL,
        {"search": f'generic_name:"{clean_inn.lower()}"', "limit": 8},
        cache_dir=cache_dir,
    )
    shortage_records: List[Dict[str, Any]] = []
    if shortage_data and shortage_data.get("results"):
        for rec in shortage_data["results"]:
            shortage_records.append(
                {
                    "Generic Name": rec.get("generic_name", clean_inn),
                    "Company": rec.get("company_name", "—"),
                    "Status": rec.get("status", "—"),
                    "Dosage Form": rec.get("dosage_form", "—"),
                    "Reason": rec.get("shortage_reason", "—"),
                    "Initial Posting": rec.get("initial_posting_date", "—"),
                    "Update Date": rec.get("update_date", "—"),
                }
            )

    return DrugSafetyProfile(
        drug_query=clean_inn,
        search_field_used=search_field,
        total_faers_reports=n_total_faers,
        total_drug_reports=n_drug,
        serious_reports=serious_cnt,
        non_serious_reports=non_serious_cnt,
        serious_pct=serious_pct,
        outcome_counts=outcome_counts,
        sex_counts=sex_counts,
        reporter_counts=reporter_counts,
        yearly_counts=yearly,
        signals=signals,
        shortage_records=shortage_records,
    )
