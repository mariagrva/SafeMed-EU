"""BioVigilance: Biologics & GLP-1 Pharmacovigilance Signal Detection & ICH E2B(R3) Case-Intake Workbench."""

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

st.set_page_config(
    page_title="BioVigilance • Biologics & GLP-1 Pharmacovigilance Workbench",
    page_icon="🛡️",
    layout="wide",
)

st.markdown(
    """
    <style>
      .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
      .pv-card {
        background: #0f172a; border: 1px solid #1e293b; border-radius: 10px;
        padding: 14px 16px; color: #f8fafc; margin-bottom: 10px;
      }
      .badge-ok { background: #14532d; color: #86efac; padding: 2px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; }
      .badge-warn { background: #78350f; color: #fde68a; padding: 2px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; }
      .badge-crit { background: #7f1d1d; color: #fca5a5; padding: 2px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; }
    </style>
    """,
    unsafe_allow_html=True,
)


def _pretty_pt(term: str) -> str:
    """Format ALL-CAPS MedDRA Preferred Terms into clean readable Title Case."""
    return term.strip().title()


def _signal_badge(tier: str) -> str:
    mapping = {
        "Strong Signal (EMA + Evans)": "🔴 Strong Signal",
        "Confirmed Signal (EMA + Evans)": "🟠 Confirmed Signal",
        "Elevated Reporting (EMA ROR > 1)": "🔵 Elevated",
        "Background / No Disproportionate Signal": "⚪ Background",
    }
    return mapping.get(tier, tier)


@st.cache_data(show_spinner="Querying live openFDA FAERS & calculating safety signals...")
def cached_safety_profile(
    inn: str,
    top_n: int,
    expected_tuple: tuple[str, ...],
) -> DrugSafetyProfile:
    return fetch_drug_safety_profile(
        drug_inn=inn,
        cache_dir=CACHE_DIR,
        top_n_reactions=top_n,
        expected_label_signals=list(expected_tuple),
    )


def build_ror_forest_plot(profile: DrugSafetyProfile) -> go.Figure:
    """Plot Reporting Odds Ratio (ROR) with 95% confidence intervals on a log scale."""
    sigs = list(reversed(profile.signals))
    tier_colors = {
        "Strong Signal (EMA + Evans)": "#ef4444",
        "Confirmed Signal (EMA + Evans)": "#f59e0b",
        "Elevated Reporting (EMA ROR > 1)": "#38bdf8",
        "Background / No Disproportionate Signal": "#64748b",
    }

    fig = go.Figure()
    for tier, color in tier_colors.items():
        subset = [s for s in sigs if s.signal_tier == tier]
        if not subset:
            continue
        labels = [f"{'★ ' if s.known_label_match else ''}{_pretty_pt(s.reaction_pt)}" for s in subset]
        rors = [s.ror for s in subset]
        err_plus = [max(s.ror_ci95_high - s.ror, 0.0) for s in subset]
        err_minus = [max(s.ror - s.ror_ci95_low, 0.0) for s in subset]

        fig.add_trace(
            go.Scatter(
                x=rors,
                y=labels,
                mode="markers",
                name=_signal_badge(tier),
                marker=dict(size=10, color=color, line=dict(width=1, color="#ffffff")),
                error_x=dict(
                    type="data",
                    symmetric=False,
                    array=err_plus,
                    arrayminus=err_minus,
                    color=color,
                    thickness=2,
                ),
                customdata=[[s.a_drug_event, s.ror_ci95_low, s.ror_ci95_high, s.prr, s.ic_score] for s in subset],
                hovertemplate=(
                    "<b>%{y}</b><br>"
                    "ROR: %{x:.2f}× (95% CI: %{customdata[1]:.2f}–%{customdata[2]:.2f})<br>"
                    "PRR: %{customdata[3]:.2f} | IC: %{customdata[4]:+.2f}<br>"
                    "Reports: %{customdata[0]:,}<extra></extra>"
                ),
            )
        )

    fig.add_vline(x=1.0, line_dash="dash", line_color="#94a3b8", annotation_text="1× (Average)")
    fig.add_vline(x=2.0, line_dash="dot", line_color="#f59e0b", opacity=0.6, annotation_text="2× Threshold")

    fig.update_layout(
        title=f"Safety Signal Strength — {profile.drug_query.title()} (★ = Known Drug Label Warning)",
        xaxis_title="How Many Times More Likely to Be Reported vs. Other Drugs (ROR, Log Scale)",
        xaxis_type="log",
        height=max(420, len(sigs) * 32 + 120),
        margin=dict(l=20, r=20, t=55, b=45),
        legend=dict(orientation="h", yanchor="bottom", y=-0.22, xanchor="left", x=0),
    )
    return fig


