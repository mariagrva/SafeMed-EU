"""Human-in-the-loop ICH E2B(R3) ADR case-intake structurer, GDPR PII guardrail, and optional Gemini enrichment."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import requests

from .catalog import MONITORED_DRUGS

# Grounded clinical phrase -> (MedDRA-aligned Preferred Term, System Organ Class)
MEDDRA_TERM_PATTERNS: List[Tuple[str, str, str]] = [
    (r"\b(lvef|ejection fraction|lv dysfunction|heart failure|cardiotox\w*|cardiomyopathy)\b", "Ejection fraction decreased", "Investigations / Cardiac disorders"),
    (r"\b(dyspnoea|dyspnea|shortness of breath|sob)\b", "Dyspnoea", "Respiratory, thoracic and mediastinal disorders"),
    (r"\b(pneumonitis|interstitial lung|ild)\b", "Pneumonitis", "Respiratory, thoracic and mediastinal disorders"),
    (r"\b(colitis|bloody diarrhoea|bloody diarrhea)\b", "Colitis", "Gastrointestinal disorders"),
    (r"\b(pancreatitis|elevated lipase|elevated amylase|epigastric pain)\b", "Pancreatitis acute", "Gastrointestinal disorders"),
    (r"\b(gastroparesis|delayed gastric emptying)\b", "Gastroparesis", "Gastrointestinal disorders"),
    (r"\b(nausea)\b", "Nausea", "Gastrointestinal disorders"),
    (r"\b(vomiting|emesis)\b", "Vomiting", "Gastrointestinal disorders"),
    (r"\b(diarrhoea|diarrhea)\b", "Diarrhoea", "Gastrointestinal disorders"),
    (r"\b(infusion[- ]related reaction|infusion reaction|chills and fever during infusion|rigors)\b", "Infusion related reaction", "Injury, poisoning and procedural complications"),
    (r"\b(cytokine release|crs)\b", "Cytokine release syndrome", "Immune system disorders"),
    (r"\b(injection site pain|injection site erythema|injection site redness|injection site swelling|injection site reaction)\b", "Injection site reaction", "General disorders and administration site conditions"),
    (r"\b(pneumonia|lower respiratory infection)\b", "Pneumonia", "Infections and infestations"),
    (r"\b(tuberculosis|tb reactivation)\b", "Tuberculosis", "Infections and infestations"),
    (r"\b(hypothyroidism|elevated tsh|thyroiditis)\b", "Hypothyroidism", "Endocrine disorders"),
    (r"\b(hepatitis|transaminitis|elevated alt|elevated ast|liver injury)\b", "Hepatitis", "Hepatobiliary disorders"),
    (r"\b(hypertension|blood pressure spike|elevated bp|bp \d{3}/\d{2,3})\b", "Hypertension", "Vascular disorders"),
    (r"\b(proteinuria|nephrotic)\b", "Proteinuria", "Renal and urinary disorders"),
    (r"\b(neutropenia|febrile neutropenia|low anc)\b", "Neutropenia", "Blood and lymphatic system disorders"),
    (r"\b(rash|pruritus|urticaria|hives|itching)\b", "Rash", "Skin and subcutaneous tissue disorders"),
    (r"\b(anaphylaxis|angioedema|throat swelling)\b", "Anaphylactic reaction", "Immune system disorders"),
    (r"\b(fatigue|asthenia|severe tiredness)\b", "Fatigue", "General disorders and administration site conditions"),
    (r"\b(dry cough|persistent cough|cough)\b", "Cough", "Respiratory, thoracic and mediastinal disorders"),
    (r"\b(oedema|edema|ankle swelling|peripheral swelling)\b", "Oedema peripheral", "General disorders and administration site conditions"),
]

# Synthetic demo vignettes (zero real patient data)
DEMO_VIGNETTES: Dict[str, str] = {
    "Trastuzumab — Cardiotoxicity (Hospital Oncology)": (
        "Reported by hospital pharmacist: A 62-year-old female receiving Trastuzumab (Herceptin, 6 mg/kg IV q3w) "
        "for HER2+ breast cancer developed progressive dyspnoea and peripheral oedema 10 days after cycle 4. "
        "Echocardiography showed LVEF decreased from 64% baseline to 46% (ejection fraction decreased / cardiotoxicity). "
        "Patient was admitted for inpatient cardiology monitoring (hospitalization) and Trastuzumab was withheld."
    ),
    "Pembrolizumab — Immune-Mediated Pneumonitis": (
        "Reported by clinical oncologist: 58-year-old male treated with Pembrolizumab 200 mg IV every 3 weeks "
        "presented 6 weeks after initiating therapy with persistent dry cough, dyspnoea, and hypoxia. "
        "Chest CT confirmed grade 3 immune-mediated pneumonitis requiring hospitalization and systemic corticosteroids."
    ),
    "Semaglutide — Acute Pancreatitis & Dose Escalation": (
        "Reported by community pharmacist: 49-year-old female on Semaglutide 1.0 mg SC weekly (Ozempic) "
        "experienced severe nausea, vomiting, and acute epigastric pain 5 days after dose escalation. "
        "Emergency evaluation showed elevated lipase consistent with acute pancreatitis; patient was hospitalized "
        "and Semaglutide was discontinued."
    ),
    "Adalimumab — Injection Reaction & Pneumonia (Missing Batch #)": (
        "A 44-year-old male on Adalimumab 40 mg SC every 2 weeks reported injection site erythema and swelling "
        "followed 3 weeks later by fever, cough, and radiologically confirmed pneumonia requiring IV antibiotics."
    ),
}


@dataclass
class ICSRDraft:
    """Structured ICH E2B(R3)-aligned Individual Case Safety Report draft for human PV review."""

    generated_utc: str
    pii_warnings: List[str]
    patient_age: Optional[str]
    patient_sex: str
    reporter_type: str
    suspect_drugs: List[Dict[str, str]]
    onset_timing: Optional[str]
    batch_lot_present: bool
    extracted_reactions: List[Dict[str, str]]
    seriousness_criteria: List[str]
    is_serious: bool
    dechallenge_noted: bool
    valid_icsr_criteria: Dict[str, bool]
    is_minimally_valid_icsr: bool
    followup_questions: List[str]
    e2b_r3_json: Dict[str, Any] = field(default_factory=dict)


def detect_pii_warnings(narrative: str) -> List[str]:
    """Scan free text for potential GDPR / Swiss FADP personal identifiers."""
    warnings: List[str] = []
    if re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", narrative):
        warnings.append("Possible email address detected — remove personal contact details (GDPR Art. 5/9).")
    if re.search(r"(\+\d{1,3}[\s-]?)?(\(?\d{2,4}\)?[\s-]?){2,}\d{3,4}", narrative):
        # Avoid flagging dosage strings like "200 mg"
        if re.search(r"(\+359|\+41|\+43|\+49|\b08\d{8}\b|\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b)", narrative):
            warnings.append("Possible phone number detected — redact before saving or sending to any external API.")
    if re.search(r"\b\d{10}\b", narrative):
        warnings.append("10-digit numeric identifier detected (possible national ID / Bulgarian EGN) — redact immediately.")
    if re.search(r"\b(patient name|full name|dob|date of birth|egn)\s*[:=]", narrative, flags=re.IGNORECASE):
        warnings.append("Explicit patient identifier field (Name/DOB/EGN) detected — replace with age + sex only.")
    return warnings


def extract_icsr_draft(narrative: str, default_drug_inn: Optional[str] = None) -> ICSRDraft:
    """Deterministically structure a free-text ADR narrative into an ICH E2B(R3)-aligned draft."""
    text = narrative.strip()
    low = text.lower()

    pii_warnings = detect_pii_warnings(text)

    # 1. Patient age & sex
    age_match = re.search(r"\b(\d{1,3})[\s-]*(year[\s-]*old|yo|y/o|years old)\b", low)
    patient_age = f"{age_match.group(1)} years" if age_match else None

    if re.search(r"\b(female|woman|girl|mother)\b", low):
        patient_sex = "Female"
    elif re.search(r"\b(male|man|boy|father)\b", low):
        patient_sex = "Male"
    else:
        patient_sex = "Unknown"

    # 2. Reporter qualification
    if re.search(r"\b(pharmacist)\b", low):
        reporter_type = "Pharmacist (HCP)"
    elif re.search(r"\b(physician|doctor|oncologist|cardiologist|clinician|md)\b", low):
        reporter_type = "Physician (HCP)"
    elif re.search(r"\b(nurse)\b", low):
        reporter_type = "Other Health Professional"
    elif re.search(r"\b(patient reported|self-reported|consumer)\b", low):
        reporter_type = "Consumer / Patient"
    else:
        reporter_type = "Unspecified (Confirm Reporter)"

    # 3. Suspect medicinal products (matched against grounded catalog)
    suspect_drugs: List[Dict[str, str]] = []
    seen_inns = set()
    for spec in MONITORED_DRUGS.values():
        brand_tokens = [b.strip().replace("®", "").lower() for b in spec.brand.split("/")]
        if spec.inn.lower() in low or any(bt and bt in low for bt in brand_tokens):
            if spec.inn not in seen_inns:
                seen_inns.add(spec.inn)
                suspect_drugs.append(
                    {
                        "inn": spec.inn,
                        "brand": spec.brand,
                        "atc_code": spec.atc_code,
                        "drug_class": spec.drug_class,
                    }
                )
    if not suspect_drugs and default_drug_inn:
        suspect_drugs.append(
            {
                "inn": default_drug_inn.upper(),
                "brand": "User-specified",
                "atc_code": "Verify WHO-DD/ATC",
                "drug_class": "Suspect Medicinal Product",
            }
        )

    # 4. Onset / latency timing
    onset_match = re.search(
        r"\b(\d+\s*(?:minutes?|hours?|days?|weeks?|months?)\s*(?:after|post|following)[^.,;]*|after\s+cycle\s+\d+|within\s+\d+\s*(?:minutes?|hours?|days?)[^.,;]*)",
        low,
    )
    onset_timing = onset_match.group(1).strip() if onset_match else None

    # 5. Biologic batch/lot traceability (EU GVP Module VI requirement for biologicals!)
    batch_lot_present = bool(re.search(r"\b(batch|lot)\s*(number|no\.?|#|:)?\s*[a-z0-9-]{3,}", low))

    # 6. MedDRA-aligned reaction extraction
    extracted_reactions: List[Dict[str, str]] = []
    seen_pts = set()
    for pattern, pt, soc in MEDDRA_TERM_PATTERNS:
        m = re.search(pattern, low)
        if m and pt not in seen_pts:
            seen_pts.add(pt)
            extracted_reactions.append(
                {
                    "matched_phrase": m.group(0),
                    "meddra_pt_candidate": pt,
                    "meddra_soc": soc,
                }
            )

    # 7. ICH E2B(R3) seriousness criteria
    seriousness_criteria: List[str] = []
    if re.search(r"\b(death|fatal|died|expired)\b", low):
        seriousness_criteria.append("Death")
    if re.search(r"\b(life[- ]threatening|icu|intubat\w*|anaphylax\w*|cardiac arrest)\b", low):
        seriousness_criteria.append("Life-Threatening")
    if re.search(r"\b(hospitali[sz]\w*|admitted|inpatient)\b", low):
        seriousness_criteria.append("Hospitalization / Prolongation")
    if re.search(r"\b(disab\w*|permanent damage)\b", low):
        seriousness_criteria.append("Persistent or Significant Disability")
    if re.search(r"\b(pancreatitis|pneumonitis|cardiotox\w*|ejection fraction|perforation|cytokine release|tuberculosis|grade [34])\b", low):
        seriousness_criteria.append("Other Medically Important Condition (IME)")
    is_serious = len(seriousness_criteria) > 0

    # 8. Dechallenge check
    dechallenge_noted = bool(re.search(r"\b(withheld|discontinued|stopped|held|interrupted)\b", low))

    # 9. Minimum 4 Valid ICSR Criteria (ICH E2D / EMA GVP Module VI)
    valid_criteria = {
        "1. Identifiable Patient (Age/Sex)": bool(patient_age or patient_sex != "Unknown"),
        "2. Identifiable Reporter": reporter_type != "Unspecified (Confirm Reporter)",
        "3. Suspect Medicinal Product": len(suspect_drugs) > 0,
        "4. Adverse Reaction / Event": len(extracted_reactions) > 0,
    }
    is_valid = all(valid_criteria.values())

    # 10. Actionable PV Follow-up Questions
    followups: List[str] = []
    if not batch_lot_present:
        followups.append(
            "Mandatory for Biologics (EU GVP Module VI): Request exact brand name and **Batch / Lot Number** to support biological traceability."
        )
    if not valid_criteria["2. Identifiable Reporter"]:
        followups.append("Confirm reporter qualification (Physician / Pharmacist / Consumer) to meet minimum ICSR validity.")
    if not onset_timing:
        followups.append("Clarify exact drug start date and event onset date (time-to-onset) for WHO-UMC causality assessment.")
    followups.append(
        "Confirm clinical outcome (Recovered / Recovering / Not Recovered) and dechallenge/rechallenge response."
        if dechallenge_noted
        else "Confirm action taken with suspect drug (withdrawn, dose reduced, or continued) and patient outcome."
    )
    followups.append("Verify concomitant medications, relevant medical history, and baseline vs. event laboratory/imaging values.")

    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    e2b_json: Dict[str, Any] = {
        "ich_e2b_r3_draft": {
            "disclaimer": "NON-DIAGNOSTIC DRAFT FOR HUMAN PV OFFICER REVIEW ONLY. Verify MedDRA coding against licensed dictionary.",
            "timestamp_utc": now_utc,
            "minimum_valid_icsr": is_valid,
            "primary_source": {"reporter_qualification": reporter_type},
            "patient": {"age": patient_age or "Unknown", "sex": patient_sex},
            "suspect_products": suspect_drugs,
            "batch_lot_recorded": batch_lot_present,
            "reactions": extracted_reactions,
            "onset_timing_extracted": onset_timing or "Not specified",
            "seriousness": {
                "is_serious": is_serious,
                "criteria": seriousness_criteria,
                "expedited_reporting_hint": (
                    "Evaluate 15-calendar-day expedited reporting (or 7-day if fatal/life-threatening in clinical trials)."
                    if is_serious
                    else "Non-serious: evaluate routine 90-day EU reporting / aggregate PSUR."
                ),
            },
            "followup_queries": followups,
        }
    }

    return ICSRDraft(
        generated_utc=now_utc,
        pii_warnings=pii_warnings,
        patient_age=patient_age,
        patient_sex=patient_sex,
        reporter_type=reporter_type,
        suspect_drugs=suspect_drugs,
        onset_timing=onset_timing,
        batch_lot_present=batch_lot_present,
        extracted_reactions=extracted_reactions,
        seriousness_criteria=seriousness_criteria,
        is_serious=is_serious,
        dechallenge_noted=dechallenge_noted,
        valid_icsr_criteria=valid_criteria,
        is_minimally_valid_icsr=is_valid,
        followup_questions=followups,
        e2b_r3_json=e2b_json,
    )


def enrich_with_gemini(
    narrative: str,
    draft: ICSRDraft,
    api_key: str,
    language: str = "English",
) -> str:
    """Optional grounded Gemini API review assistant (blocked automatically if PII is detected)."""
    if draft.pii_warnings:
        raise ValueError(
            "External AI enrichment blocked by GDPR guardrail because potential personal identifiers (PII) were detected in the narrative."
        )

    prompt = f"""
You are a Pharmacovigilance (Drug Safety) case-processing assistant supporting a licensed pharmacist.
Review ONLY the anonymized narrative and deterministic draft below. Do NOT invent labs, dates, doses, or diagnoses.

Anonymized narrative:
{narrative}

Deterministic E2B(R3) draft:
{draft.e2b_r3_json}

Provide a concise structured review in {language}:
1. **WHO-UMC Causality Assessment Guide** (list key supporting factors and missing evidence needed to classify Certain / Probable / Possible — do NOT make an unverified final clinical diagnosis).
2. **High-Priority Reporter Follow-Up Checklist** (3 crisp bullets, including biologic batch/lot traceability if missing).
3. **MedDRA Coding & Seriousness QC Notes** (flag any nuance a Drug Safety Officer should verify before Argus/EudraVigilance entry).
"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key.strip()}"
    resp = requests.post(
        url,
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=25,
    )
    resp.raise_for_status()
    payload = resp.json()
    return payload["candidates"][0]["content"]["parts"][0]["text"]
