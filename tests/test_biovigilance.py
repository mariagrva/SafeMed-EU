"""Unit and live-data tests for BioVigilance pharmacovigilance engine and ICH E2B(R3) case intake."""

import math
from pathlib import Path
import pytest

from biovigilance.case_intake import DEMO_VIGNETTES, detect_pii_warnings, enrich_with_gemini, extract_icsr_draft
from biovigilance.catalog import MONITORED_DRUGS
from biovigilance.openfda_client import fetch_drug_safety_profile
from biovigilance.signals import compute_disproportionality

CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "cache"


def test_exact_2x2_ror_prr_and_signal_thresholds():
    # Exact textbook 2x2 table: a=100, n_drug=1000 (b=900), n_event=5000 (c=4900), N=1_000_000 (d=994_100)
    sig = compute_disproportionality(
        reaction_pt="CARDIOTOXICITY",
        a=100,
        n_drug=1000,
        n_event_total=5000,
        n_total_faers=1_000_000,
        expected_label_signals=["CARDIOTOXICITY"],
    )
    assert sig is not None
    expected_ror = (100 * 994_100) / (900 * 4900)
    expected_prr = (100 / 1000) / (4900 / 999_000)
    assert abs(sig.ror - round(expected_ror, 2)) < 0.02
    assert abs(sig.prr - round(expected_prr, 2)) < 0.02
    assert sig.ema_ror_signal is True
    assert sig.evans_prr_signal is True
    assert sig.known_label_match is True
    assert sig.ic_score > 3.0


def test_pii_guardrail_blocks_identifiers_and_llm_call():
    bad_text = "Patient Name: Ivan Petrov, EGN 8501011234, email ivan@example.com, phone +359888123456 on Trastuzumab."
    warnings = detect_pii_warnings(bad_text)
    assert len(warnings) >= 3

    draft = extract_icsr_draft(bad_text)
    assert len(draft.pii_warnings) >= 3
    with pytest.raises(ValueError, match="GDPR guardrail"):
        enrich_with_gemini(bad_text, draft, api_key="fake-key")


def test_trastuzumab_vignette_ich_e2b_extraction():
    text = DEMO_VIGNETTES["Trastuzumab — Cardiotoxicity (Hospital Oncology)"]
    draft = extract_icsr_draft(text)

    assert draft.pii_warnings == []
    assert draft.patient_age == "62 years"
    assert draft.patient_sex == "Female"
    assert draft.reporter_type == "Pharmacist (HCP)"
    assert draft.is_serious is True
    assert "Hospitalization / Prolongation" in draft.seriousness_criteria
    assert draft.is_minimally_valid_icsr is True
    assert draft.batch_lot_present is False
    pts = {r["meddra_pt_candidate"] for r in draft.extracted_reactions}
    assert "Ejection fraction decreased" in pts
    assert any(d["inn"] == "TRASTUZUMAB" and d["atc_code"] == "L01FD01" for d in draft.suspect_drugs)


def test_live_openfda_trastuzumab_detects_cardiotoxicity_aesi():
    spec = MONITORED_DRUGS["Trastuzumab (Herceptin)"]
    prof = fetch_drug_safety_profile(
        spec.inn,
        cache_dir=CACHE_DIR,
        top_n_reactions=10,
        expected_label_signals=spec.expected_label_signals,
    )
    assert prof.total_drug_reports > 50_000
    by_pt = {s.reaction_pt: s for s in prof.signals}
    assert "EJECTION FRACTION DECREASED" in by_pt
    ef = by_pt["EJECTION FRACTION DECREASED"]
    assert ef.ema_ror_signal is True
    assert ef.evans_prr_signal is True
    assert ef.ror > 5.0
