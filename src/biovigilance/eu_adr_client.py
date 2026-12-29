"""EU/EEA-filtered MedDRA Adverse Drug Reaction (ADR) & Seriousness fetcher + EudraVigilance CSV parser."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
import requests

OPENFDA_EVENT_URL = "https://api.fda.gov/drug/event.json"

# 30 EU / EEA Member States (ISO-2 country codes matching ICH E2B occurcountry)
EU_EEA_COUNTRIES: List[str] = [
    "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR",
    "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL",
    "PL", "PT", "RO", "SK", "SI", "ES", "SE", "NO", "IS", "LI",
]
EU_COUNTRY_NAMES: Dict[str, str] = {
    "AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "HR": "Croatia", "CY": "Cyprus",
    "CZ": "Czechia", "DK": "Denmark", "EE": "Estonia", "FI": "Finland", "FR": "France",
    "DE": "Germany", "GR": "Greece", "HU": "Hungary", "IE": "Ireland", "IT": "Italy",
    "LV": "Latvia", "LT": "Lithuania", "LU": "Luxembourg", "MT": "Malta", "NL": "Netherlands",
    "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SK": "Slovakia", "SI": "Slovenia",
    "ES": "Spain", "SE": "Sweden", "NO": "Norway", "IS": "Iceland", "LI": "Liechtenstein",
}

# Lightweight MedDRA PT -> System Organ Class (SOC) mapping for clean clinical tables
PT_TO_SOC: Dict[str, str] = {
    "NAUSEA": "Gastrointestinal disorders",
    "VOMITING": "Gastrointestinal disorders",
    "DIARRHOEA": "Gastrointestinal disorders",
    "CONSTIPATION": "Gastrointestinal disorders",
    "ABDOMINAL PAIN": "Gastrointestinal disorders",
    "ABDOMINAL PAIN UPPER": "Gastrointestinal disorders",
    "DYSPEPSIA": "Gastrointestinal disorders",
    "PANCREATITIS": "Gastrointestinal disorders",
    "PANCREATITIS ACUTE": "Gastrointestinal disorders",
    "GASTROPARESIS": "Gastrointestinal disorders",
    "COLITIS": "Gastrointestinal disorders",
    "ERYTHEMA": "Skin and subcutaneous tissue disorders",
    "PRURITUS": "Skin and subcutaneous tissue disorders",
    "RASH": "Skin and subcutaneous tissue disorders",
    "ECZEMA": "Skin and subcutaneous tissue disorders",
    "DERMATITIS": "Skin and subcutaneous tissue disorders",
    "DERMATITIS ATOPIC": "Skin and subcutaneous tissue disorders",
    "SKIN BURNING SENSATION": "Skin and subcutaneous tissue disorders",
    "URTICARIA": "Skin and subcutaneous tissue disorders",
    "ALOPECIA": "Skin and subcutaneous tissue disorders",
    "APPLICATION SITE BURNING": "General disorders & administration site",
    "APPLICATION SITE PAIN": "General disorders & administration site",
    "APPLICATION SITE PRURITUS": "General disorders & administration site",
    "APPLICATION SITE ERYTHEMA": "General disorders & administration site",
    "APPLICATION SITE IRRITATION": "General disorders & administration site",
    "INJECTION SITE PAIN": "General disorders & administration site",
    "INJECTION SITE REACTION": "General disorders & administration site",
    "FATIGUE": "General disorders & administration site",
    "ASTHENIA": "General disorders & administration site",
    "PYREXIA": "General disorders & administration site",
    "MALAISE": "General disorders & administration site",
    "DRUG INEFFECTIVE": "General disorders & administration site",
    "OFF LABEL USE": "Injury, poisoning & procedural complications",
    "PRODUCT USE IN UNAPPROVED INDICATION": "Injury, poisoning & procedural complications",
    "PRODUCT USE ISSUE": "Injury, poisoning & procedural complications",
    "INFUSION RELATED REACTION": "Injury, poisoning & procedural complications",
    "DECREASED APPETITE": "Metabolism and nutrition disorders",
    "HYPOGLYCAEMIA": "Metabolism and nutrition disorders",
    "DEHYDRATION": "Metabolism and nutrition disorders",
    "WEIGHT DECREASED": "Investigations",
    "EJECTION FRACTION DECREASED": "Investigations",
    "BLOOD GLUCOSE INCREASED": "Investigations",
    "BLOOD GLUCOSE DECREASED": "Investigations",
    "HEADACHE": "Nervous system disorders",
    "DIZZINESS": "Nervous system disorders",
    "SOMNOLENCE": "Nervous system disorders",
    "DYSPNOEA": "Respiratory, thoracic & mediastinal disorders",
    "PNEUMONITIS": "Respiratory, thoracic & mediastinal disorders",
    "COUGH": "Respiratory, thoracic & mediastinal disorders",
    "HYPERTENSION": "Vascular disorders",
    "CARDIAC FAILURE": "Cardiac disorders",
    "CARDIOTOXICITY": "Cardiac disorders",
    "ACUTE KIDNEY INJURY": "Renal and urinary disorders",
    "PNEUMONIA": "Infections and infestations",
    "HERPES SIMPLEX": "Infections and infestations",
    "SKIN INFECTION": "Infections and infestations",
    "DRUG INTERACTION": "General / Clinical pharmacology",
    "CONDITION AGGRAVATED": "General disorders & administration site",
    "HYPERSENSITIVITY": "Immune system disorders",
    "ANAPHYLACTIC REACTION": "Immune system disorders",
}


@dataclass
class EUADRReactionRow:
    """Single MedDRA Preferred Term row with EU/EEA report count and seriousness ratio."""

    meddra_pt: str
    meddra_soc: str
    total_reports: int
    pct_of_cases: float
    serious_reports: int
    serious_pct: float


@dataclass
class EUADRSummary:
    """EU/EEA pharmacovigilance ADR and seriousness summary for one medicine."""

    medicine_label: str
    query_used: str
    region_scope: str
    total_reports: int
    serious_reports: int
    non_serious_reports: int
    serious_pct: float
    seriousness_breakdown: Dict[str, int]
    country_counts: Dict[str, int]
    yearly_counts: Dict[str, int]
    reactions: List[EUADRReactionRow]


def infer_meddra_soc(pt: str) -> str:
    """Map a MedDRA Preferred Term to its System Organ Class (SOC)."""
    key = pt.strip().upper()
    if key in PT_TO_SOC:
        return PT_TO_SOC[key]
    low = key.lower()
    if any(w in low for w in ("skin", "rash", "erythema", "pruritus", "dermatit", "eczema", "urticaria", "acne")):
        return "Skin and subcutaneous tissue disorders"
    if any(w in low for w in ("application site", "injection site", "fatigue", "pyrexia", "pain", "oedema", "ineffective")):
        return "General disorders & administration site"
    if any(w in low for w in ("nausea", "vomit", "diarrh", "abdom", "gastr", "pancrea", "constip", "colit")):
        return "Gastrointestinal disorders"
    if any(w in low for w in ("infect", "pneumon", "herpes", "sepsis", "abscess", "fungal", "viral")):
        return "Infections and infestations"
    if any(w in low for w in ("cardiac", "heart", "arrhythm", "tachycard", "myocard")):
        return "Cardiac disorders"
    if any(w in low for w in ("kidney", "renal", "nephro")):
        return "Renal and urinary disorders"
    if any(w in low for w in ("headache", "dizz", "neuro", "seizure", "tremor", "paraesthes")):
        return "Nervous system disorders"
    if any(w in low for w in ("off label", "overdose", "dose", "medication error", "unapproved", "product use")):
        return "Injury, poisoning & procedural complications"
    return "Other MedDRA SOC"


def _cache_get(url: str, params: Dict[str, Any], cache_dir: Optional[Path]) -> Optional[Dict[str, Any]]:
    cache_file: Optional[Path] = None
    if cache_dir is not None:
        cache_dir.mkdir(parents=True, exist_ok=True)
        h = hashlib.sha256((url + "|" + json.dumps(params, sort_keys=True)).encode("utf-8")).hexdigest()[:16]
        cache_file = cache_dir / f"eu_{h}.json"
        if cache_file.exists():
            try:
                return json.loads(cache_file.read_text(encoding="utf-8"))
            except Exception:
                pass
    try:
        r = requests.get(url, params=params, timeout=15)
        if r.status_code == 404:
            return {"meta": {"results": {"total": 0}}, "results": []}
        r.raise_for_status()
        data = r.json()
        if cache_file is not None:
            cache_file.write_text(json.dumps(data), encoding="utf-8")
        return data
    except requests.RequestException:
        return None


def _count_total(search: str, cache_dir: Optional[Path]) -> int:
    data = _cache_get(OPENFDA_EVENT_URL, {"search": search, "limit": 1}, cache_dir)
    if not data:
        return 0
    return int(data.get("meta", {}).get("results", {}).get("total", 0))


def _count_facet(search: str, field: str, limit: int, cache_dir: Optional[Path]) -> List[Dict[str, Any]]:
    data = _cache_get(OPENFDA_EVENT_URL, {"search": search, "count": field, "limit": limit}, cache_dir)
    if not data:
        return []
    return list(data.get("results", []))


def _clean_term(t: str) -> str:
    return re.sub(r'["\\]', "", t.strip()).upper()


# Official ICH E2B drugadministrationroute codes (per-patient route, not product-label list)
ICH_E2B_ROUTE_CODES: Dict[str, List[str]] = {
    "TOPICAL": ["061", "023", "022"],  # Topical, Cutaneous, Dermal
    "ORAL": ["048"],
    "SUBCUTANEOUS": ["058", "042", "030"],  # Subcutaneous, IV, IM
}


def _build_drug_clause(
    query: str,
    brand_aliases: Optional[List[str]] = None,
    route_filter: Optional[str] = None,
) -> str:
    """Build an accurate ICH E2B / MedDRA query matching EU brand names, INN, and per-case route."""
    q = _clean_term(query)
    parts: List[str] = []

    if brand_aliases:
        for b in brand_aliases:
            bc = _clean_term(b)
            if bc:
                parts.append(f'patient.drug.medicinalproduct:"{bc}"')

    if route_filter:
        rf = _clean_term(route_filter)
        codes = ICH_E2B_ROUTE_CODES.get(rf, [])
        if codes:
            code_clause = " OR ".join(f'"{c}"' for c in codes)
            parts.append(f'(patient.drug.medicinalproduct:"{q}" AND patient.drug.drugadministrationroute:({code_clause}))')
            parts.append(f'(patient.drug.openfda.substance_name:"{q}" AND patient.drug.drugadministrationroute:({code_clause}))')
        elif not parts:
            parts.append(f'patient.drug.medicinalproduct:"{q}"')
    else:
        parts.append(f'patient.drug.medicinalproduct:"{q}"')
        parts.append(f'patient.drug.openfda.substance_name:"{q}"')
        parts.append(f'patient.drug.openfda.generic_name:"{q}"')

    return "(" + " OR ".join(dict.fromkeys(parts)) + ")"


def fetch_eu_adr_summary(
    medicine_label: str,
    search_term: str,
    brand_aliases: Optional[List[str]] = None,
    route_filter: Optional[str] = None,
    cache_dir: Optional[Path] = None,
    top_n: int = 12,
    exclude_admin_terms: bool = False,
) -> EUADRSummary:
    """Pull EU/EEA-country MedDRA-coded spontaneous ADR reports and seriousness breakdown."""
    eu_clause = f'occurcountry:({" OR ".join(EU_EEA_COUNTRIES)})'
    drug_clause = _build_drug_clause(search_term, brand_aliases=brand_aliases, route_filter=route_filter)

    full_search = f"{drug_clause} AND {eu_clause}"
    region_scope = "EU / EEA Member States (30 countries, MedDRA-coded ICSRs)"
    total = _count_total(full_search, cache_dir)

    # Fallback: if a rare/niche drug has < 5 EU-tagged reports in openFDA, broaden to Global MedDRA reports
    if total < 5:
        global_total = _count_total(drug_clause, cache_dir)
        if global_total > total:
            full_search = drug_clause
            total = global_total
            region_scope = "Global MedDRA ICSRs (fewer than 5 EU-tagged records in openFDA)"

    if total == 0:
        raise ValueError(
            f"No MedDRA ADR reports found for '{medicine_label}'. Try using the active substance INN (e.g., SEMAGLUTIDE, IBUPROFEN, METFORMIN)."
        )

    # Serious vs Non-Serious
    ser_facets = _count_facet(full_search, "serious", 5, cache_dir)
    ser_map = {str(x.get("term")): int(x.get("count", 0)) for x in ser_facets}
    serious_cnt = ser_map.get("1", 0)
    non_serious_cnt = ser_map.get("2", max(total - serious_cnt, 0))
    serious_pct = round((serious_cnt / total) * 100.0, 1) if total > 0 else 0.0

    # Detailed ICH E2B / EMA Seriousness Criteria
    criteria = {
        "Hospitalization / Prolongation": "seriousnesshospitalization:1",
        "Other Medically Important": "seriousnessother:1",
        "Life-Threatening": "seriousnesslifethreatening:1",
        "Persistent / Significant Disability": "seriousnessdisabling:1",
        "Fatal Outcome (Death)": "seriousnessdeath:1",
        "Congenital Anomaly": "seriousnesscongenitalanomali:1",
    }
    seriousness_breakdown: Dict[str, int] = {}
    for label, cond in criteria.items():
        seriousness_breakdown[label] = _count_total(f"{full_search} AND {cond}", cache_dir)
    seriousness_breakdown["Non-Serious Reports"] = non_serious_cnt

    # Reporting EU/EEA countries breakdown
    c_raw = _count_facet(full_search, "occurcountry.exact", 15, cache_dir)
    country_counts: Dict[str, int] = {}
    for item in c_raw:
        code = str(item.get("term", "")).upper()
        cnt = int(item.get("count", 0))
        if code in EU_COUNTRY_NAMES:
            country_counts[f"{EU_COUNTRY_NAMES[code]} ({code})"] = cnt
        elif "Global" in region_scope and code:
            country_counts[code] = cnt

    # Annual reporting trend
    date_raw = _count_facet(full_search, "receivedate", 1000, cache_dir)
    yearly: Dict[str, int] = {}
    for item in date_raw:
        t = str(item.get("time", ""))
        if len(t) >= 4 and t[:4].isdigit() and 2014 <= int(t[:4]) <= 2027:
            yr = t[:4]
            yearly[yr] = yearly.get(yr, 0) + int(item.get("count", 0))
    yearly = dict(sorted(yearly.items()))

    # Top MedDRA Preferred Terms + per-reaction seriousness counts
    admin_noise = {
        "OFF LABEL USE",
        "PRODUCT USE IN UNAPPROVED INDICATION",
        "PRODUCT USE ISSUE",
        "DRUG INEFFECTIVE",
        "NO ADVERSE EVENT",
        "INTENTIONAL PRODUCT USE ISSUE",
        "INAPPROPRIATE SCHEDULE OF PRODUCT ADMINISTRATION",
    }
    rx_raw = _count_facet(full_search, "patient.reaction.reactionmeddrapt.exact", top_n + 10, cache_dir)
    reactions: List[EUADRReactionRow] = []

    for item in rx_raw:
        pt = str(item.get("term", "")).strip().upper()
        cnt = int(item.get("count", 0))
        if not pt or cnt <= 0:
            continue
        if exclude_admin_terms and pt in admin_noise:
            continue
        esc_pt = pt.replace('"', "")
        ser_pt = _count_total(f'{full_search} AND serious:1 AND patient.reaction.reactionmeddrapt.exact:"{esc_pt}"', cache_dir)
        ser_pt = min(ser_pt, cnt)
        reactions.append(
            EUADRReactionRow(
                meddra_pt=pt.title(),
                meddra_soc=infer_meddra_soc(pt),
                total_reports=cnt,
                pct_of_cases=round((cnt / total) * 100.0, 2),
                serious_reports=ser_pt,
                serious_pct=round((ser_pt / cnt) * 100.0, 1) if cnt > 0 else 0.0,
            )
        )
        if len(reactions) >= top_n:
            break

    return EUADRSummary(
        medicine_label=medicine_label,
        query_used=full_search,
        region_scope=region_scope,
        total_reports=total,
        serious_reports=serious_cnt,
        non_serious_reports=non_serious_cnt,
        serious_pct=serious_pct,
        seriousness_breakdown=seriousness_breakdown,
        country_counts=country_counts,
        yearly_counts=yearly,
        reactions=reactions,
    )


def parse_eudravigilance_csv(df: pd.DataFrame, medicine_label: str) -> EUADRSummary:
    """Parse an official EudraVigilance (adrreports.eu) Line Listing CSV export into EUADRSummary."""
    cols_low = {c.lower().strip(): c for c in df.columns}
    rx_col = next((v for k, v in cols_low.items() if "reaction" in k or "meddra" in k or "pt" == k), None)
    ser_col = next((v for k, v in cols_low.items() if "serious" in k), None)

    if rx_col is None:
        raise ValueError("Could not find a Reaction / MedDRA PT column in the uploaded EudraVigilance CSV.")

    total = len(df)
    serious_mask = (
        df[ser_col].astype(str).str.lower().str.contains("serious") & ~df[ser_col].astype(str).str.lower().str.contains("non-serious")
        if ser_col
        else pd.Series([False] * total)
    )
    serious_cnt = int(serious_mask.sum())
    non_serious_cnt = total - serious_cnt

    # Split multi-reaction cells (EudraVigilance line listings separate reactions by ';' or newlines)
    rx_counts: Dict[str, int] = {}
    rx_serious: Dict[str, int] = {}
    for idx, val in df[rx_col].fillna("").items():
        is_ser = bool(serious_mask.iloc[idx]) if ser_col else False
        for part in re.split(r"[;\n]+", str(val)):
            pt = re.sub(r"\([^)]*\)", "", part).strip()
            if not pt:
                continue
            key = pt.upper()
            rx_counts[key] = rx_counts.get(key, 0) + 1
            if is_ser:
                rx_serious[key] = rx_serious.get(key, 0) + 1

    sorted_pts = sorted(rx_counts.items(), key=lambda x: -x[1])[:15]
    reactions = [
        EUADRReactionRow(
            meddra_pt=pt.title(),
            meddra_soc=infer_meddra_soc(pt),
            total_reports=cnt,
            pct_of_cases=round((cnt / total) * 100.0, 2) if total else 0.0,
            serious_reports=rx_serious.get(pt, 0),
            serious_pct=round((rx_serious.get(pt, 0) / cnt) * 100.0, 1) if cnt else 0.0,
        )
        for pt, cnt in sorted_pts
    ]

    return EUADRSummary(
        medicine_label=medicine_label,
        query_used="Uploaded EudraVigilance Line Listing CSV",
        region_scope="EMA EudraVigilance Official Export (adrreports.eu)",
        total_reports=total,
        serious_reports=serious_cnt,
        non_serious_reports=non_serious_cnt,
        serious_pct=round((serious_cnt / total) * 100.0, 1) if total else 0.0,
        seriousness_breakdown={"Serious Reports": serious_cnt, "Non-Serious Reports": non_serious_cnt},
        country_counts={},
        yearly_counts={},
        reactions=reactions,
    )
