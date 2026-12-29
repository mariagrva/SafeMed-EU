"""Official EMA European Medicines Catalogue & EU/Bulgaria 6-Month Shortages client."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
import requests

EMA_MEDICINES_URL = "https://www.ema.europa.eu/en/documents/report/medicines-output-medicines_json-report_en.json"
EMA_SHORTAGES_URL = "https://www.ema.europa.eu/en/documents/report/shortages-output-json-report_en.json"


@dataclass
class EMAMedicineInfo:
    """Authoritative European Medicines Agency (EMA) product record."""

    medicine_name: str
    inn: str
    atc_code: str
    status: str
    therapeutic_area: str
    pharmacotherapeutic_group: str
    ema_url: str


def _fetch_cached_json(url: str, cache_path: Optional[Path], max_age_hours: int = 12) -> Any:
    """Download official EMA JSON open data with disk caching."""
    if cache_path is not None and cache_path.exists():
        age_sec = datetime.now().timestamp() - cache_path.stat().st_mtime
        if age_sec < max_age_hours * 3600:
            try:
                return json.loads(cache_path.read_text(encoding="utf-8"))
            except Exception:
                pass

    resp = requests.get(url, timeout=25)
    resp.raise_for_status()
    payload = resp.json()
    if cache_path is not None:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(payload), encoding="utf-8")
    return payload


def _parse_ema_date(raw: str) -> Optional[date]:
    """Parse EMA DD/MM/YYYY or YYYY-MM-DD date strings."""
    txt = (raw or "").strip()
    if not txt:
        return None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(txt[:10], fmt).date()
        except ValueError:
            continue
    return None


def search_ema_medicines(
    query: str,
    cache_dir: Optional[Path] = None,
    prefer_atc_prefix: Optional[str] = None,
) -> List[EMAMedicineInfo]:
    """Search official EMA human medicines JSON by INN or EU brand name."""
    q = query.strip().lower()
    if not q:
        return []

    cache_file = (cache_dir / "ema_medicines.json") if cache_dir else None
    try:
        payload = _fetch_cached_json(EMA_MEDICINES_URL, cache_file, max_age_hours=24)
    except Exception:
        return []

    rows = payload.get("data", []) if isinstance(payload, dict) else (payload if isinstance(payload, list) else [])
    matches: List[EMAMedicineInfo] = []

    for row in rows:
        if str(row.get("category", "")).lower() not in ("human", ""):
            continue
        name = str(row.get("name_of_medicine") or "").strip()
        inn = str(
            row.get("international_non_proprietary_name_common_name")
            or row.get("active_substance")
            or ""
        ).strip()
        atc = str(row.get("atc_code_human") or "").strip()

        if q in name.lower() or q in inn.lower():
            matches.append(
                EMAMedicineInfo(
                    medicine_name=name,
                    inn=inn,
                    atc_code=atc or "—",
                    status=str(row.get("medicine_status") or "—").strip(),
                    therapeutic_area=str(row.get("therapeutic_area_mesh") or "—").strip(),
                    pharmacotherapeutic_group=str(row.get("pharmacotherapeutic_group_human") or "—").strip(),
                    ema_url=str(row.get("medicine_url") or "").strip(),
                )
            )

    if prefer_atc_prefix:
        pref = prefer_atc_prefix.upper()
        matches.sort(key=lambda m: (0 if m.atc_code.upper().startswith(pref) else 1, m.medicine_name))
    else:
        matches.sort(key=lambda m: (0 if m.status.lower() == "authorised" else 1, m.medicine_name))

    return matches


def fetch_shortages_last_6_months(
    query: str,
    inn: Optional[str] = None,
    brand_aliases: Optional[List[str]] = None,
    cache_dir: Optional[Path] = None,
    bg_uploaded_df: Optional[pd.DataFrame] = None,
    months: int = 6,
    include_historical: bool = False,
) -> pd.DataFrame:
    """Return verified Bulgaria (uploaded BDA/SESPA) + EU (live EMA) shortages from the past 6 months.

    Returns an empty DataFrame with clean columns when no verified shortage data exists.
    """
    columns = [
        "Medicine",
        "Active Substance (INN)",
        "Market / Source",
        "Status",
        "Form & Strength",
        "Alternatives",
        "Last Updated",
    ]
    cutoff = date.today() - timedelta(days=int(months * 30.5))

    terms = {query.strip().lower()}
    if inn:
        terms.add(inn.strip().lower())
    for alias in (brand_aliases or []):
        if alias.strip():
            terms.add(alias.strip().lower())
    terms = {t for t in terms if len(t) >= 3}

    records: List[Dict[str, str]] = []

    # 1. Optional user-uploaded Bulgarian BDA / SESPA weekly list (CSV/XLSX)
    if bg_uploaded_df is not None and not bg_uploaded_df.empty:
        for _, r in bg_uploaded_df.iterrows():
            row_blob = " ".join(str(v).lower() for v in r.values if pd.notna(v))
            if any(t in row_blob for t in terms):
                records.append(
                    {
                        "Medicine": str(r.iloc[0]) if len(r) > 0 else query.title(),
                        "Active Substance (INN)": str(r.iloc[1]) if len(r) > 1 else (inn or query).title(),
                        "Market / Source": "Bulgaria (BDA / SESPA Upload)",
                        "Status": "Export Restricted / Shortage (Art. 217в)",
                        "Form & Strength": str(r.iloc[2]) if len(r) > 2 else "—",
                        "Alternatives": "Check BDA / Pharmacy stock",
                        "Last Updated": date.today().strftime("%Y-%m-%d"),
                    }
                )

    # 2. Live Official EMA EU Shortages Catalogue (applies across EU Member States including Bulgaria)
    cache_file = (cache_dir / "ema_shortages.json") if cache_dir else None
    try:
        payload = _fetch_cached_json(EMA_SHORTAGES_URL, cache_file, max_age_hours=6)
        sh_rows = payload.get("data", []) if isinstance(payload, dict) else []
    except Exception:
        sh_rows = []

    for item in sh_rows:
        med = str(item.get("medicine_affected") or "").strip()
        item_inn = str(item.get("international_non_proprietary_name_inn_or_common_name") or "").strip()
        blob = f"{med} {item_inn}".lower()
        if not any(t in blob for t in terms):
            continue

        status = str(item.get("supply_shortage_status") or "").strip()
        upd_raw = str(item.get("last_updated_date") or item.get("first_published_date") or "").strip()
        upd_dt = _parse_ema_date(upd_raw)

        is_ongoing = "ongoing" in status.lower()
        is_recent = (upd_dt is not None and upd_dt >= cutoff)

        if not include_historical and not (is_ongoing or is_recent):
            continue

        form = str(item.get("pharmaceutical_forms_affected") or "").strip()
        strength = str(item.get("strengths_affected") or "").strip()
        form_str = f"{form} ({strength})" if form and strength else (form or strength or "—")

        records.append(
            {
                "Medicine": med or "—",
                "Active Substance (INN)": item_inn.title() if item_inn else "—",
                "Market / Source": "EU / EEA incl. Bulgaria (EMA)",
                "Status": status or "—",
                "Form & Strength": form_str,
                "Alternatives": str(item.get("availability_of_alternatives") or "—").strip(),
                "Last Updated": upd_dt.strftime("%Y-%m-%d") if upd_dt else (upd_raw or "—"),
            }
        )

    if not records:
        return pd.DataFrame(columns=columns)
    return pd.DataFrame(records, columns=columns)