def build_yearly_trend_chart(profile: DrugSafetyProfile) -> go.Figure:
    years = list(profile.yearly_counts.keys())
    counts = list(profile.yearly_counts.values())
    fig = go.Figure(
        go.Bar(
            x=years,
            y=counts,
            marker_color="#38bdf8",
            hovertemplate="Year %{x}<br>FAERS Reports: %{y:,}<extra></extra>",
        )
    )
    fig.update_layout(
        title=f"Annual Adverse Event Reports — {profile.drug_query.title()}",
        xaxis_title="Year Received by FDA",
        yaxis_title="Number of Reports",
        height=340,
        margin=dict(l=40, r=20, t=50, b=40),
    )
    return fig


# ─────────────────────────────────────────────────────────────────────────────
# Sidebar Controls
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🛡️ BioVigilance")
    st.caption("Biologics & GLP-1 Pharmacovigilance Signal Detection + ICH E2B(R3) Case-Intake")
    st.divider()

    mode = st.radio("Surveillance Target", ["Curated Biologics & GLP-1 Panel", "Search Any Drug INN (Live openFDA)"])

    selected_spec: MonitoredDrug | None = None
    if mode == "Curated Biologics & GLP-1 Panel":
        drug_key = st.selectbox("Select Drug", list(MONITORED_DRUGS.keys()), index=0)
        selected_spec = MONITORED_DRUGS[drug_key]
        drug_inn = selected_spec.inn
    else:
        drug_inn = st.text_input("Generic INN Name", value="NIVOLUMAB").strip().upper()

    top_n = st.slider("Top Reactions to Screen", 8, 20, 12, step=2)

    st.divider()
    st.caption("100% live public openFDA FAERS data • Deterministic clinical rules • GDPR-safe (no patient data stored).")


# ─────────────────────────────────────────────────────────────────────────────
# Fetch Live / Cached openFDA Profile
# ─────────────────────────────────────────────────────────────────────────────
profile: DrugSafetyProfile | None = None
if drug_inn:
    try:
        expected_tuple = tuple(selected_spec.expected_label_signals) if selected_spec else ()
        profile = cached_safety_profile(drug_inn, top_n, expected_tuple)
    except Exception as exc:
        st.error(f"Could not retrieve openFDA safety profile for `{drug_inn}`: {exc}")
        st.stop()
else:
    st.info("Enter a generic drug INN in the sidebar to begin.")
    st.stop()


# ─────────────────────────────────────────────────────────────────────────────
# Header & Top KPIs
# ─────────────────────────────────────────────────────────────────────────────
if selected_spec:
    st.title(f"{selected_spec.key} — Pharmacovigilance Surveillance")
    st.caption(
        f"**Class:** {selected_spec.drug_class}  •  **Target:** {selected_spec.target}  •  "
        f"**ATC:** `{selected_spec.atc_code}`  •  **Originator:** {selected_spec.originator}"
    )
    st.info(f"**Clinical PV Context:** {selected_spec.clinical_pv_context}")
