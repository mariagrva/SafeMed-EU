"""BioVigilance (EU / EMA / MedDRA Clinical & Pharmacovigilance Edition)."""

from __future__ import annotations

import html
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from biovigilance.clinical_guidance import EXAMPLE_MEDICINES, get_pharmacist_guidance
from biovigilance.eu_adr_client import EUADRSummary, fetch_eu_adr_summary, parse_eudravigilance_csv
from biovigilance.eu_shortages import fetch_shortages_last_6_months, search_ema_medicines

CACHE_DIR = Path(__file__).resolve().parent / "data" / "cache"

st.set_page_config(
    page_title="BioVigilance EU • EMA / MedDRA Safety & Bulgaria Shortages",
    page_icon="🛡️",
    layout="wide",
)

# ── Clean Biotech / Clinical Pharmacy Theme CSS ──────────────────────────────
st.markdown(
    """
    <style>
      .block-container { padding-top: 1.5rem; padding-bottom: 2.5rem; max-width: 1240px; }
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
      .ema-card {
        background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 10px;
        padding: 12px 16px; margin-bottom: 14px; font-size: 13.5px; color: #334155;
      }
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
      .counsel-card {
        background: #FFFFFF; border: 1px solid #E2E8F0; border-left: 4px solid #0D9488;
        border-radius: 10px; padding: 16px 20px; margin-bottom: 14px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
      }
      .counsel-title {
        font-size: 16px; font-weight: 700; color: #0F172A; margin-bottom: 10px;
      }
      .counsel-grid {
        display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 10px;
      }
      @media (max-width: 780px) { .counsel-grid { grid-template-columns: 1fr; } }
      .counsel-label {
        font-size: 11.5px; font-weight: 700; text-transform: uppercase;
        letter-spacing: 0.04em; color: #0F766E; margin-bottom: 4px;
      }
      .counsel-text {
        font-size: 14px; line-height: 1.55; color: #334155;
      }
      .redflag-bar {
        background: #FEF2F2; border: 1px solid #FECACA; border-radius: 8px;
        padding: 8px 12px; font-size: 13.5px; color: #991B1B; line-height: 1.45;
      }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Checking official EMA European Medicines catalogue...")
def cached_ema_meds(query: str, prefer_atc: str | None):
    return search_ema_medicines(query, cache_dir=CACHE_DIR, prefer_atc_prefix=prefer_atc)


@st.cache_data(show_spinner="Fetching EU/EEA MedDRA adverse event & seriousness data...")
def cached_eu_adrs(
    label: str,
    search_term: str,
    aliases: tuple[str, ...],
    route_filter: str | None,
    top_n: int,
    hide_admin: bool,
) -> EUADRSummary:
    return fetch_eu_adr_summary(
        medicine_label=label,
        search_term=search_term,
        brand_aliases=list(aliases) if aliases else None,
        route_filter=route_filter,
        cache_dir=CACHE_DIR,
        top_n=top_n,
        exclude_admin_terms=hide_admin,
    )


@st.cache_data(show_spinner="Checking EMA / Bulgaria shortages from the past 6 months...")
def cached_shortages(
    query: str,
    inn: str | None,
    aliases: tuple[str, ...],
    include_hist: bool,
) -> pd.DataFrame:
    return fetch_shortages_last_6_months(
        query=query,
        inn=inn,
        brand_aliases=list(aliases) if aliases else None,
        cache_dir=CACHE_DIR,
        months=6,
        include_historical=include_hist,
    )


# ── Session State for Quick Examples vs Manual Search ────────────────────────
if "active_mode" not in st.session_state:
    st.session_state.active_mode = "example"
if "active_example" not in st.session_state:
    st.session_state.active_example = "Semaglutide (Ozempic / Wegovy / Rybelsus)"
if "manual_query" not in st.session_state:
    st.session_state.manual_query = ""


# ── Sidebar Controls ─────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🛡️ BioVigilance EU")
    st.caption("EMA / MedDRA Safety, Pharmacist Precautions & Bulgaria/EU Shortages")
    st.divider()

    st.markdown("**Search Any Medicine (INN or EU Brand)**")
    typed_med = st.text_input(
        "Medicine name",
        value=st.session_state.manual_query,
        placeholder="e.g. amoxicillin, metformin, ibuprofen, trastuzumab...",
        label_visibility="collapsed",
    )
    route_choice = st.selectbox(
        "Dosage Route Filter (optional)",
        ["All routes", "Topical (cream / ointment)", "Oral", "Subcutaneous / Injection"],
        index=0,
    )
    if st.button("🔎 Search Medicine", type="primary", width="stretch"):
        if typed_med.strip():
            st.session_state.manual_query = typed_med.strip()
            st.session_state.active_mode = "manual"
            st.rerun()

    st.divider()
    st.markdown("**Quick Example Medicines**")
    for ex_key in EXAMPLE_MEDICINES:
        short_label = "💉 Semaglutide (Ozempic)" if "Semaglutide" in ex_key else "🧴 Tacrolimus Cream (Protopic)"
        if st.button(short_label, width="stretch"):
            st.session_state.active_mode = "example"
            st.session_state.active_example = ex_key
            st.session_state.manual_query = ""
            st.rerun()

    st.divider()
    top_n = st.slider("Top MedDRA ADRs to display", 8, 20, 12, step=2)
    hide_admin = st.checkbox("Hide non-clinical admin terms (e.g. Off-label use)", value=True)
    include_hist_shortages = st.checkbox("Include historical EMA shortages (>6 months)", value=False)

    st.divider()
    with st.expander("Optional: Upload EudraVigilance or BDA/SESPA CSV"):
        ev_csv = st.file_uploader("EudraVigilance Line Listing (.csv from adrreports.eu)", type=["csv"])
        bg_csv = st.file_uploader("Bulgaria BDA / SESPA Shortages (.csv)", type=["csv"])

    st.caption("Part of the **Biologics & Clinical Pharmacy Portfolio** by Maria Grigorova (MPharm).")


# ── Resolve Active Medicine Selection ────────────────────────────────────────
is_topical = False
route_api: str | None = None
prefer_atc: str | None = None
brand_aliases: list[str] = []

if st.session_state.active_mode == "example":
    ex = EXAMPLE_MEDICINES[st.session_state.active_example]
    display_name = ex.display_name
    search_term = ex.search_term
    inn_name = ex.inn
    brand_aliases = ex.brand_aliases
    route_api = ex.route_filter
    prefer_atc = ex.prefer_atc_prefix
    is_topical = (ex.route_filter == "TOPICAL")
    subtitle_note = ex.dosage_form_note
else:
    raw_q = st.session_state.manual_query.strip()
    display_name = raw_q.title()
    search_term = raw_q
    inn_name = raw_q.lower()
    if "cream" in inn_name or "ointment" in inn_name or "topical" in inn_name or route_choice.startswith("Topical"):
        is_topical = True
        route_api = "TOPICAL"
        search_term = raw_q.lower().replace("cream", "").replace("ointment", "").replace("topical", "").strip()
        inn_name = search_term
        if "tacrolimus" in inn_name:
            brand_aliases = ["PROTOPIC"]
            prefer_atc = "D11AH"
    elif route_choice == "Oral":
        route_api = "ORAL"
    elif route_choice.startswith("Subcutaneous"):
        route_api = "SUBCUTANEOUS"
    subtitle_note = f"Manual EU/MedDRA query: **{display_name}**"


# ── Hero & Industry Purpose Banner ───────────────────────────────────────────
st.markdown('<span class="suite-pill">EU PHARMACOVIGILANCE &amp; CLINICAL PHARMACY • EMA &amp; MEDDRA</span>', unsafe_allow_html=True)
st.markdown(
    """
    <div class="purpose-box">
      <strong>Why this matters in Pharmacy &amp; Pharma R&amp;D:</strong> Pharmacists and European Drug Safety teams need one fast view
      combining <strong>EMA medicine authorisation status</strong>, <strong>EU/EEA MedDRA adverse reactions &amp; seriousness</strong>,
      <strong>practical patient precautions &amp; preventive OTC/supplements</strong>, and <strong>recent Bulgaria/EU supply shortages (past 6 months)</strong>.
    </div>
    """,
    unsafe_allow_html=True,
)


# ── Live EMA Medicines Catalogue Lookup ──────────────────────────────────────
ema_matches = cached_ema_meds(search_term, prefer_atc)
if ema_matches:
    # Add EMA EU brand names to aliases when doing manual search
    if st.session_state.active_mode == "manual" and not brand_aliases:
        brand_aliases = [m.medicine_name for m in ema_matches[:4] if m.medicine_name]
        if ema_matches[0].inn:
            inn_name = ema_matches[0].inn.split(";")[0].strip()

st.title(f"{display_name} — EU Safety, Precautions & Shortages")
st.caption(subtitle_note)

if ema_matches:
    top_ema = ema_matches[0]
    other_brands = ", ".join(dict.fromkeys(m.medicine_name for m in ema_matches[:5]))
    ema_link_html = (
        f' • <a href="{top_ema.ema_url}" target="_blank" style="color:#0D9488;font-weight:600;">Official EMA EPAR →</a>'
        if top_ema.ema_url
        else ""
    )
    st.markdown(
        f"""
        <div class="ema-card">
          <strong>EMA European Medicines Register Match:</strong> {other_brands} &nbsp;|&nbsp;
          <strong>INN:</strong> {top_ema.inn} &nbsp;|&nbsp;
          <strong>ATC:</strong> <code>{top_ema.atc_code}</code> &nbsp;|&nbsp;
          <strong>EU Status:</strong> {top_ema.status} &nbsp;|&nbsp;
          <strong>Group:</strong> {top_ema.pharmacotherapeutic_group}{ema_link_html}
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    st.caption(
        "No centrally authorised EMA record matched (many common generics like ibuprofen or amoxicillin are authorised nationally via BDA / national agencies)."
    )


# ── Fetch MedDRA ADRs & Seriousness (or parse uploaded EudraVigilance CSV) ───
adr_summary: EUADRSummary | None = None
if ev_csv is not None:
    try:
        ev_df = pd.read_csv(ev_csv)
        adr_summary = parse_eudravigilance_csv(ev_df, display_name)
    except Exception as exc:
        st.error(f"Could not parse uploaded EudraVigilance CSV: {exc}")
        st.stop()
else:
    try:
        adr_summary = cached_eu_adrs(
            display_name,
            search_term,
            tuple(brand_aliases),
            route_api,
            top_n,
            hide_admin,
        )
    except Exception as exc:
        st.error(str(exc))
        st.stop()


# ── Fetch Shortages (Past 6 Months: Bulgaria Upload + Live EMA EU) ───────────
bg_df_in = None
if bg_csv is not None:
    try:
        bg_df_in = pd.read_csv(bg_csv)
    except Exception as exc:
        st.warning(f"Could not read uploaded Bulgaria BDA/SESPA CSV: {exc}")

if bg_df_in is not None:
    shortages_df = fetch_shortages_last_6_months(
        query=search_term,
        inn=inn_name,
        brand_aliases=brand_aliases,
        cache_dir=CACHE_DIR,
        bg_uploaded_df=bg_df_in,
        months=6,
        include_historical=include_hist_shortages,
    )
else:
    shortages_df = cached_shortages(search_term, inn_name, tuple(brand_aliases), include_hist_shortages)


# ── Top 4 KPI Cards ──────────────────────────────────────────────────────────
top_rx_name = adr_summary.reactions[0].meddra_pt if adr_summary.reactions else "—"
k1, k2, k3, k4 = st.columns(4)
k1.metric("EU/EEA Reports", f"{adr_summary.total_reports:,}")
k2.metric("Serious Cases", f"{adr_summary.serious_pct:.1f}%", delta=f"{adr_summary.serious_reports:,} serious", delta_color="off")
k3.metric("Top MedDRA Reaction", top_rx_name)
k4.metric("Shortages (Past 6 Mo)", len(shortages_df))


# ── SECTION 1: MedDRA Adverse Drug Reactions Table ───────────────────────────
st.divider()
st.markdown('<div class="section-tag">Section 1 • MedDRA Adverse Drug Reactions (EU / EEA)</div>', unsafe_allow_html=True)
st.subheader("Reported Side Effects & Per-Reaction Seriousness")
st.caption(
    f"**Data Scope:** {adr_summary.region_scope}. "
    "Note: EMA's EudraVigilance portal (`adrreports.eu`) does not expose a public REST API; live counts come from EU/EEA-country "
    "MedDRA-coded ICSR reports, and you can also upload an official `adrreports.eu` CSV export in the sidebar."
)

adr_rows = [
    {
        "Adverse Reaction (MedDRA PT)": r.meddra_pt,
        "MedDRA Body System (SOC)": r.meddra_soc,
        "EU Reports": r.total_reports,
        "% of Cases": r.pct_of_cases,
        "Serious Reports": r.serious_reports,
        "Serious %": r.serious_pct,
    }
    for r in adr_summary.reactions
]
adr_df = pd.DataFrame(adr_rows)

max_pct = max([r.pct_of_cases for r in adr_summary.reactions], default=10.0)
st.dataframe(
    adr_df,
    width="stretch",
    hide_index=True,
    column_config={
        "EU Reports": st.column_config.NumberColumn(format="%d"),
        "% of Cases": st.column_config.ProgressColumn(format="%.1f%%", min_value=0.0, max_value=max(max_pct, 1.0)),
        "Serious Reports": st.column_config.NumberColumn(format="%d"),
        "Serious %": st.column_config.ProgressColumn(format="%.0f%%", min_value=0.0, max_value=100.0),
    },
)
st.download_button(
    "⬇️ Download MedDRA ADR Table (CSV)",
    data=adr_df.to_csv(index=False).encode("utf-8"),
    file_name=f"{search_term.lower()}_eu_meddra_adrs.csv",
    mime="text/csv",
)


# ── SECTION 2: Seriousness Breakdown Table & Reporting Countries ─────────────
st.divider()
st.markdown('<div class="section-tag">Section 2 • ICH E2B / EMA Seriousness Profile</div>', unsafe_allow_html=True)
st.subheader("Seriousness Breakdown & Top Reporting EU Countries")

col_s1, col_s2 = st.columns([1.2, 1.0], gap="large")
with col_s1:
    ser_rows = [
        {
            "Seriousness Category": cat,
            "Reports": cnt,
            "% of Total Cases": round((cnt / adr_summary.total_reports) * 100.0, 1) if adr_summary.total_reports else 0.0,
        }
        for cat, cnt in adr_summary.seriousness_breakdown.items()
    ]
    ser_df = pd.DataFrame(ser_rows).sort_values("Reports", ascending=False)
    st.dataframe(
        ser_df,
        width="stretch",
        hide_index=True,
        column_config={
            "Reports": st.column_config.NumberColumn(format="%d"),
            "% of Total Cases": st.column_config.ProgressColumn(format="%.1f%%", min_value=0.0, max_value=100.0),
        },
    )
    st.caption("A single serious case may meet more than one ICH E2B seriousness criterion (e.g., hospitalization + life-threatening).")

with col_s2:
    if adr_summary.country_counts:
        top_c = dict(list(adr_summary.country_counts.items())[:8])
        c_df = pd.DataFrame({"Country": list(top_c.keys()), "Reports": list(top_c.values())}).sort_values("Reports")
        fig_c = go.Figure(go.Bar(x=c_df["Reports"], y=c_df["Country"], orientation="h", marker_color="#0D9488"))
        fig_c.update_layout(
            template="plotly_white",
            title="Top Reporting EU/EEA Countries",
            height=300,
            margin=dict(l=15, r=15, t=38, b=25),
            xaxis_title="Reports",
        )
        st.plotly_chart(fig_c, width="stretch")
    elif adr_summary.yearly_counts:
        fig_y = go.Figure(
            go.Bar(x=list(adr_summary.yearly_counts.keys()), y=list(adr_summary.yearly_counts.values()), marker_color="#0D9488")
        )
        fig_y.update_layout(template="plotly_white", title="Annual Reports", height=300, margin=dict(l=20, r=15, t=38, b=25))
        st.plotly_chart(fig_y, width="stretch")


# ── SECTION 3: Pharmacist Precautions & Preventive Supplements / Adjuncts ────
st.divider()
st.markdown('<div class="section-tag">Section 3 • Clinical Pharmacy Action Plan</div>', unsafe_allow_html=True)
st.subheader(f"Pharmacist Precautions & Preventive Supplements / Supportive Care — {display_name}")
st.caption(
    "Practical patient counseling points and OTC/supplement options to reduce or prevent the reported side effects above "
    "(aligned with EMA SmPC principles — always verify patient allergies, renal/hepatic function, and co-medications)."
)

observed_pts = [r.meddra_pt for r in adr_summary.reactions]
guidance_rows = get_pharmacist_guidance(search_term, observed_pts, is_topical=is_topical)
guidance_df = pd.DataFrame(guidance_rows)

for item in guidance_rows:
    title_txt = html.escape(item["Side Effect / Risk"])
    prec_txt = html.escape(item["Pharmacist Precaution & Counseling"])
    otc_txt = html.escape(item["Preventive / Supportive OTC & Supplements"])
    flag_txt = html.escape(item["Red Flag (Refer to Doctor)"])
    st.markdown(
        f"""
        <div class="counsel-card">
          <div class="counsel-title">{title_txt}</div>
          <div class="counsel-grid">
            <div>
              <div class="counsel-label">🩺 Pharmacist Precaution &amp; Counseling</div>
              <div class="counsel-text">{prec_txt}</div>
            </div>
            <div>
              <div class="counsel-label">💊 Preventive / Supportive OTC &amp; Supplements</div>
              <div class="counsel-text">{otc_txt}</div>
            </div>
          </div>
          <div class="redflag-bar"><strong>🚨 When to Refer to a Doctor:</strong> {flag_txt}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.download_button(
    "⬇️ Download Pharmacist Counseling Sheet (CSV)",
    data=guidance_df.to_csv(index=False).encode("utf-8"),
    file_name=f"{search_term.lower()}_pharmacist_counseling.csv",
    mime="text/csv",
)


# ── SECTION 4: Shortages Table — Bulgaria & EU (Past 6 Months) ───────────────
st.divider()
six_mo_start = (date.today() - timedelta(days=183)).strftime("%b %Y")
six_mo_end = date.today().strftime("%b %Y")
st.markdown('<div class="section-tag">Section 4 • Supply Chain Monitoring (Past 6 Months)</div>', unsafe_allow_html=True)
st.subheader(f"Medicine Shortages — Bulgaria & EU ({six_mo_start} – {six_mo_end})")
st.caption(
    "Checks live official **EMA EU shortages** (affecting EU Member States including Bulgaria) and any uploaded weekly "
    "**Bulgarian BDA / SESPA (Art. 217в)** list. Table stays empty when no verified shortage records exist for the past 6 months. "
    "Official Bulgaria portal: [sespa.mh.government.bg](https://sespa.mh.government.bg/) · [bda.bg/bg/sespa](https://www.bda.bg/bg/sespa)."
)

st.dataframe(shortages_df, width="stretch", hide_index=True)
if shortages_df.empty:
    st.caption(
        f"No verified Bulgaria / EMA shortage records found for **{display_name}** in the past 6 months "
        f"({six_mo_start} – {six_mo_end}). *(You can check 'Include historical EMA shortages' in the sidebar or upload a weekly BDA/SESPA CSV.)*"
    )


# ── Regulatory Limitations & Portfolio Footer ────────────────────────────────
st.warning(
    "**Pharmacovigilance & Clinical Disclaimer:** Spontaneous ADR reports cannot prove causality or true incidence rates "
    "(no denominator of total exposed patients; subject to underreporting and co-medication confounding). "
    "Always cross-verify clinical counseling with the official EMA Summary of Product Characteristics (SmPC) and national BDA guidance."
)

st.markdown(
    """
    <div class="footer-bar">
      <span><strong>BioVigilance EU</strong> • Built by Maria Grigorova (MPharm) • EMA Open Data, MedDRA ICSRs &amp; Clinical Pharmacy Counseling.</span>
      <span><a href="https://github.com/mariagrva" target="_blank">GitHub Portfolio →</a></span>
    </div>
    """,
    unsafe_allow_html=True,
)
