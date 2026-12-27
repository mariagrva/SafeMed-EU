# Safety, Regulatory & Data Privacy Assessment — BioVigilance

This document outlines the regulatory boundary, privacy controls, and epidemiological guardrails designed into **BioVigilance** under **EU MDR (2017/745)**, **Swissmedic**, the **EU AI Act**, **EMA GVP Module VI**, and **GDPR / Swiss FADP**.

---

## 1. EU MDR (2017/745) & Swissmedic Qualification (Non-SaMD Positioning)

Under **EU MDR 2017/745 (MDCG 2019-11)** and Swissmedic guidance, software qualifies as Medical Device Software (**MDSW / SaMD**) if it performs clinical actions beyond storage, archival, communication, or simple search—such as diagnosing patients, recommending patient-specific treatments, or calculating doses.

**BioVigilance is intentionally architected outside MDSW scope:**
- **Population-Level Signal Triage Only:** Disproportionality metrics (`ROR`, `PRR`, `χ²`, `IC`) operate exclusively on public, de-identified aggregate counts from the openFDA FAERS API.
- **Administrative Structuring Assistant (Human-in-the-Loop):** The ICH E2B(R3) intake studio assists pharmacists and PV associates in checking minimum valid ICSR fields, flagging missing biologic batch/lot numbers, and structuring draft narratives. Final MedDRA coding, seriousness assessment, causality grading (WHO-UMC), and regulatory submission (EudraVigilance / Argus) remain strictly under the authority of a qualified Drug Safety Officer.

---

## 2. EU AI Act & Anti-Hallucination Safeguards

- **Deterministic Core First:** All core extraction (age, sex, suspect drug ATC mapping, seriousness keywords, 4 minimum ICSR criteria, and EU GVP biologic batch/lot verification) runs via transparent, auditable deterministic rules—eliminating black-box hallucination risks.
- **Grounded Optional LLM Layer:** Optional Gemini narrative review is strictly constrained to the provided anonymized text and deterministic draft, explicitly prohibited from inventing laboratory results, doses, or diagnoses, and clearly labeled as a non-authoritative QC aid.

---

## 3. GDPR & Swiss FADP Data Privacy Architecture

- **Zero Patient Database / Zero Persistence:** The application stores no personal health information. Local caching (`data/cache/`) stores only public aggregate counts from `api.fda.gov`.
- **Automated PII Guardrail (`detect_pii_warnings`):** Before any optional external LLM call is permitted, the narrative is scanned for emails, phone numbers (EU/CH/BG formats), explicit Name/DOB headers, and 10-digit national IDs (e.g., Bulgarian EGN). If any potential identifier is detected, external API transmission is **programmatically blocked**.

---

## 4. Pharmacovigilance Scientific Limitations

Every output screen explicitly reminds users that spontaneous reporting databases (**FAERS / EudraVigilance**):
1. **Cannot establish causality** or true clinical incidence rates (missing denominator of exposed patients).
2. Contain **duplicate reports**, **unverified consumer submissions**, and **confounding by indication** (especially in oncology biologics).
3. Exhibit **Weber effect** and **media notoriety bias** (prominent in GLP-1 receptor agonists).
4. Require clinical case-series validation and EU **EudraVigilance** cross-checking prior to signal confirmation.
