"""Export the raw discharges table from DuckDB to Parquet for `bq load`.

The BigQuery target reads the same raw table the DuckDB loader builds
(stg_discharges), so the cloud build starts from identical rows. Run after
`python scripts/run_pipeline.py` on the 50k-row samples:

    python scripts/export_raw_for_bigquery.py
    bq load --source_format=PARQUET --replace \
        "$SPARCS_BQ_PROJECT:sparcs_raw.stg_discharges" "data/bigquery_export/*.parquet"

One file per source year keeps each upload small. The BigQuery sandbox has a
10 GiB lifetime storage limit, so load the samples, not the full extracts.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import duckdb

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.config import DATA_ROOT, DUCKDB_PATH  # noqa: E402

DEFAULT_OUT_DIR = DATA_ROOT / "bigquery_export"
# Refuse to export more than this many bytes in total: a guard against
# pushing full extracts into a sandbox project by mistake.
MAX_TOTAL_BYTES = 2 * 1024**3


def export_raw(db_path: Path, out_dir: Path) -> dict[int, Path]:
    """Write stg_discharges to one Parquet file per source_year; returns the files."""
    if not db_path.exists():
        raise FileNotFoundError(f"no DuckDB database at {db_path}; run scripts/run_pipeline.py")
    out_dir.mkdir(parents=True, exist_ok=True)
    conn = duckdb.connect(str(db_path), read_only=True)
    try:
        years = [
            int(row[0])
            for row in conn.execute(
                "SELECT DISTINCT source_year FROM main.stg_discharges ORDER BY 1"
            ).fetchall()
        ]
        if not years:
            raise ValueError("main.stg_discharges is empty; nothing to export")
        written: dict[int, Path] = {}
        for year in years:
            destination = out_dir / f"stg_discharges_{year}.parquet"
            conn.execute(
                f"COPY (SELECT * FROM main.stg_discharges WHERE source_year = {year}) "
                f"TO '{destination.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)"
            )
            written[year] = destination
    finally:
        conn.close()
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--db", type=Path, default=DUCKDB_PATH, help="source DuckDB file")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_DIR, help="output directory")
    args = parser.parse_args()
    try:
        files = export_raw(args.db, args.out)
    except (FileNotFoundError, ValueError, duckdb.Error) as error:
        print(f"export failed: {error}", file=sys.stderr)
        return 1
    total = sum(path.stat().st_size for path in files.values())
    for year, path in files.items():
        print(f"{year}: {path} ({path.stat().st_size:,} bytes)")
    if total > MAX_TOTAL_BYTES:
        print(
            f"export is {total:,} bytes, above the {MAX_TOTAL_BYTES:,}-byte sandbox guard; "
            "rebuild from the 50k-row samples before loading",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
