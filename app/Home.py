"""Home: the business problem, what each page answers, and the ground rules."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.components import data, theme  # noqa: E402

theme.apply_theme()
st.set_page_config(page_title="NY SPARCS Healthcare Operations BI", page_icon=None)

theme.page_header(
    "NY SPARCS Healthcare Operations BI",
    "Where do cost and throughput concentrate, and which facilities stand out?",
    "In-house analytics on New York State's public, de-identified inpatient "
    "discharge data (SPARCS), 2009-2024.",
)

st.markdown(
    """
New York hospital systems operate on thin margins driven by payer mix, case
complexity, and length of stay. This system gives a finance and operations
committee one view of where estimated cost and throughput concentrate by
facility, service line, and payer, which facilities show potential outlier
signals after accounting for case mix, and which annual metrics have moved
beyond their historical process behavior.
"""
)

metadata = data.load_run_metadata()
if metadata:
    years = [entry["year"] for entry in metadata["staged_years"]]
    rows = sum(entry["rows"] for entry in metadata["staged_years"])
    facilities = max(entry.get("distinct_facilities", 0) for entry in metadata["staged_years"])
    st.markdown(
        '<div class="hero-band"><div class="hero-label">Current build</div>'
        '<div class="hero-grid">'
        f'<div><div class="hero-value">{rows:,}</div>'
        '<div class="hero-note">discharge records staged</div></div>'
        f'<div><div class="hero-value">{len(years)} years</div>'
        f'<div class="hero-note">{min(years)} to {max(years)}</div></div>'
        f'<div><div class="hero-value">{facilities:,}</div>'
        '<div class="hero-note">facilities in the largest year</div></div>'
        "</div></div>",
        unsafe_allow_html=True,
    )
    st.caption(
        f"Marts built {metadata['generated_utc']} by `scripts/run_pipeline.py` "
        "(dbt build, then Parquet export). Estimated costs are DOH-derived "
        "estimates; charges are not reimbursement."
    )
else:
    st.info(
        "No marts have been built yet. Run `python scripts/run_pipeline.py` to "
        "build them from downloaded SPARCS files."
    )

st.markdown("#### What each page answers")
benchmark_scope = (
    "sample" if data.is_demo_mart("facility_drg_benchmarks.parquet") else "selected data"
)
page_guide = [
    (
        "Executive Summary",
        "Where do volume, cost, and throughput stand for the selected scope, "
        "and how do they compare with the prior year?",
    ),
    (
        "Service Lines",
        "Which service lines and APR-DRGs concentrate estimated cost, and which are moving?",
    ),
    (
        "Payer Exposure",
        "How are discharges and estimated cost distributed across payer "
        "classes, and how concentrated is that exposure?",
    ),
    (
        "Facility Benchmarks",
        f"Which facilities differ from patterns in the {benchmark_scope} after adjusting for "
        "case mix, and by how much?",
    ),
    (
        "Process Control",
        "Which annual metrics show signals for investigation rather than routine variation?",
    ),
    (
        "Data Quality",
        "What is in the data, what is missing, and what should not be compared across years?",
    ),
]
for row_start in range(0, len(page_guide), 3):
    columns = st.columns(3)
    for offset, (page, question) in enumerate(page_guide[row_start : row_start + 3]):
        number = row_start + offset + 1
        columns[offset].markdown(
            f'<div class="q-card"><div class="q-num">{number:02d}</div>'
            f'<div class="q-title">{page}</div><div class="q-body">{question}</div></div>',
            unsafe_allow_html=True,
        )
    st.markdown("")

theme.definitions_expander()

st.markdown(
    '<div class="caption">Source: Hospital Inpatient Discharges (SPARCS '
    "De-Identified), New York State Department of Health, health.data.ny.gov. "
    "Public use data; no patient-level records.</div>",
    unsafe_allow_html=True,
)
