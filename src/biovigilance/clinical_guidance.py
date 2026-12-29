"""Evidence-based pharmacist patient counseling, precautions, and preventive OTC/supplement guidance."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class ExampleMedicine:
    """Quick-select example medicine configuration."""

    key: str
    display_name: str
    search_term: str
    inn: str
    brand_aliases: List[str]
    route_filter: str | None
    prefer_atc_prefix: str
    dosage_form_note: str


# Exactly the 2 requested quick-select examples (all others searched manually)
EXAMPLE_MEDICINES: Dict[str, ExampleMedicine] = {
    "Semaglutide (Ozempic / Wegovy / Rybelsus)": ExampleMedicine(
        key="Semaglutide (Ozempic / Wegovy / Rybelsus)",
        display_name="Semaglutide",
        search_term="SEMAGLUTIDE",
        inn="semaglutide",
        brand_aliases=["OZEMPIC", "WEGOVY", "RYBELSUS", "SEMAGLUTIDE"],
        route_filter=None,
        prefer_atc_prefix="A10BJ",
        dosage_form_note="GLP-1 receptor agonist (SC pre-filled pen / oral tablet) • EMA ATC: A10BJ06",
    ),
    "Tacrolimus Cream / Ointment (Protopic)": ExampleMedicine(
        key="Tacrolimus Cream / Ointment (Protopic)",
        display_name="Tacrolimus Topical (Protopic®)",
        search_term="TACROLIMUS",
        inn="tacrolimus",
        brand_aliases=["PROTOPIC"],
        route_filter="TOPICAL",
        prefer_atc_prefix="D11AH",
        dosage_form_note="Topical calcineurin inhibitor (0.03% / 0.1% ointment; commonly asked for as 'tacrolimus cream') • EMA ATC: D11AH01",
    ),
}


# Curated SmPC-aligned pharmacist counseling tables for key medicines
DRUG_SPECIFIC_GUIDANCE: Dict[str, List[Dict[str, str]]] = {
    "SEMAGLUTIDE": [
        {
            "Side Effect / Risk": "Nausea, Vomiting & Early Satiety",
            "Pharmacist Precaution & Counseling": (
                "Follow slow 4-week dose escalation; eat smaller, bland, low-fat meals and stop eating at first fullness. "
                "Avoid lying flat immediately after meals or consuming greasy/spicy foods."
            ),
            "Preventive / Supportive OTC & Supplements": (
                "Ginger lozenges/tea or peppermint tea for mild nausea; cold/clear sips between meals. "
                "Short-term OTC antiemetic only if advised by prescriber/pharmacist."
            ),
            "Red Flag (Refer to Doctor)": "Persistent vomiting >24–48 h or inability to keep fluids down.",
        },
        {
            "Side Effect / Risk": "Diarrhoea, Dehydration & Acute Kidney Injury",
            "Pharmacist Precaution & Counseling": (
                "Proactively counsel high fluid intake (2–2.5 L/day unless fluid-restricted), especially in older adults "
                "or patients also taking diuretics, ACE inhibitors/ARBs, or SGLT2 inhibitors ('sick-day rules')."
            ),
            "Preventive / Supportive OTC & Supplements": (
                "Oral Rehydration Salts (electrolyte sachets: Na⁺/K⁺/glucose) at first sign of vomiting or watery diarrhoea."
            ),
            "Red Flag (Refer to Doctor)": "Dark/absent urine, dizziness on standing, or worsening renal function.",
        },
        {
            "Side Effect / Risk": "Constipation & Delayed Gastric Emptying",
            "Pharmacist Precaution & Counseling": (
                "GLP-1 slows GI motility; advise regular hydration, gradual dietary fiber increase, and daily walking."
            ),
            "Preventive / Supportive OTC & Supplements": (
                "Osmotic laxative (Macrogol / PEG 3350) or gentle soluble fiber (psyllium husk with plenty of water); "
                "magnesium citrate/oxide if kidney function is normal."
            ),
            "Red Flag (Refer to Doctor)": "Severe abdominal distension, absent bowel movements + vomiting (obstruction risk).",
        },
        {
            "Side Effect / Risk": "Rapid Weight Loss — Lean Mass & Micronutrient Gaps",
            "Pharmacist Precaution & Counseling": (
                "Marked appetite suppression can reduce protein and micronutrient intake; encourage protein-first meals "
                "and resistance exercise."
            ),
            "Preventive / Supportive OTC & Supplements": (
                "Daily balanced multivitamin, Vitamin D3, and Vitamin B12 check (especially if co-prescribed Metformin); "
                "whey or plant protein supplement if daily protein intake is low."
            ),
            "Red Flag (Refer to Doctor)": "Marked weakness, fatigue, or unexplained neuropathy/hair loss.",
        },
        {
            "Side Effect / Risk": "Acute Pancreatitis / Gallbladder Events (Serious)",
            "Pharmacist Precaution & Counseling": (
                "Educate every patient at first dispensing on classic pancreatitis warning signs and advise holding the next "
                "injection until medically assessed if symptoms occur."
            ),
            "Preventive / Supportive OTC & Supplements": (
                "No OTC supplement prevents pancreatitis — clinical vigilance and avoiding binge alcohol / extreme high-fat meals are essential."
            ),
            "Red Flag (Refer to Doctor)": "Severe, persistent upper-abdominal pain radiating to the back ± vomiting (urgent ER referral).",
        },
    ],
    "TACROLIMUS_TOPICAL": [
        {
            "Side Effect / Risk": "Application-Site Burning, Stinging & Erythema",
            "Pharmacist Precaution & Counseling": (
                "Reassure patient this is very common in the first 3–7 days and usually fades as skin inflammation heals. "
                "Apply a thin layer ONLY onto completely dry skin (wait 15–20 min after bathing); never apply under occlusive bandages."
            ),
            "Preventive / Supportive OTC & Supplements": (
                "Chilling the tube slightly in the refrigerator (not frozen) can soothe stinging; apply a fragrance-free "
                "barrier emollient (ceramides / panthenol) at least 2 hours before or after Tacrolimus."
            ),
            "Red Flag (Refer to Doctor)": "Severe worsening pain, blistering, or burning lasting >1–2 weeks.",
        },
        {
            "Side Effect / Risk": "Pruritus (Itching) & Skin Barrier Dryness",
            "Pharmacist Precaution & Counseling": (
                "Use gentle soap-free syndet cleansers and lukewarm (not hot) showers; do not mix emollients simultaneously "
                "on top of Tacrolimus within 2 hours to avoid diluting absorption."
            ),
            "Preventive / Supportive OTC & Supplements": (
                "Daily lipid-rich, fragrance-free atopic emollients (ceramides, glycerin, colloidal oatmeal, niacinamide); "
                "oral non-sedating antihistamine (e.g., cetirizine/loratadine) if night-time itch disrupts sleep."
            ),
            "Red Flag (Refer to Doctor)": "Generalized rash/urticaria or signs of systemic hypersensitivity.",
        },
        {
            "Side Effect / Risk": "Photosensitivity & UV Skin Risk (EMA SmPC Precaution)",
            "Pharmacist Precaution & Counseling": (
                "Minimize direct sun exposure and avoid tanning beds or UV phototherapy while using topical Tacrolimus."
            ),
            "Preventive / Supportive OTC & Supplements": (
                "Daily broad-spectrum SPF 50+ sunscreen (mineral zinc oxide / titanium dioxide is best tolerated on eczema-prone skin) "
                "and protective clothing."
            ),
            "Red Flag (Refer to Doctor)": "New or changing pigmented lesions, non-healing sores, or severe sunburn.",
        },
        {
            "Side Effect / Risk": "Alcohol-Induced Facial Flushing / Warmth",
            "Pharmacist Precaution & Counseling": (
                "Warn patients beforehand that even small amounts of alcohol can trigger sudden redness, warmth, or stinging "
                "on treated facial skin within minutes (harmless local vasodilatory reaction)."
            ),
            "Preventive / Supportive OTC & Supplements": (
                "Avoid alcohol around application times; cool damp compress eases flushing rapidly."
            ),
            "Red Flag (Refer to Doctor)": "Flushing accompanied by lip/tongue swelling or breathing difficulty (anaphylaxis).",
        },
        {
            "Side Effect / Risk": "Local Skin Infections (Herpes Simplex / Folliculitis)",
            "Pharmacist Precaution & Counseling": (
                "Do NOT apply Tacrolimus onto actively infected, oozing, or crusted skin lesions; wash hands before and after "
                "applying (unless hands are the treated area)."
            ),
            "Preventive / Supportive OTC & Supplements": (
                "Support skin barrier with clean single-use or pump emollients (avoid dipping fingers into open jars)."
            ),
            "Red Flag (Refer to Doctor)": "Yellow honey-colored crusting, pus, fever, or painful clustered blisters (eczema herpeticum -> urgent referral).",
        },
    ],
    "METFORMIN": [
        {
            "Side Effect / Risk": "GI Upset (Nausea, Diarrhoea, Cramping)",
            "Pharmacist Precaution & Counseling": "Always take with or immediately after meals; ask prescriber about Extended-Release (XR) formulation if GI intolerance persists.",
            "Preventive / Supportive OTC & Supplements": "Gradual dose titration; oral hydration if loose stools occur.",
            "Red Flag (Refer to Doctor)": "Severe vomiting/dehydration or unexplained rapid breathing/malaise (lactic acidosis risk).",
        },
        {
            "Side Effect / Risk": "Vitamin B12 Deficiency (Long-Term Use)",
            "Pharmacist Precaution & Counseling": "EMA SmPC highlights reduced B12 absorption with higher doses and long-term therapy; suggest periodic serum B12 checks.",
            "Preventive / Supportive OTC & Supplements": "Vitamin B12 supplement (cyanocobalamin or methylcobalamin) when deficiency or low-normal levels are confirmed.",
            "Red Flag (Refer to Doctor)": "Tingling/numbness in feet or hands (peripheral neuropathy) or anemia symptoms.",
        },
    ],
    "AMOXICILLIN": [
        {
            "Side Effect / Risk": "Antibiotic-Associated Diarrhoea & Dysbiosis",
            "Pharmacist Precaution & Counseling": "Complete the prescribed course; take with food if mild stomach upset occurs and maintain hydration.",
            "Preventive / Supportive OTC & Supplements": "Evidence-based probiotic (Saccharomyces boulardii or Lactobacillus rhamnosus GG) taken 2 hours apart from antibiotic doses, continuing 5–7 days after finishing.",
            "Red Flag (Refer to Doctor)": "Severe watery/bloody diarrhoea or fever (evaluate for C. difficile).",
        },
        {
            "Side Effect / Risk": "Penicillin Hypersensitivity / Rash",
            "Pharmacist Precaution & Counseling": "Screen penicillin/beta-lactam allergy before dispensing; distinguish mild delayed rash from urticaria/anaphylaxis.",
            "Preventive / Supportive OTC & Supplements": "Do NOT self-treat spreading hives without medical evaluation.",
            "Red Flag (Refer to Doctor)": "Hives, facial/throat swelling, wheezing, or blistering mucosal rash (stop immediately & seek emergency care).",
        },
    ],
    "PARACETAMOL": [
        {
            "Side Effect / Risk": "Hepatotoxicity / Accidental Overdose (Critical)",
            "Pharmacist Precaution & Counseling": (
                "Strictly verify total daily dose does not exceed 4 g/day in healthy adults (≤2–3 g/day in low body weight <50 kg, "
                "chronic alcohol use, malnutrition, or liver disease). Actively screen OTC cold/flu sachets (e.g., Theraflu, Coldrex, Fervex) "
                "for hidden duplicate paracetamol."
            ),
            "Preventive / Supportive OTC & Supplements": (
                "Use a single-ingredient paracetamol product instead of multi-ingredient cold powders; keep a written dosing schedule "
                "(minimum 4–6 hours between doses). Avoid alcohol during therapy."
            ),
            "Red Flag (Refer to Doctor)": "Suspected overdose (even if feeling well initially — urgent ER for N-acetylcysteine), yellowing of eyes/skin, dark urine, or right upper-abdominal pain.",
        },
        {
            "Side Effect / Risk": "Severe Skin Reactions (Rare — SJS / TEN / AGEP)",
            "Pharmacist Precaution & Counseling": (
                "EMA/PRAC warns of rare but serious cutaneous reactions even after prior uneventful use; counsel patients to stop "
                "paracetamol immediately at the first sign of a new rash or mucosal blisters."
            ),
            "Preventive / Supportive OTC & Supplements": (
                "Do not attempt to mask a drug-induced blistering rash with OTC creams; switch to an alternative analgesic only under medical advice."
            ),
            "Red Flag (Refer to Doctor)": "Spreading red rash, skin peeling, mouth/eye sores, or fever (immediate emergency care).",
        },
        {
            "Side Effect / Risk": "Hidden Sodium Load in Effervescent Formulations",
            "Pharmacist Precaution & Counseling": (
                "Effervescent paracetamol tablets can contain ~350–500 mg sodium per tablet; recommend standard film-coated tablets "
                "for patients with hypertension, heart failure, or renal impairment."
            ),
            "Preventive / Supportive OTC & Supplements": (
                "Choose standard low-sodium tablets/caplets over effervescent tablets for hypertensive or cardiac patients."
            ),
            "Red Flag (Refer to Doctor)": "Worsening ankle swelling, shortness of breath, or blood pressure spikes.",
        },
    ],
    "ACETAMINOPHEN": [
        {
            "Side Effect / Risk": "Hepatotoxicity / Accidental Overdose (Critical)",
            "Pharmacist Precaution & Counseling": (
                "Strictly verify total daily dose does not exceed 4 g/day in healthy adults (≤2–3 g/day in low body weight <50 kg, "
                "chronic alcohol use, or liver disease). Screen OTC cold/flu remedies for duplicate acetaminophen/paracetamol."
            ),
            "Preventive / Supportive OTC & Supplements": (
                "Prefer single-ingredient tablets over combination cold powders; space doses by at least 4–6 hours and avoid alcohol."
            ),
            "Red Flag (Refer to Doctor)": "Suspected overdose (urgent ER for N-acetylcysteine), jaundice, dark urine, or right upper-abdominal pain.",
        },
    ],
    "IBUPROFEN": [
        {
            "Side Effect / Risk": "Gastric Irritation, Dyspepsia & GI Bleed",
            "Pharmacist Precaution & Counseling": "Take at the lowest effective dose for the shortest duration, strictly with food and a full glass of water; avoid combining with other NSAIDs or alcohol.",
            "Preventive / Supportive OTC & Supplements": "For patients with GI risk factors (age >65, prior ulcer, steroids/anticoagulants), discuss gastroprotection (e.g., PPI like pantoprazole/omeprazole) with prescriber.",
            "Red Flag (Refer to Doctor)": "Black tarry stools, vomiting blood, or severe epigastric pain.",
        },
    ],
    "ATORVASTATIN": [
        {
            "Side Effect / Risk": "Muscle Aches (Myalgia) & Drug Interactions",
            "Pharmacist Precaution & Counseling": "Avoid large quantities of grapefruit juice (CYP3A4 inhibition increases statin exposure); check interacting drugs (macrolides, azoles).",
            "Preventive / Supportive OTC & Supplements": "Coenzyme Q10 (CoQ10) is sometimes trialed for mild statin-associated muscle symptoms (evidence is mixed — never stop statin without prescriber advice); check Vitamin D levels.",
            "Red Flag (Refer to Doctor)": "Severe unexplained muscle pain/weakness with dark tea-colored urine (rhabdomyolysis -> urgent referral).",
        },
    ],
}

# Fallback MedDRA Preferred Term -> Pharmacist Counseling & Preventive Adjuncts (works for ANY manually searched drug!)
MEDDRA_COUNSELING_MAP: List[tuple[tuple[str, ...], Dict[str, str]]] = [
    (
        ("nausea", "vomiting"),
        {
            "Side Effect / Risk": "Nausea / Vomiting",
            "Pharmacist Precaution & Counseling": "Advise small, bland, low-fat meals, slow hydration between meals, and confirm whether the medicine should be taken with food or at bedtime.",
            "Preventive / Supportive OTC & Supplements": "Oral Rehydration Salts (electrolytes) if vomiting occurs; ginger extract/tea for mild nausea (check anticoagulant interactions).",
            "Red Flag (Refer to Doctor)": "Unable to keep fluids down >24 h, blood in vomit, or signs of dehydration.",
        },
    ),
    (
        ("diarrhoea", "diarrhea", "colitis"),
        {
            "Side Effect / Risk": "Diarrhoea / GI Fluid Loss",
            "Pharmacist Precaution & Counseling": "Prioritize fluid and electrolyte replacement; review whether the medicine is an antibiotic, biologic, or oncology agent before suggesting antimotility agents.",
            "Preventive / Supportive OTC & Supplements": "Oral Rehydration Salts (WHO formula); Saccharomyces boulardii or Lactobacillus rhamnosus GG probiotic if antibiotic-related.",
            "Red Flag (Refer to Doctor)": "Bloody stools, fever >38.5 °C, >6 stools/day, or severe abdominal cramping.",
        },
    ),
    (
        ("constipation",),
        {
            "Side Effect / Risk": "Constipation",
            "Pharmacist Precaution & Counseling": "Increase daily fluid intake, dietary fiber gradually, and physical activity.",
            "Preventive / Supportive OTC & Supplements": "Osmotic laxative (Macrogol / PEG 3350) or psyllium fiber taken with a full glass of water.",
            "Red Flag (Refer to Doctor)": "Severe abdominal pain, vomiting, or no bowel movement for >5 days.",
        },
    ),
    (
        ("rash", "erythema", "pruritus", "eczema", "urticaria", "dermatitis", "skin"),
        {
            "Side Effect / Risk": "Skin Rash, Erythema or Pruritus",
            "Pharmacist Precaution & Counseling": "Assess onset timing, extent, and systemic symptoms; advise lukewarm bathing, fragrance-free skincare, and sun protection.",
            "Preventive / Supportive OTC & Supplements": "Fragrance-free barrier emollient (ceramides/panthenol) and broad-spectrum SPF 50+; non-sedating OTC antihistamine for mild localized itch if appropriate.",
            "Red Flag (Refer to Doctor)": "Mucosal blisters, fever, facial swelling, or rapidly spreading hives (stop drug & seek urgent care).",
        },
    ),
    (
        ("headache", "dizziness", "somnolence"),
        {
            "Side Effect / Risk": "Headache / Dizziness",
            "Pharmacist Precaution & Counseling": "Advise rising slowly from sitting/lying positions, staying hydrated, and avoiding driving or operating machinery until individual response is known.",
            "Preventive / Supportive OTC & Supplements": "Adequate hydration; verify blood pressure and blood glucose if dizzy; simple analgesic (e.g., paracetamol) only if compatible with regimen.",
            "Red Flag (Refer to Doctor)": "Sudden severe 'thunderclap' headache, fainting, vision loss, or neurological weakness.",
        },
    ),
    (
        ("hypertension", "blood pressure"),
        {
            "Side Effect / Risk": "Elevated Blood Pressure / Hypertension",
            "Pharmacist Precaution & Counseling": "Recommend home blood pressure monitoring log (morning/evening), limiting sodium intake, and avoiding OTC decongestants (pseudoephedrine) or chronic NSAIDs.",
            "Preventive / Supportive OTC & Supplements": "Validated upper-arm home BP monitor + dietary potassium/DASH counseling (check kidney function & ACEi/ARB first).",
            "Red Flag (Refer to Doctor)": "BP ≥180/120 mmHg, chest pain, severe headache, or visual disturbances.",
        },
    ),
    (
        ("hypoglycaemia", "blood glucose decreased"),
        {
            "Side Effect / Risk": "Hypoglycaemia (Low Blood Sugar)",
            "Pharmacist Precaution & Counseling": "Educate on early symptoms (sweating, tremor, confusion) and never skipping meals — especially if combined with insulin or sulfonylureas.",
            "Preventive / Supportive OTC & Supplements": "Always carry 15 g fast-acting glucose tablets/gel ('Rule of 15': recheck glucose after 15 minutes).",
            "Red Flag (Refer to Doctor)": "Recurrent glucose <3.9 mmol/L (<70 mg/dL) or confusion/loss of consciousness.",
        },
    ),
    (
        ("injection site", "application site", "infusion"),
        {
            "Side Effect / Risk": "Injection / Application Site Reaction",
            "Pharmacist Precaution & Counseling": "For SC pens: let medication warm to room temperature (15–30 min), rotate injection sites weekly, and avoid bruised/scarred skin.",
            "Preventive / Supportive OTC & Supplements": "Cool compress after injection; gentle fragrance-free soothing cream for mild local redness.",
            "Red Flag (Refer to Doctor)": "Spreading warmth/pus (cellulitis), fever, or generalized wheezing/swelling.",
        },
    ),
    (
        ("pneumonia", "infection", "herpes", "sepsis", "neutropenia"),
        {
            "Side Effect / Risk": "Infection Risk / Immunosuppression",
            "Pharmacist Precaution & Counseling": "Counsel hand hygiene, staying up to date on non-live vaccinations (influenza, pneumococcal, COVID-19) per EMA/national guidelines, and avoiding live vaccines if immunosuppressed.",
            "Preventive / Supportive OTC & Supplements": "Vitamin D supplementation if deficient; digital thermometer at home for early fever checks.",
            "Red Flag (Refer to Doctor)": "Fever ≥38.0 °C, chills, persistent productive cough, or worsening fatigue (urgent medical review).",
        },
    ),
    (
        ("acute kidney", "renal", "dehydration"),
        {
            "Side Effect / Risk": "Dehydration / Renal Strain",
            "Pharmacist Precaution & Counseling": "Maintain daily hydration and review 'sick-day rules' if taking nephrotoxic co-medications (NSAIDs, diuretics, ACEi/ARBs).",
            "Preventive / Supportive OTC & Supplements": "Oral Rehydration Salts during intercurrent GI illness; avoid OTC NSAIDs.",
            "Red Flag (Refer to Doctor)": "Markedly reduced urine output, leg swelling, or confusion.",
        },
    ),
    (
        ("fatigue", "asthenia", "malaise"),
        {
            "Side Effect / Risk": "Fatigue / Asthenia",
            "Pharmacist Precaution & Counseling": "Review dosing time (evening vs. morning), sleep hygiene, hydration, and potential drug-induced anemia or thyroid changes.",
            "Preventive / Supportive OTC & Supplements": "Check baseline iron, ferritin, Vitamin B12, Vitamin D, and TSH before starting supplements.",
            "Red Flag (Refer to Doctor)": "Severe worsening exhaustion, shortness of breath, or unexplained weight loss.",
        },
    ),
    (
        ("ejection fraction", "cardiotoxicity", "cardiac failure"),
        {
            "Side Effect / Risk": "Cardiac Function Monitoring (LVEF / Fluid Retention)",
            "Pharmacist Precaution & Counseling": "Ensure scheduled echocardiography/LVEF checks are maintained; counsel patients to report new shortness of breath, orthopnoea, or rapid ankle swelling early.",
            "Preventive / Supportive OTC & Supplements": "Avoid high-sodium OTC effervescent tablets and OTC NSAIDs (fluid retention risk).",
            "Red Flag (Refer to Doctor)": "New/worsening shortness of breath, chest pain, or rapid ankle/leg swelling (urgent cardiology/oncology contact).",
        },
    ),
    (
        ("dyspnoea", "pneumonitis", "bronchospasm"),
        {
            "Side Effect / Risk": "Shortness of Breath (Dyspnoea) / Respiratory Symptoms",
            "Pharmacist Precaution & Counseling": "Assess whether dyspnoea started acutely after dosing (possible hypersensitivity/bronchospasm) or gradually (pulmonary toxicity or underlying condition).",
            "Preventive / Supportive OTC & Supplements": "Verify inhaler technique if patient has asthma/COPD; avoid OTC sedatives that depress respiration.",
            "Red Flag (Refer to Doctor)": "Sudden breathing difficulty, wheezing, chest tightness, or blue lips (immediate emergency care).",
        },
    ),
]


def get_pharmacist_guidance(
    search_term: str,
    observed_meddra_pts: List[str],
    is_topical: bool = False,
) -> List[Dict[str, str]]:
    """Return drug-specific EMA SmPC counseling if available, enriched with live MedDRA-matched precautions."""
    q = search_term.strip().upper()
    rows: List[Dict[str, str]] = []
    seen_titles = set()

    # 1. Curated medicine-specific SmPC guidance
    lookup_key = "TACROLIMUS_TOPICAL" if ("TACROLIMUS" in q and is_topical) or "PROTOPIC" in q else q
    for k, guide_list in DRUG_SPECIFIC_GUIDANCE.items():
        if k == lookup_key or (k in q and k != "TACROLIMUS_TOPICAL"):
            for item in guide_list:
                rows.append(item)
                seen_titles.add(item["Side Effect / Risk"])

    # 2. Match additional live observed MedDRA Preferred Terms (powers ANY manually searched medicine!)
    if len(rows) < 5:
        for pt in observed_meddra_pts:
            pt_low = pt.lower()
            for keywords, advice in MEDDRA_COUNSELING_MAP:
                if any(kw in pt_low for kw in keywords):
                    if advice["Side Effect / Risk"] not in seen_titles:
                        rows.append(advice)
                        seen_titles.add(advice["Side Effect / Risk"])
                    break
            if len(rows) >= 6:
                break

    # 3. Always provide baseline safe pharmacy counseling if nothing specific matched
    if not rows:
        rows.append(
            {
                "Side Effect / Risk": "General ADR Monitoring & Adherence",
                "Pharmacist Precaution & Counseling": (
                    "Review exact dosing schedule, food/alcohol interactions, and concomitant medications against the official EMA SmPC "
                    "before dispensing; encourage patients to report any unexpected reactions to their pharmacist or national agency (BDA / ИАЛ)."
                ),
                "Preventive / Supportive OTC & Supplements": (
                    "Confirm patient allergies, renal/hepatic function, and drug–supplement interactions before adding any OTC product."
                ),
                "Red Flag (Refer to Doctor)": "Signs of allergic reaction (swelling, breathing difficulty, severe rash) or sudden organ symptoms.",
            }
        )

    return rows
