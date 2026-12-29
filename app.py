"""BioVigilance: Clean Biotech Edition — Biologics & GLP-1 Pharmacovigilance Explorer."""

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

st.set_page_config(page_title="BioVigilance • Pharmacovigilance Explorer", page_icon="🛡️", layout="wide")

# ── Cohesive Biotech Portfolio Theme CSS ─────────────────────────────────────
st.markdown(
    """
    <style>
      .block-container { padding-top: 1.6rem; padding-bottom: 2.5rem; max-width: 1220px; }
      .suite-pill {
        display: inline-block; background: #CCFBF1; color: #0F766E;
        font-size: 11px; font-weight: 700; letter-spacing: 0.06em;
        padding: 4px 10px; border-radius: 999px; margin-bottom: 8px;
      }
      .purpose-box {
        background: #F0FDFA; border-left: 4px solid #0D9488;
        padding: 14px 18px; border-radius: 0 10px 10px 0;
        margin: 10px 0 18px 0; color: #134E4A; font-size: 14.5px; line-height: 1.5;
      }
      .purpose-box strong { color: #0F172A; }
      [data-testid="stMetric"] {
        background: #F8FAFC; border: 1px solid #E2E8F0;
        padding: 14px 16px; border-radius: 12px;
      }
      [data-testid="stMetricLabel"] { font-size: 13px; color: #475569; }
      [data-testid="stMetricValue"] { font-size: 26px; color: #0F172A; }
      .section-tag {
        font-size: 12px; font-weight: 700; text-transform: uppercase;
        letter-spacing: 0.06em; color: #0D9488; margin-bottom: 2px;
      }
      .footer-bar {
        margin-top: 2.2rem; padding-top: 1rem; border-top: 1px solid #E2E8F0;
        font-size: 13px; color: #64748B; display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px;
      }
      .footer-bar a { color: #0D9488; text-decoration: none; font-weight: 600; }
    </style>
    """,
    unsafe_allow_html=True,
)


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


if "selected_pv_drug" not in st.session_state:
    st.session_state.selected_pv_drug = "Trastuzumab (Herceptin)"


# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🛡️ BioVigilance")
    st.caption("Biologics & GLP-1 Pharmacovigilance Explorer")
    st.divider()

    mode = st.radio("Drug Source", ["Biologics & GLP-1 Panel", "Search Any Drug"])
    spec: MonitoredDrug | None = None
    if mode == "Biologics & GLP-1 Panel":
        keys = list(MONITORED_DRUGS.keys())
        idx = keys.index(st.session_state.selected_pv_drug) if st.session_state.selected_pv_drug in keys else 0
        chosen = st.selectbox("Select Drug", keys, index=idx)
        st.session_state.selected_pv_drug = chosen
        spec = MONITORED_DRUGS[chosen]
        drug_inn = spec.inn
    else:
        drug_inn = st.text_input("Generic Name (INN)", value="SEMAGLUTIDE").strip().upper()

    st.divider()
    st.caption("Live public FDA FAERS data • No patient personal data stored.")
    st.caption("Part of the **Biologics R&D Python Portfolio** by Maria Grigorova (MPharm).")


# ── Hero & Industry Purpose Banner ───────────────────────────────────────────
st.markdown('<span class="suite-pill">PHARMACOVIGILANCE &amp; DRUG SAFETY • APP 3 OF 3</span>', unsafe_allow_html=True)
st.markdown(
    """
    <div class="purpose-box">
      <strong>Why this matters in Pharma R&amp;D:</strong> Once a biologic or GLP-1 therapy reaches patients, Drug Safety teams monitor
      millions of spontaneous reports to detect <strong>disproportionate safety signals (ROR)</strong>, track supply shortages, and ensure incoming
      adverse-event narratives meet <strong>ICH E2B, EU GVP biologic batch traceability, and GDPR privacy</strong> rules.
    </div>
    """,
    unsafe_allow_html=True,
)

# 1-Click Quick Drug Cases
if mode == "Biologics & GLP-1 Panel":
    b1, b2, b3, _ = st.columns([1.3, 1.3, 1.3, 1.8])
    if b1.button("Try: Herceptin (Cardiac)", width="stretch"):
        st.session_state.selected_pv_drug = "Trastuzumab (Herceptin)"
        st.rerun()
    if b2.button("Try: Ozempic (GLP-1)", width="stretch"):
        st.session_state.selected_pv_drug = "Semaglutide (Ozempic / Wegovy)"
        st.rerun()
    if b3.button("Try: Keytruda (irAEs)", width="stretch"):
        st.session_state.selected_pv_drug = "Pembrolizumab (Keytruda)"
        st.rerun()


# ── Load Data ────────────────────────────────────────────────────────────────
if not drug_inn:
    st.info("Enter a drug generic name in the sidebar.")
    st.stop()

try:
    profile = load_profile(drug_inn, tuple(spec.expected_label_signals) if spec else ())
