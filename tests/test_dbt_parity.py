"""Parity: the dbt marts must reproduce the legacy SQL marts.

Builds both from the same three schema-era fixtures:
  * legacy: sql/staging + sql/marts executed directly (src.transform),
  * dbt:    `dbt build --target dev` on a copy of the same raw table.
Then compares row counts, column lists and 3-4 additive totals per mart, and
the dbt cost index against src.metrics.compute_facility_benchmarks.

Optional: set SPARCS_COMPARE_DEMO_MARTS=1 after rebuilding data/marts from
the 50k samples (see demo_marts/README.md) to compare those against the
committed demo_marts/ Parquet files the same way.
"""

from __future__ import annotations

import math
import os
import shutil
from pathlib import Path

import duckdb
import pandas as pd
import pytest
from src import ingest
from src.config import DEMO_MARTS_DIR, MART_EXPORTS, MARTS_DIR
from src.metrics import compute_facility_benchmarks
from src.transform import run_transformations

pytest.importorskip("dbt.adapters.duckdb", reason="dbt-duckdb not installed")

from src.dbt_runner import DBT_SCHEMA, run_dbt_build  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"
FIXTURE_YEARS = {
    "sparcs_2009_style.csv": 2009,
    "sparcs_2011_style.csv": 2011,
    "sparcs_2024_style.csv": 2024,
}
TOTAL_COLUMNS = ("discharges", "estimated_cost", "los_days_sum", "high_severity_discharges")
# Fixture volumes are tiny; thresholds of 1 make every facility indexable.
LOW_THRESHOLDS = {"min_drg_volume": 1, "min_facility_volume": 1}


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    """Legacy and dbt builds of the fixtures; returns their paths."""
    root = tmp_path_factory.mktemp("parity")
    legacy_db = root / "legacy.duckdb"
    conn = duckdb.connect(str(legacy_db))
    try:
        ingest.ensure_staging(conn)
        for name, year in FIXTURE_YEARS.items():
            ingest.ingest_file(conn, FIXTURES / name, year)
    finally:
        conn.close()
    dbt_db = root / "dbt.duckdb"
    shutil.copyfile(legacy_db, dbt_db)  # identical raw input for both paths

    legacy_marts = root / "legacy_marts"
    conn = duckdb.connect(str(legacy_db))
    try:
        run_transformations(conn, legacy_marts)
    finally:
        conn.close()

    run_dbt_build(dbt_db, dbt_vars=LOW_THRESHOLDS, target_path=root / "dbt_target")
    return {"dbt_db": dbt_db, "legacy_marts": legacy_marts}


def _mart_frame(db_path: Path, mart: str) -> pd.DataFrame:
    conn = duckdb.connect(str(db_path), read_only=True)
    try:
        return conn.execute(f"SELECT * FROM {DBT_SCHEMA}.{mart}").df()
    finally:
        conn.close()


def _assert_same_totals(old: pd.DataFrame, new: pd.DataFrame, label: str) -> None:
    assert len(new) == len(old), f"{label}: row count {len(new)} != {len(old)}"
    assert list(new.columns) == list(old.columns), f"{label}: column list changed"
    for column in TOTAL_COLUMNS:
        if column in old.columns:
            old_total, new_total = float(old[column].sum()), float(new[column].sum())
            assert math.isclose(new_total, old_total, rel_tol=1e-9, abs_tol=0.01), (
                f"{label}.{column}: {new_total} != {old_total}"
            )


@pytest.mark.parametrize("mart,file_name", sorted(MART_EXPORTS.items()))
def test_dbt_mart_matches_legacy(built: dict[str, Path], mart: str, file_name: str) -> None:
    old = pd.read_parquet(built["legacy_marts"] / file_name)
    new = _mart_frame(built["dbt_db"], mart)
    _assert_same_totals(old, new, mart)


def test_process_control_values_match_legacy(built: dict[str, Path]) -> None:
    keys = ["metric", "series_id", "discharge_year"]
    old = pd.read_parquet(built["legacy_marts"] / "process_control_series.parquet")
    new = _mart_frame(built["dbt_db"], "mart_process_control_series")
    merged = old.merge(new, on=keys, suffixes=("_old", "_new"), validate="one_to_one")
    assert len(merged) == len(old)
    pd.testing.assert_series_equal(
        merged["value_new"], merged["value_old"], check_names=False, rtol=1e-9
    )


def test_cost_index_matches_python_method(built: dict[str, Path]) -> None:
    detail = _mart_frame(built["dbt_db"], "mart_facility_drg_benchmarks")
    dbt_index = _mart_frame(built["dbt_db"], "mart_facility_cost_index")
    assert not dbt_index.empty, "fixtures should yield at least one indexed facility"
    for year, frame in detail.groupby("discharge_year"):
        expected = compute_facility_benchmarks(
            frame,
            min_drg_volume=LOW_THRESHOLDS["min_drg_volume"],
            min_facility_volume=LOW_THRESHOLDS["min_facility_volume"],
        ).set_index("facility_id")
        actual = dbt_index[dbt_index["discharge_year"] == year].set_index("facility_id")
        assert sorted(actual.index) == sorted(expected.index), f"{year}: facility set differs"
        for column in ("cost_index", "expected_benchmark_cost", "cost_index_percentile"):
            pd.testing.assert_series_equal(
                actual.loc[expected.index, column].astype("float64"),
                expected[column].astype("float64"),
                check_names=False,
                rtol=1e-9,
                obj=f"{year} {column}",
            )


@pytest.mark.skipif(
    os.environ.get("SPARCS_COMPARE_DEMO_MARTS") != "1",
    reason="set SPARCS_COMPARE_DEMO_MARTS=1 after rebuilding data/marts from the 50k samples",
)
@pytest.mark.parametrize("file_name", sorted(MART_EXPORTS.values()))
def test_rebuilt_sample_marts_match_committed_demo(file_name: str) -> None:
    old = pd.read_parquet(DEMO_MARTS_DIR / file_name)
    new = pd.read_parquet(MARTS_DIR / file_name)
    _assert_same_totals(old, new, file_name)
