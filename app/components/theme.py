"""Visual system: calm neutrals, one brand teal, one alert color.

Cards on a soft canvas, tabular numerals, recessive grids. The accent marks
selection and data; the alert color marks defined exception rules only.
Categorical payer hues are validated for color-vision deficiency (adjacent
pairs, light surface) and always ship with a legend or labels.
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.components import data  # noqa: E402

# Brand and UI ink.
ACCENT = "#0F6E63"  # brand teal: UI accents, single-series marks
ACCENT_SOFT = "#4C9A8E"
ACCENT_PALE = "#8FC3BA"
ACCENT_TINT = "#E8F3F1"
ALERT = "#B3261E"
TEXT = "#1D2523"
MUTED = "#5A6462"
GRID = "#EBEFEE"
PANEL = "#FFFFFF"
CANVAS = "#F5F7F6"
BORDER = "#E2E8E6"

# Categorical slots, fixed order (validated: chroma, CVD and normal-vision
# separation on adjacent pairs). Teal is the data step of the brand hue.
SERIES = ["#0E8C7A", "#257DE0", "#F47230", "#6A4CE2", "#F2A600", "#EE7FAC"]

PAYER_COLORS = {
    "Medicare": SERIES[0],
    "Medicaid": SERIES[1],
    "Private": SERIES[2],
    "Managed Care": SERIES[3],
    "Self-Pay": SERIES[4],
    "Other Government": SERIES[5],
    # Residual buckets fold to neutrals rather than generated hues.
    "Other": "#9AA3A1",
    "Unknown": "#C9CFCD",
}

FONT_STACK = "Inter, Segoe UI, Roboto, Helvetica Neue, Arial, sans-serif"

_CSS = """
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

  html, body, [data-testid="stAppViewContainer"], [data-testid="stSidebar"],
  [data-testid="stMarkdownContainer"], h1, h2, h3, h4, h5, button, input, textarea, select {
    font-family: Inter, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    font-feature-settings: "cv11", "ss01";
  }
  /* Streamlit sets its own heading font with a more specific rule. */
  [data-testid="stHeading"], [data-testid="stHeading"] *,
  [data-testid="stMarkdownContainer"] :is(h1, h2, h3, h4, h5, h6) {
    font-family: Inter, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif !important;
  }
  [data-testid="stAppViewContainer"] {background: #F5F7F6;}
  [data-testid="stHeader"] {background: rgba(245, 247, 246, .85); backdrop-filter: blur(6px);}
  .block-container {max-width: 1200px; padding-top: 3.6rem; padding-bottom: 3rem;}

  /* Page header */
  .kicker {display: inline-flex; align-items: center; gap: 8px; font-size: 11.5px;
    letter-spacing: .1em; text-transform: uppercase; font-weight: 600; color: #0F6E63;
    background: #E8F3F1; border: 1px solid #CFE5E1; border-radius: 999px;
    padding: 4px 12px; margin-bottom: 10px;}
  .kicker::before {content: ""; width: 6px; height: 6px; border-radius: 50%;
    background: #0E8C7A; box-shadow: 0 0 0 3px rgba(14, 140, 122, .18);}
  [data-testid="stMarkdownContainer"] h1 {font-size: 32px; line-height: 1.15;
    letter-spacing: -0.022em; color: #1D2523; padding: 0 0 6px; font-weight: 700;}
  .subhead {color: #5A6462; font-size: 15.5px; line-height: 1.55; max-width: 72ch;
    margin-bottom: 6px;}
  h3 {font-size: 18px; color: #1D2523; letter-spacing: -0.01em; font-weight: 650;}
  h4 {font-size: 15px; color: #1D2523; margin: 10px 0 8px; font-weight: 650;
    display: flex; align-items: center; gap: 10px;}
  h4::before {content: ""; width: 4px; height: 16px; border-radius: 2px; background: #0E8C7A;}
  .caption, [data-testid="stCaptionContainer"] {color: #5A6462; font-size: 12.5px;}

  /* KPI cards */
  [data-testid="stMetric"] {background: #FFFFFF; border: 1px solid #E2E8E6;
    border-radius: 14px; padding: 16px 18px 14px; position: relative; overflow: hidden;
    box-shadow: 0 1px 2px rgba(16, 24, 22, .04), 0 6px 16px -8px rgba(16, 24, 22, .10);
    transition: box-shadow .15s ease, transform .15s ease;}
  [data-testid="stMetric"]::before {content: ""; position: absolute; inset: 0 0 auto 0;
    height: 3px; background: linear-gradient(90deg, #0F6E63, #0E8C7A 60%, #8FC3BA);}
  [data-testid="stMetric"]:hover {transform: translateY(-1px);
    box-shadow: 0 2px 4px rgba(16, 24, 22, .05), 0 12px 24px -10px rgba(16, 24, 22, .18);}
  [data-testid="stMetricLabel"] p {font-size: 11.5px; color: #5A6462; font-weight: 600;
    letter-spacing: .06em; text-transform: uppercase;}
  [data-testid="stMetricValue"] {font-size: 28px; font-weight: 700; color: #1D2523;
    letter-spacing: -0.02em; font-variant-numeric: tabular-nums;}
  [data-testid="stMetricDelta"] {font-variant-numeric: tabular-nums;}

  /* Charts, tables and expanders sit on white cards */
  /* Card on the frame around the chart: padding on the chart itself would
     shrink Plotly's fixed-height canvas and clip the axis labels. */
  [data-testid="stFullScreenFrame"]:has(> [data-testid="stPlotlyChart"]) {
    background: #FFFFFF; border: 1px solid #E2E8E6; border-radius: 14px;
    padding: 10px 12px 6px; box-shadow: 0 1px 2px rgba(16, 24, 22, .04);}
  [data-testid="stDataFrame"] {border: 1px solid #E2E8E6; border-radius: 12px;
    overflow: hidden; background: #FFFFFF;}
  [data-testid="stExpander"] details {background: #FFFFFF; border: 1px solid #E2E8E6;
    border-radius: 12px;}
  [data-testid="stExpander"] summary p {font-weight: 600; color: #1D2523;}
  [data-testid="stAlert"] {border-radius: 12px;}
  [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) {
    background: #E8F3F1; border: 1px solid #CFE5E1; color: #0B4F47;}
  [data-testid="stAlertContentInfo"] p {color: #0B4F47;}

  /* Markdown tables (Home page guide, Data Quality notes) */
  [data-testid="stMarkdownContainer"] table {border-collapse: separate; border-spacing: 0;
    width: 100%; background: #FFFFFF; border: 1px solid #E2E8E6; border-radius: 12px;
    overflow: hidden; font-size: 14px;}
  [data-testid="stMarkdownContainer"] th {background: #F0F4F3; color: #3D4644;
    font-weight: 600; text-align: left; font-size: 12px; letter-spacing: .05em;
    text-transform: uppercase;}
  [data-testid="stMarkdownContainer"] th, [data-testid="stMarkdownContainer"] td {
    border: none; border-bottom: 1px solid #EBEFEE; padding: 10px 14px;}
  [data-testid="stMarkdownContainer"] tr:last-child td {border-bottom: none;}

  /* Home page cards */
  .q-card {background: #FFFFFF; border: 1px solid #E2E8E6; border-radius: 14px;
    padding: 16px 18px; height: 100%; min-height: 132px;
    box-shadow: 0 1px 2px rgba(16, 24, 22, .04);}
  .q-card .q-num {font-size: 11.5px; font-weight: 700; color: #0E8C7A; letter-spacing: .08em;}
  .q-card .q-title {font-size: 16px; font-weight: 650; color: #1D2523; margin: 4px 0 6px;}
  .q-card .q-body {font-size: 13.5px; color: #5A6462; line-height: 1.5;}
  .hero-band {background: linear-gradient(135deg, #0B4F47 0%, #0F6E63 55%, #13897A 100%);
    color: #FFFFFF; border-radius: 18px; padding: 26px 28px; margin: 6px 0 18px;
    box-shadow: 0 12px 30px -14px rgba(11, 79, 71, .55);}
  .hero-band .hero-label {font-size: 12px; letter-spacing: .1em; text-transform: uppercase;
    opacity: .78; font-weight: 600;}
  .hero-band .hero-grid {display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 18px; margin-top: 12px;}
  .hero-band .hero-value {font-size: 30px; font-weight: 700; letter-spacing: -0.02em;
    font-variant-numeric: tabular-nums;}
  .hero-band .hero-note {font-size: 13px; opacity: .82;}

  /* Sidebar */
  [data-testid="stSidebar"] {background: #FFFFFF; border-right: 1px solid #E2E8E6;}
  [data-testid="stSidebar"] * {font-size: 13.5px;}
  [data-testid="stSidebarNav"]::before {content: "NY SPARCS  ·  Operations BI";
    display: block; margin: 6px 16px 10px; padding: 10px 12px; border-radius: 10px;
    background: linear-gradient(135deg, #0B4F47, #0E8C7A); color: #FFFFFF;
    font-weight: 700; font-size: 13px; letter-spacing: .02em;}
  [data-testid="stSidebarNav"] a[aria-current="page"] {background: #E8F3F1;}
  [data-testid="stSidebarNav"] a[aria-current="page"] span {color: #0F6E63; font-weight: 650;}
  [data-testid="stExpandSidebarButton"],
  [data-testid="stSidebarCollapseButton"] button {min-width: 44px; min-height: 44px;}
  [data-baseweb="slider"] [role="track"] {background: #DCE4E2 !important;}
  [data-baseweb="slider"] [role="track"] > div {background: #4C9A8E !important;}
  [data-baseweb="tag"] {background: #E8F3F1 !important; color: #0F6E63 !important;}

  @media (max-width: 640px) {
    .block-container {padding-top: 3.2rem; padding-bottom: 1.5rem;}
    [data-testid="stMarkdownContainer"] h1 {font-size: 25px;}
    .subhead {font-size: 14px; line-height: 1.45;}
    .hero-band .hero-grid {grid-template-columns: 1fr;}
    [data-testid="stAlert"] [data-testid="stMarkdownContainer"] p {
      font-size: 13px; line-height: 1.4;}
  }
</style>
"""


def apply_theme() -> None:
    """Inject the visual system. Idempotent; called at the top of every page."""
    st.markdown(_CSS, unsafe_allow_html=True)


def page_header(
    kicker: str,
    title: str,
    subhead: str,
    *,
    mart_name: str = "run_metadata.json",
) -> None:
    """Consistent page header: context line, business question, scope note."""
    st.markdown(f'<div class="kicker">{kicker}</div>', unsafe_allow_html=True)
    st.markdown(f"# {title}")
    st.markdown(f'<div class="subhead">{subhead}</div>', unsafe_allow_html=True)
    st.markdown("")
    if data.is_demo_mart(mart_name):
        metadata = data.load_demo_run_metadata()
        scope = "This view uses committed public-data sample marts."
        if metadata:
            samples = ", ".join(
                f"{entry['year']} ({entry['rows']:,} records)" for entry in metadata["staged_years"]
            )
            scope = f"Public record samples: {samples}."
        st.info(
            "**Sample data demo.** Sample aggregates, not statewide totals or hospital "
            "performance findings."
        )
        with st.expander("Sample years and provenance"):
            st.markdown(scope)
            st.markdown("Limited years can leave control-chart baselines unavailable.")


def definitions_expander() -> None:
    """Visible definitions and limitations, on every analytical page."""
    with st.expander("Definitions and limitations"):
        st.markdown(
            "- Time grain is annual; the de-identified source strips day and month.\n"
            "- Costs are DOH-derived estimates; charges are never reimbursement.\n"
            "- Payer views are exposure (share of discharges and estimated cost), "
            "not margin.\n"
            "- Facility comparisons are APR-DRG-aware and suppressed at low volume.\n"
            "- 2020 is an assignable-cause period: shown in series, excluded from "
            "control-chart baselines.\n"
            "- Signals are for investigation, never causal findings."
        )
