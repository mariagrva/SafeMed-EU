# BioVigilance — Biologics & GLP-1 Pharmacovigilance Signal Detection & ICH E2B(R3) Case-Intake Workbench

**BioVigilance** is an interactive Python pharmacovigilance (drug safety) workbench designed as the clinical/post-market companion to **mAbSight** (3D antibody developability & LC-MS peptide mapping). Together, the two projects cover the full biologic drug lifecycle—from structural characterization in R&D to post-marketing safety surveillance.

---

## Key Capabilities

1. **Live openFDA FAERS Disproportionality Engine (`ROR`, `PRR`, `Yates χ²`, `WHO-UMC IC`):**
   - Pulls live real-world spontaneous adverse event counts from `api.fda.gov/drug/event.json` (with transparent local caching).
   - Evaluates the exact **5 therapeutic antibodies analyzed in mAbSight** (**Trastuzumab**, **Pembrolizumab**, **Adalimumab**, **Bevacizumab**, **Rituximab**) plus **GLP-1 agonists** (**Semaglutide**, **Tirzepatide**) and **any custom drug INN**.
   - Builds exact **2×2 contingency tables (`a, b, c, d`)** against the full FAERS background (~18M+ reports) and applies **EMA EudraVigilance ROR** (`a ≥ 3`, `95% CI lower > 1.0`) and **Evans PRR** (`PRR ≥ 2.0`, `χ² ≥ 4.0`) signal criteria.
   - Visualizes signals in an interactive **Log-Scale ROR Forest Plot** and cross-references live **FDA Drug Shortages** (`/drug/shortages.json`).
2. **Human-in-the-Loop ICH E2B(R3) ADR Case-Intake Studio:**
   - Parses unstructured pharmacist/clinician ADR narratives into structured **ICH E2B(R3)-aligned JSON drafts** (100% free & deterministic—no API key required; optional Gemini API review in English or Bulgarian).
   - Automatically verifies the **4 Minimum Valid ICSR Criteria (ICH E2D / EMA GVP Module VI)**, **ICH E2B Seriousness Criteria**, and **mandatory Biological Medicinal Product Batch/Lot Number traceability**.
3. **Built-in GDPR / EU MDR / AI Act Governance:**
   - Client-side **PII guardrail** blocks external LLM transmission if emails, phone numbers, DOBs, or 10-digit national IDs/EGNs are detected.
   - Accompanied by a dedicated [SAFETY_AND_REGULATORY.md](SAFETY_AND_REGULATORY.md) compliance memo.

---

## Quick Start

```bash
# 1. Create virtual environment & install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Run unit & pharmacovigilance statistics tests
PYTHONPATH=src pytest -v

# 3. Launch the interactive dashboard
streamlit run app.py
```

---

## Project Structure

```text
biovigilance-pv/
├── app.py                         # Interactive 4-tab Streamlit PV dashboard
├── SAFETY_AND_REGULATORY.md       # EU MDR, EU AI Act, GDPR & PV limitations memo
├── requirements.txt
├── data/cache/                    # Cached openFDA JSON responses
├── src/biovigilance/
│   ├── catalog.py                 # 5 mAbs + 2 GLP-1s with ATC codes & SmPC benchmarks
│   ├── signals.py                 # Exact 2x2 ROR (95% CI), PRR, Yates Chi2 & WHO-UMC IC
│   ├── openfda_client.py          # Live openFDA FAERS & Drug Shortages client
│   └── case_intake.py             # ICH E2B(R3) structurer, PII guardrail & Gemini helper
└── tests/
    └── test_biovigilance.py       # Statistical accuracy, PII guardrail & E2B tests
```