else:
    st.title(f"{profile.drug_query.title()} — Live openFDA Pharmacovigilance Surveillance")
    st.caption(f"Live FAERS query via `{profile.search_field_used}` • Background database: {profile.total_faers_reports:,} reports")

confirmed_signals = sum(1 for s in profile.signals if s.ema_ror_signal and s.evans_prr_signal)
ema_signals = sum(1 for s in profile.signals if s.ema_ror_signal)

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total FAERS Reports", f"{profile.total_drug_reports:,}")
k2.metric("Serious Cases", f"{profile.serious_pct:.1f}%", delta=f"{profile.serious_reports:,} reports", delta_color="off")
k3.metric("Confirmed Safety Signals", f"{confirmed_signals} / {len(profile.signals)}", delta=f"{ema_signals} elevated (ROR > 1)", delta_color="off")
k4.metric("FAERS Database Size", f"{profile.total_faers_reports / 1e6:.1f}M")
k5.metric("FDA Shortage Entries", len(profile.shortage_records))


# ─────────────────────────────────────────────────────────────────────────────
# Tabs
# ─────────────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "📊 Safety Signals (ROR / PRR)",
        "📈 Trends, Outcomes & Shortages",
        "📝 ICH E2B(R3) Case-Intake Studio",
        "⚖️ Regulatory Governance & Limitations",
    ]
)


# ── TAB 1: Disproportionality Signals ────────────────────────────────────────
with tab1:
    st.plotly_chart(build_ror_forest_plot(profile), width="stretch")

    st.subheader("Key Safety Signals Summary")
    st.caption(
        "**How to read this table:** **ROR (Reporting Odds Ratio)** shows how many times more often a side effect "
        "is reported for this drug compared to all other drugs in FDA FAERS. An ROR above **2×** (with 95% confidence "
        "interval above 1) is flagged as a **Strong / Confirmed Signal**."
    )

    # Clean, easy-to-scan primary summary table
    summary_rows = [
        {
            "Adverse Reaction": _pretty_pt(s.reaction_pt),
            "Signal Status": _signal_badge(s.signal_tier),
            "Reports": s.a_drug_event,
            "% of Drug Cases": s.pct_of_drug_reports,
            "Relative Odds (ROR)": s.ror,
            "On Drug Label?": "✅ Known Label" if s.known_label_match else "🔍 Review / Confounder",
        }
        for s in profile.signals
    ]
    summary_df = pd.DataFrame(summary_rows)

    max_pct = max([s.pct_of_drug_reports for s in profile.signals], default=10.0)
    st.dataframe(
        summary_df,
        width="stretch",
        hide_index=True,
        column_config={
            "Adverse Reaction": st.column_config.TextColumn("Adverse Reaction (MedDRA PT)", width="medium"),
            "Signal Status": st.column_config.TextColumn("Signal Status", width="medium"),
            "Reports": st.column_config.NumberColumn("Reports", format="%d"),
            "% of Drug Cases": st.column_config.ProgressColumn(
                "% of Drug Cases",
                format="%.2f%%",
                min_value=0.0,
                max_value=max(max_pct, 1.0),
            ),
            "Relative Odds (ROR)": st.column_config.NumberColumn(
                "Relative Odds (ROR)",
                help="Reporting Odds Ratio vs. all other drugs in FAERS (1.0× = background average).",
                format="%.2f×",
            ),
            "On Drug Label?": st.column_config.TextColumn("Label Check", width="medium"),
        },
    )

    # Full technical table for CSV export and advanced PV reviewers
    full_rows = [
        {
            "Adverse Reaction (MedDRA PT)": _pretty_pt(s.reaction_pt),
            "Signal Tier": s.signal_tier,
            "Reports (a)": s.a_drug_event,
            "% of Drug Cases": s.pct_of_drug_reports,
            "ROR": s.ror,
            "ROR 95% CI": f"{s.ror_ci95_low:.2f} – {s.ror_ci95_high:.2f}",
            "PRR": s.prr,
            "Yates Chi²": s.chi2_yates,
            "WHO-UMC IC": s.ic_score,
            "Known Label": "Yes" if s.known_label_match else "Review",
        }
        for s in profile.signals
    ]
    full_df = pd.DataFrame(full_rows)

    st.download_button(
        "⬇️ Download Full Regulatory Signal Table (CSV)",
        data=full_df.to_csv(index=False).encode("utf-8"),
        file_name=f"{profile.drug_query.lower()}_faers_ror_prr_signals.csv",
        mime="text/csv",
    )

    with st.expander("📐 View Detailed Regulatory Statistics (PRR, 95% CI, Chi², WHO-UMC IC & 2×2 Table)"):
        st.dataframe(full_df, width="stretch", hide_index=True)

        if profile.signals:
            st.markdown("#### Step-by-Step 2×2 Calculation for One Reaction")
            pt_map = {_pretty_pt(s.reaction_pt): s for s in profile.signals}
            chosen_label = st.selectbox("Select a reaction to inspect:", list(pt_map.keys()), index=0)
            sel = pt_map[chosen_label]

            st.info(
                f"Out of **{profile.total_drug_reports:,}** total reports for **{profile.drug_query.title()}**, "
                f"**{sel.a_drug_event:,} ({sel.pct_of_drug_reports:.2f}%)** reported **{chosen_label}** — "
                f"giving a Reporting Odds Ratio of **{sel.ror:.2f}×** (95% CI: {sel.ror_ci95_low:.2f}–{sel.ror_ci95_high:.2f}) "
                f"compared to all other drugs in FDA FAERS."
            )

            tbl_df = pd.DataFrame(
                {
                    "Drug Group": [f"{profile.drug_query.title()}", "All Other Drugs in FAERS"],
                    f"Reported '{chosen_label}'": [f"{sel.a_drug_event:,}", f"{sel.c_other_event:,}"],
                    "Did NOT Report This Reaction": [f"{sel.b_drug_other:,}", f"{sel.d_other_other:,}"],
                }
            )
            st.dataframe(tbl_df, width="stretch", hide_index=True)

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("ROR (95% CI)", f"{sel.ror:.2f}×", delta=f"{sel.ror_ci95_low:.2f}–{sel.ror_ci95_high:.2f}", delta_color="off")
            m2.metric("PRR", f"{sel.prr:.2f}×")
            m3.metric("Yates χ²", f"{sel.chi2_yates:,.1f}")
            m4.metric("WHO-UMC IC", f"{sel.ic_score:+.2f}")


