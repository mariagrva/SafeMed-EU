"""BioVigilance (Clean 1-Page Edition): Simple Biologics & GLP-1 Pharmacovigilance Explorer."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from biovigilance.case_intake import DEMO_VIGNETTES, extract_icsr_draft
from biovigilance.catalog import MONITORED_DRUGS, MonitoredDrug
from biovigilance.openfda_client import DrugSafetyProfile, fetch_drug_safety_profile

CACHE_DIR = Path(__file__).resolve().parent / "data" / "cache"

st.set_page_config(page_title="BioVigilance • Simple Pharmacovigilance Explorer", page_icon="🛡️", layout="wide")


@st.cache_data(show_spinner="Fetching live FDA FAERS safety data...")
def load_profile(inn: str, expected: tuple[str, ...]) -> DrugSafetyProfile:
    return fetch_drug_safety_profile(
        drug_inn=inn,
        cache_dir=CACHE_DIR,
        top_n_reactions=10,
        expected_label_signals=list(expected),
    )


def _badge(tier: str) -> str:
    if "Strong" in tier:
        return "🔴 Strong Signal"
    if "Confirmed" in tier:
        return "🟠 Confirmed Signal"
    if "Elevated" in tier:
        return "🔵 Elevated"
    return "⚪ Background"


# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🛡️ BioVigilance")
    st.caption("Simple openFDA drug safety & ADR intake tool")
    st.divider()

    mode = st.radio("Drug Source", ["Biologics & GLP-1 Panel", "Search Any Drug"])
    spec: MonitoredDrug | None = None
    if mode == "Biologics & GLP-1 Panel":
        chosen = st.selectbox("Select Drug", list(MONITORED_DRUGS.keys()))
        spec = MONITORED_DRUGS[chosen]
        drug_inn = spec.inn
    else:
        drug_inn = st.text_input("Generic Name (INN)", value="SEMAGLUTIDE").strip().upper()

    st.divider()
    st.caption("Uses live public FDA FAERS data • No patient personal data stored.")


# ── Load Data ────────────────────────────────────────────────────────────────
if not drug_inn:
    st.info("Enter a drug generic name in the sidebar.")
    st.stop()

try:
    profile = load_profile(drug_inn, tuple(spec.expected_label_signals) if spec else ())
except Exception as exc:
    st.error(f"Could not fetch openFDA data for `{drug_inn}`: {exc}")
    st.stop()


# ── Header & 4 Simple KPIs ───────────────────────────────────────────────────
if spec:
    st.title(f"{spec.key} — Safety Overview")
    st.caption(f"{spec.drug_class} • Target: **{spec.target}** • ATC: `{spec.atc_code}` • {spec.originator}")
    st.info(spec.clinical_pv_context)
else:
    st.title(f"{profile.drug_query.title()} — Live FDA Safety Overview")

strong_cnt = sum(1 for s in profile.signals if s.ema_ror_signal and s.evans_prr_signal)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total FDA Reports", f"{profile.total_drug_reports:,}")
c2.metric("Serious Cases", f"{profile.serious_pct:.1f}%")
c3.metric("Strong Signals (ROR > 2×)", f"{strong_cnt} of {len(profile.signals)}")
c4.metric("FDA Drug Shortages", len(profile.shortage_records))


# ── 1. Clean Safety Signals Table & Bar Chart ────────────────────────────────
st.divider()
st.subheader("1. Top Safety Signals (Live FDA FAERS)")
st.caption(
    "**How to read ROR (Reporting Odds Ratio):** Shows how many times more often a side effect is reported "
    "for this drug compared to all other drugs (`1×` = average, `> 2×` = disproportionately reported)."
)

rows = [
    {
        "Adverse Reaction": s.reaction_pt.title(),
        "Signal": _badge(s.signal_tier),
        "Reports": s.a_drug_event,
        "% of Drug Cases": s.pct_of_drug_reports,
        "Relative Odds (ROR)": s.ror,
        "On Drug Label?": "✅ Known" if s.known_label_match else "🔍 Review",
    }
    for s in profile.signals
]
sig_df = pd.DataFrame(rows)
max_pct = max([s.pct_of_drug_reports for s in profile.signals], default=10.0)

st.dataframe(
    sig_df,
    width="stretch",
    hide_index=True,
    column_config={
        "Reports": st.column_config.NumberColumn(format="%d"),
        "% of Drug Cases": st.column_config.ProgressColumn(format="%.2f%%", min_value=0.0, max_value=max(max_pct, 1.0)),
        "Relative Odds (ROR)": st.column_config.NumberColumn(format="%.2f×"),
    },
)
st.download_button(
    "⬇️ Download Safety Signals (CSV)",
    data=sig_df.to_csv(index=False).encode("utf-8"),
    file_name=f"{profile.drug_query.lower()}_safety_signals.csv",
    mime="text/csv",
)


# ── 2. Yearly Trend & Serious Outcomes ───────────────────────────────────────
st.divider()
st.subheader("2. Reporting Trend & Serious Outcomes")
col_a, col_b = st.columns(2)

with col_a:
    fig_yr = go.Figure(
        go.Bar(x=list(profile.yearly_counts.keys()), y=list(profile.yearly_counts.values()), marker_color="#38bdf8")
    )
    fig_yr.update_layout(title="Reports per Year", height=300, margin=dict(l=30, r=15, t=40, b=30))
    st.plotly_chart(fig_yr, width="stretch")

with col_b:
    out_df = pd.DataFrame(
        {"Outcome": list(profile.outcome_counts.keys()), "Reports": list(profile.outcome_counts.values())}
    ).sort_values("Reports")
    fig_out = go.Figure(go.Bar(x=out_df["Reports"], y=out_df["Outcome"], orientation="h", marker_color="#f43f5e"))
    fig_out.update_layout(title="Seriousness Outcomes", height=300, margin=dict(l=20, r=15, t=40, b=30))
    st.plotly_chart(fig_out, width="stretch")

if profile.shortage_records:
    st.subheader(f"FDA Drug Shortages — {profile.drug_query.title()}")
    st.dataframe(pd.DataFrame(profile.shortage_records), width="stretch", hide_index=True)


# ── 3. Simple ADR Case-Intake Helper ─────────────────────────────────────────
st.divider()
with st.expander("📝 3. ADR Case-Intake Helper (Turn a Short Clinical Note into a Draft Safety Report)"):
    vignette = st.selectbox("Choose a synthetic example:", ["Custom Note"] + list(DEMO_VIGNETTES.keys()), index=1)
    note = st.text_area(
        "Anonymized clinical note (never enter patient names, phone numbers, or IDs):",
        value=DEMO_VIGNETTES.get(vignette, ""),
        height=110,
    )
    if note.strip():
        draft = extract_icsr_draft(note, default_drug_inn=profile.drug_query)
        if draft.pii_warnings:
            for w in draft.pii_warnings:
                st.error(f"🚨 Privacy check: {w}")
        else:
            st.success("✅ Privacy check passed (no personal identifiers detected).")

        st.write(
            f"**Patient:** {draft.patient_age or 'Unknown'}, {draft.patient_sex}  •  "
            f"**Reporter:** {draft.reporter_type}  •  "
            f"**Serious:** {'Yes (' + ', '.join(draft.seriousness_criteria) + ')' if draft.is_serious else 'No'}"
        )
        if not draft.batch_lot_present:
            st.warning("Missing **Batch / Lot Number** — required by EU GVP for biological medicines.")

        if draft.extracted_reactions:
            rx_df = pd.DataFrame(
                [
                    {"Phrase Found": r["matched_phrase"], "Suggested MedDRA Term": r["meddra_pt_candidate"], "Body System": r["meddra_soc"]}
                    for r in draft.extracted_reactions
                ]
            )
            st.dataframe(rx_df, width="stretch", hide_index=True)

        st.download_button(
            "⬇️ Download Draft Report (JSON)",
            data=json.dumps(draft.e2b_r3_json, indent=2).encode("utf-8"),
            file_name="adr_draft_report.json",
            mime="application/json",
        )


# ── Pharmacist Limitations Note ──────────────────────────────────────────────
st.warning(
    "**Pharmacovigilance Note:** Spontaneous reporting data (FDA FAERS) cannot prove causality or true incidence rates. "
    "Reports are affected by underreporting, duplicates, media attention, and co-medications (e.g., chemotherapy in oncology). "
    "All signals require clinical review and cross-checking with EMA EudraVigilance."
)
