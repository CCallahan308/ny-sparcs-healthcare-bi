"""Load the three schema-era test fixtures into a DuckDB file for dbt.

CI and local checks use this to run `dbt build` without downloading SPARCS:

    python scripts/load_fixture_sample.py data/processed/ci_sample.duckdb
    SPARCS_DUCKDB_PATH=$PWD/data/processed/ci_sample.duckdb dbt build --target dev
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import duckdb

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src import ingest  # noqa: E402

FIXTURES = PROJECT_ROOT / "tests" / "fixtures"
FIXTURE_YEARS = {
    "sparcs_2009_style.csv": 2009,
    "sparcs_2011_style.csv": 2011,
    "sparcs_2024_style.csv": 2024,
}


def load_fixtures(db_path: Path) -> int:
    """Rebuild the raw stg_discharges table from the fixtures; returns rows loaded."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = duckdb.connect(str(db_path))
    try:
        ingest.reset_staging(conn)
        return sum(
            ingest.ingest_file(conn, FIXTURES / name, year) for name, year in FIXTURE_YEARS.items()
        )
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("db_path", type=Path, help="DuckDB file to create or overwrite")
    args = parser.parse_args()
    rows = load_fixtures(args.db_path.resolve())
    print(f"loaded {rows} fixture rows into {args.db_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