# ── TAB 2: Trends, Seriousness Outcomes & Drug Shortages ─────────────────────
with tab2:
    st.plotly_chart(build_yearly_trend_chart(profile), width="stretch")

    col_o, col_r = st.columns(2)
    with col_o:
        st.subheader("Serious Case Outcomes")
        out_df = pd.DataFrame(
            {"Outcome": list(profile.outcome_counts.keys()), "Reports": list(profile.outcome_counts.values())}
        ).sort_values("Reports", ascending=True)
        fig_out = go.Figure(
            go.Bar(x=out_df["Reports"], y=out_df["Outcome"], orientation="h", marker_color="#f43f5e")
        )
        fig_out.update_layout(height=320, margin=dict(l=20, r=20, t=20, b=30), xaxis_title="Reports")
        st.plotly_chart(fig_out, width="stretch")

    with col_r:
        st.subheader("Who Submitted the Reports?")
        rep_df = pd.DataFrame(
            {"Reporter": list(profile.reporter_counts.keys()), "Reports": list(profile.reporter_counts.values())}
        ).sort_values("Reports", ascending=True)
        fig_rep = go.Figure(
            go.Bar(x=rep_df["Reports"], y=rep_df["Reporter"], orientation="h", marker_color="#14b8a6")
        )
        fig_rep.update_layout(height=320, margin=dict(l=20, r=20, t=20, b=30), xaxis_title="Reports")
        st.plotly_chart(fig_rep, width="stretch")

    st.divider()
    st.subheader(f"FDA Drug Shortages Status — {profile.drug_query.title()}")
    if profile.shortage_records:
        st.dataframe(pd.DataFrame(profile.shortage_records), width="stretch", hide_index=True)
    else:
        st.info(
            f"No active/recent FDA drug shortage entries returned for **{profile.drug_query.title()}** in `/drug/shortages.json`. "
            "(Try **Semaglutide** or **Tirzepatide** to see live shortage entries cross-referenced with safety trends.)"
        )