except Exception as exc:
    st.error(f"Could not fetch openFDA data for `{drug_inn}`: {exc}")
    st.stop()


# ── Header & 4 Crisp KPI Cards ───────────────────────────────────────────────
if spec:
    st.title(f"{spec.key} — Safety Surveillance")
    st.caption(f"**Class:** {spec.drug_class}  •  **Target:** {spec.target}  •  **ATC:** `{spec.atc_code}`  •  **Originator:** {spec.originator}")
    st.info(spec.clinical_pv_context)
else:
    st.title(f"{profile.drug_query.title()} — Live FDA Safety Overview")

strong_cnt = sum(1 for s in profile.signals if s.ema_ror_signal and s.evans_prr_signal)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total FDA Reports", f"{profile.total_drug_reports:,}")
c2.metric("Serious Cases", f"{profile.serious_pct:.1f}%")
c3.metric("Strong Signals (ROR > 2×)", f"{strong_cnt} of {len(profile.signals)}")
c4.metric("FDA Drug Shortages", len(profile.shortage_records))


# ── Section 1: Clean Safety Signals Table ────────────────────────────────────
st.divider()
st.markdown('<div class="section-tag">Step 1 • Disproportionality Screening</div>', unsafe_allow_html=True)
st.subheader("Top Safety Signals (Live FDA FAERS)")
st.caption(
    "**How to read ROR (Reporting Odds Ratio):** Compares how often a side effect is reported for this drug versus all other drugs "
    "in FDA FAERS (`1×` = background average, `> 2×` = disproportionately reported signal)."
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


# ── Section 2: Yearly Trend & Serious Outcomes ───────────────────────────────
st.divider()
st.markdown('<div class="section-tag">Step 2 • Trends &amp; Supply Context</div>', unsafe_allow_html=True)
st.subheader("Annual Reporting Trend & Serious Case Outcomes")
col_a, col_b = st.columns(2, gap="large")

with col_a:
    fig_yr = go.Figure(
        go.Bar(x=list(profile.yearly_counts.keys()), y=list(profile.yearly_counts.values()), marker_color="#0D9488")
    )
    fig_yr.update_layout(
        template="plotly_white",
        title="FAERS Reports per Year",
        height=310,
        margin=dict(l=30, r=15, t=42, b=30),
    )
    st.plotly_chart(fig_yr, width="stretch")

with col_b:
    out_df = pd.DataFrame(
        {"Outcome": list(profile.outcome_counts.keys()), "Reports": list(profile.outcome_counts.values())}
    ).sort_values("Reports")
    fig_out = go.Figure(go.Bar(x=out_df["Reports"], y=out_df["Outcome"], orientation="h", marker_color="#E11D48"))
    fig_out.update_layout(
        template="plotly_white",
        title="ICH E2B Seriousness Outcomes",
        height=310,
        margin=dict(l=20, r=15, t=42, b=30),
    )
    st.plotly_chart(fig_out, width="stretch")

if profile.shortage_records:
    st.subheader(f"Live FDA Drug Shortages — {profile.drug_query.title()}")
    st.dataframe(pd.DataFrame(profile.shortage_records), width="stretch", hide_index=True)


# ── Section 3: Simple ADR Case-Intake Helper ─────────────────────────────────
st.divider()
st.markdown('<div class="section-tag">Step 3 • Compliant Case Processing</div>', unsafe_allow_html=True)
with st.expander("📝 ADR Case-Intake Helper (Turn an Anonymized Clinical Note into a Draft ICH E2B Report)"):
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
            st.success("✅ GDPR privacy check passed (no personal identifiers detected).")

        st.write(
            f"**Patient:** {draft.patient_age or 'Unknown'}, {draft.patient_sex}  •  "
            f"**Reporter:** {draft.reporter_type}  •  "
            f"**Serious:** {'Yes (' + ', '.join(draft.seriousness_criteria) + ')' if draft.is_serious else 'No'}"
        )
        if not draft.batch_lot_present:
            st.warning("Missing **Batch / Lot Number** — required by EU GVP Module VI for biological medicines.")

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


# ── Pharmacist Limitations & Footer ──────────────────────────────────────────
st.warning(
    "**Pharmacovigilance Note:** Spontaneous reporting data (FDA FAERS) is hypothesis-generating and cannot prove causality "
    "or true incidence rates due to underreporting, duplicates, media attention, and concomitant therapies (e.g., chemotherapy in oncology). "
    "All signals require clinical review and cross-checking with EMA EudraVigilance."
)

st.markdown(
    """
    <div class="footer-bar">
      <span><strong>BioVigilance</strong> • Built by Maria Grigorova (MPharm) • Live public openFDA FAERS data &amp; EU GVP/GDPR workflow rules.</span>
      <span><a href="https://github.com/mariagrva" target="_blank">GitHub Portfolio →</a></span>
    </div>
    """,
    unsafe_allow_html=True,
)
