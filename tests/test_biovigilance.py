"""Unit and live EU/EMA integration tests for BioVigilance EU."""

from pathlib import Path
import pandas as pd

from biovigilance.clinical_guidance import EXAMPLE_MEDICINES, get_pharmacist_guidance
from biovigilance.eu_adr_client import fetch_eu_adr_summary, parse_eudravigilance_csv
from biovigilance.eu_shortages import fetch_shortages_last_6_months, search_ema_medicines

CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "cache"


def test_ema_medicines_lookup_semaglutide_and_tacrolimus():
    sema = search_ema_medicines("semaglutide", cache_dir=CACHE_DIR, prefer_atc_prefix="A10BJ")
    assert len(sema) >= 1
    assert any("ozempic" in m.medicine_name.lower() or "wegovy" in m.medicine_name.lower() for m in sema)

    tacro = search_ema_medicines("tacrolimus", cache_dir=CACHE_DIR, prefer_atc_prefix="D11AH")
    assert len(tacro) >= 1
    assert tacro[0].medicine_name.lower() == "protopic"
    assert tacro[0].atc_code.startswith("D11AH")


def test_eu_meddra_adrs_for_both_examples():
    # 1. Semaglutide EU/EEA reports
    ex_s = EXAMPLE_MEDICINES["Semaglutide (Ozempic / Wegovy / Rybelsus)"]
    s_res = fetch_eu_adr_summary(
        ex_s.display_name,
        ex_s.search_term,
        brand_aliases=ex_s.brand_aliases,
        cache_dir=CACHE_DIR,
        top_n=8,
        exclude_admin_terms=True,
    )
    assert s_res.total_reports > 500
    assert len(s_res.reactions) >= 5
    pts_s = {r.meddra_pt.lower() for r in s_res.reactions}
    assert any(k in pts_s for k in ("nausea", "vomiting", "diarrhoea"))

    # 2. Tacrolimus topical (Protopic) EU/EEA reports
    ex_t = EXAMPLE_MEDICINES["Tacrolimus Cream / Ointment (Protopic)"]
    t_res = fetch_eu_adr_summary(
        ex_t.display_name,
        ex_t.search_term,
        brand_aliases=ex_t.brand_aliases,
        route_filter=ex_t.route_filter,
        cache_dir=CACHE_DIR,
        top_n=8,
        exclude_admin_terms=True,
    )
    assert t_res.total_reports > 100
    pts_t = {r.meddra_pt.lower() for r in t_res.reactions}
    assert any(k in pts_t for k in ("erythema", "pruritus", "eczema"))


def test_pharmacist_precautions_and_supplements():
    g_sema = get_pharmacist_guidance("SEMAGLUTIDE", ["Nausea", "Diarrhoea"], is_topical=False)
    assert len(g_sema) >= 4
    assert any("Rehydration" in r["Preventive / Supportive OTC & Supplements"] for r in g_sema)

    g_tacro = get_pharmacist_guidance("TACROLIMUS", ["Erythema", "Pruritus"], is_topical=True)
    assert len(g_tacro) >= 4
    assert any("SPF 50+" in r["Preventive / Supportive OTC & Supplements"] for r in g_tacro)

    # Generic manual drug fallback (uses live MedDRA terms!)
    g_other = get_pharmacist_guidance("CUSTOMDRUGX", ["Nausea", "Rash", "Hypertension"], is_topical=False)
    assert len(g_other) >= 3


def test_shortages_empty_when_no_recent_data_and_bg_upload_match():
    empty_df = fetch_shortages_last_6_months("nonexistent_drug_xyz", cache_dir=CACHE_DIR, months=6)
    assert empty_df.empty
    assert "Market / Source" in empty_df.columns

    # Verify optional Bulgarian BDA/SESPA upload matching works
    bg_sample = pd.DataFrame([["Ozempic 1 mg", "Semaglutide", "Solution for injection"]])
    matched = fetch_shortages_last_6_months(
        "semaglutide",
        inn="semaglutide",
        brand_aliases=["Ozempic"],
        cache_dir=CACHE_DIR,
        bg_uploaded_df=bg_sample,
        months=6,
    )
    assert not matched.empty
    assert "Bulgaria" in matched.iloc[0]["Market / Source"]


def test_eudravigilance_csv_parser():
    sample_ev = pd.DataFrame(
        {
            "Seriousness": ["Serious", "Non-Serious", "Serious"],
            "Reaction List PT (Duration – Outcome – Seriousness Criteria)": [
                "Nausea (2 days); Vomiting",
                "Erythema",
                "Nausea",
            ],
        }
    )
    parsed = parse_eudravigilance_csv(sample_ev, "TestDrug")
    assert parsed.total_reports == 3
    assert parsed.serious_reports == 2
    assert parsed.reactions[0].meddra_pt == "Nausea"
    assert parsed.reactions[0].total_reports == 2