# ── TAB 3: Human-in-the-Loop ICH E2B(R3) Case-Intake Studio ──────────────────
with tab3:
    st.subheader("Human-in-the-Loop ICH E2B(R3) Case-Intake & MedDRA Drafting Studio")
    st.caption(
        "Converts a free-text pharmacist/clinician ADR note into a structured ICH E2B(R3)-aligned draft report "
        "with automatic GDPR privacy screening and EU GVP biologic batch/lot checks."
    )

    chosen_vignette = st.selectbox(
        "Load a Synthetic Clinical Case Example (or select 'Custom Narrative' to type your own):",
        ["Custom Narrative"] + list(DEMO_VIGNETTES.keys()),
        index=1,
    )

    default_text = DEMO_VIGNETTES[chosen_vignette] if chosen_vignette in DEMO_VIGNETTES else ""
    narrative = st.text_area(
        "Anonymized Clinical ADR Narrative (DO NOT enter patient names, DOBs, phone numbers, or national IDs/EGN):",
        value=default_text,
        height=135,
    )

    if narrative.strip():
        draft = extract_icsr_draft(narrative, default_drug_inn=profile.drug_query)

        # GDPR PII Guardrail Banner
        if draft.pii_warnings:
            for w in draft.pii_warnings:
                st.error(f"🚨 **GDPR / Swiss FADP Privacy Warning:** {w}")
        else:
            st.success("✅ **GDPR Privacy Check Passed:** No personal identifiers (email, phone, 10-digit ID/EGN, Name/DOB) detected.")

        # 4 Minimum Valid ICSR Criteria
        st.markdown("#### Minimum 4 Required Fields for a Valid Safety Report (ICH E2D / EMA GVP)")
        crit_cols = st.columns(4)
        for idx, (label, ok) in enumerate(draft.valid_icsr_criteria.items()):
            badge = '<span class="badge-ok">PRESENT</span>' if ok else '<span class="badge-crit">MISSING</span>'
            crit_cols[idx].markdown(
                f'<div class="pv-card"><div style="font-size:12px;color:#94a3b8;">{label}</div><div style="margin-top:6px;">{badge}</div></div>',
                unsafe_allow_html=True,
            )

        left_c, right_c = st.columns([1.25, 1.0])
        with left_c:
            st.markdown("#### Extracted Clinical Details")
            st.write(
                f"**Patient:** {draft.patient_age or 'Unknown age'}, {draft.patient_sex}  |  "
                f"**Reporter:** {draft.reporter_type}  |  "
                f"**Onset:** {draft.onset_timing or 'Not specified'}"
            )
            if draft.suspect_drugs:
                drug_tbl = pd.DataFrame(
                    [
                        {
                            "Active Substance (INN)": d["inn"].title(),
                            "Brand": d["brand"],
                            "ATC Code": d["atc_code"],
                            "Drug Class": d["drug_class"],
                        }
                        for d in draft.suspect_drugs
                    ]
                )
                st.dataframe(drug_tbl, width="stretch", hide_index=True)

            if draft.extracted_reactions:
                rx_tbl = pd.DataFrame(
                    [
                        {
                            "Phrase Found in Note": r["matched_phrase"],
                            "Suggested MedDRA Term": r["meddra_pt_candidate"],
                            "Body System (MedDRA SOC)": r["meddra_soc"],
                        }
                        for r in draft.extracted_reactions
                    ]
                )
                st.dataframe(rx_tbl, width="stretch", hide_index=True)
            else:
                st.warning("No MedDRA terms automatically matched — manual MedDRA coding required.")

        with right_c:
            st.markdown("#### Seriousness & Biologic Traceability")
            if draft.is_serious:
                st.error(f"**SERIOUS CASE** — Criteria: {', '.join(draft.seriousness_criteria)}")
                st.caption("Regulatory hint: Evaluate 15-calendar-day expedited submission (EudraVigilance / FAERS).")
            else:
                st.info("**Non-Serious (Draft)** — Confirm medically important criteria with PV Officer.")

            if not draft.batch_lot_present:
                st.warning(
                    "**EU GVP Module VI (Biologicals):** No **Batch / Lot Number** found. "
                    "Brand name + batch number follow-up is mandatory for biological medicinal products."
                )
            else:
                st.success("Batch / Lot number recorded for biological traceability.")

            st.markdown("#### Recommended Follow-Up Questions")
            for q in draft.followup_questions:
                st.markdown(f"- {q}")

        # Export ICH E2B(R3) JSON Draft
        e2b_str = json.dumps(draft.e2b_r3_json, indent=2)
        st.download_button(
            "⬇️ Download Structured ICH E2B(R3) Draft (JSON)",
            data=e2b_str.encode("utf-8"),
            file_name="ich_e2b_r3_draft_icsr.json",
            mime="application/json",
        )


