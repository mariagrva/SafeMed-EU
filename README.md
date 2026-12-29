# BioVigilance EU — EMA / MedDRA Safety, Pharmacist Precautions & Bulgaria Shortages

An interactive Python pharmacovigilance and clinical pharmacy web app built around **European Medicines Agency (EMA)** open data, **MedDRA-coded EU/EEA adverse drug reactions**, **evidence-based pharmacist counseling**, and **past-6-month Bulgaria/EU supply shortages**.

## Features
1. **Any Medicine Search + 2 Built-In Examples:** Includes quick examples for **Semaglutide (Ozempic/Wegovy/Rybelsus)** and **Tacrolimus cream/ointment (Protopic®)**, plus manual search for any medicine by INN or EU brand name.
2. **Official EMA Medicines Register Integration:** Pulls live EU authorisation status, ATC code, active substance, and EPAR link from EMA's public medicines JSON feed.
3. **EU/EEA MedDRA ADRs & Seriousness Tables:** Displays top reported MedDRA Preferred Terms, System Organ Classes (SOC), per-reaction seriousness %, full ICH E2B seriousness breakdown, and top reporting EU/EEA countries (with optional upload of official `adrreports.eu` EudraVigilance CSV exports).
4. **Pharmacist Precautions & Preventive Supplements / OTC Guide:** Actionable counseling points, supportive OTC/supplement options, and doctor referral red flags tailored to each medicine and its observed MedDRA side effects.
5. **Bulgaria & EU Shortages (Past 6 Months):** Queries live EMA EU shortages filtered to the past 6 months (leaving the table cleanly empty if no recent shortages exist) and supports uploading weekly Bulgarian **BDA / SESPA (Art. 217в)** shortage lists.

## Quick Start
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=src pytest -v
streamlit run app.py
```