# ── TAB 4: Regulatory Governance & PV Limitations ────────────────────────────
with tab4:
    st.subheader("Regulatory Positioning (EU MDR / Swissmedic / EU AI Act / GDPR)")
    st.markdown(
        """
        - **Not Medical Device Software (EU MDR 2017/745 & Swissmedic):** `BioVigilance` is an administrative **signal-triage and case-drafting workbench** for licensed pharmacists and Pharmacovigilance officers. It does **not** diagnose, prescribe, calculate patient-specific doses, or automate regulatory submissions without human sign-off (*Human-in-the-Loop*).
        - **Transparent Deterministic Rules (Zero Hallucinations):** All clinical entity extraction, MedDRA candidate mapping, seriousness checks, and biologic batch/lot checks run via transparent, auditable Python rules with zero black-box text generation.
        - **GDPR & Swiss FADP Privacy:** Uses only **public anonymized FAERS aggregate counts** and **synthetic demonstration vignettes**. A client-side regex guardrail flags emails, phone numbers, DOBs, and 10-digit national IDs (e.g., Bulgarian EGN) so personal data is never inadvertently recorded.
        """
    )

    st.subheader("Pharmacovigilance Epidemiological Limitations (Critical Interpretation Notes)")
    st.warning(
        """
        Spontaneous reporting systems (**FDA FAERS** and **EMA EudraVigilance**) are **hypothesis-generating**, not causality-proving:
        1. **No True Incidence Rate:** Denominators reflect *total submitted reports*, not total patients exposed to the drug.
        2. **Reporting Biases:** Subject to the **Weber effect** (surge in reports during first 2 years post-launch), **notoriety/media bias** (e.g., GLP-1 media coverage), **underreporting**, and **duplicate submissions**.
        3. **Confounding by Indication:** Oncology antibodies (Trastuzumab, Pembrolizumab, Bevacizumab) are co-administered with chemotherapy in severely ill patients; high RORs for events like *Disease progression* or *Alopecia* often reflect concomitant chemotherapy or underlying malignancy rather than direct mAb toxicity.
        4. **Verification Required:** Statistical signals (`ROR 95% CI > 1`, `PRR ≥ 2`) must undergo clinical case-series review, medical evaluation, and cross-validation in **EudraVigilance** / Real-World Evidence (RWE) cohorts before regulatory action.
        """
    )
