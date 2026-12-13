"""Run the dbt project (sparcs_dbt/) in-process against a DuckDB file.

dbt owns the staging, intermediate and mart SQL; this module only resolves
paths and profiles, runs `dbt deps` when packages are missing, and runs
`dbt build`. A failed build (model error or failed test) raises, so no Parquet export
runs on data that did not pass its tests.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path

from src.config import PROJECT_ROOT, get_logger

logger = get_logger(__name__)

DBT_PROJECT_DIR = PROJECT_ROOT / "sparcs_dbt"
# Schema the dev (DuckDB) target builds into; see profiles.example.yml.
DBT_SCHEMA = "analytics"
# Discharge-level model that replaces the legacy stg_normalized table.
DBT_NORMALIZED_RELATION = f"{DBT_SCHEMA}.int_discharges_enriched"
# Upper bound for one dbt command. A full 2009-2024 build is the slow case.
DEFAULT_TIMEOUT_SECONDS = 2 * 60 * 60


class DbtRunError(RuntimeError):
    """A dbt command did not succeed (compile error, failed model or failed test)."""


@contextmanager
def _profiles_dir() -> Iterator[Path]:
    """Yield a directory holding profiles.yml.

    Order: DBT_PROFILES_DIR, then sparcs_dbt/profiles.yml, then a temporary
    copy of the committed profiles.example.yml (enough for the DuckDB target).
    """
    configured = os.environ.get("DBT_PROFILES_DIR")
    if configured:
        yield Path(configured)
        return
    if (DBT_PROJECT_DIR / "profiles.yml").exists():
        yield DBT_PROJECT_DIR
        return
    with tempfile.TemporaryDirectory(prefix="sparcs_dbt_profiles_") as scratch:
        shutil.copyfile(DBT_PROJECT_DIR / "profiles.example.yml", Path(scratch) / "profiles.yml")
        yield Path(scratch)


def _invoke(args: list[str], env: Mapping[str, str], timeout_seconds: int) -> None:
    """Run one dbt command in a child process with the current interpreter.

    A child process (not dbtRunner in-process) releases dbt-duckdb's handle
    on the database file when it exits, so the caller can reopen the file.
    """
    command = [sys.executable, "-c", "from dbt.cli.main import cli; cli()", *args]
    logger.info("dbt %s", " ".join(args))
    try:
        completed = subprocess.run(command, check=False, env=dict(env), timeout=timeout_seconds)
    except subprocess.TimeoutExpired as error:
        raise DbtRunError(f"dbt {args[0]} exceeded {timeout_seconds}s") from error
    if completed.returncode != 0:
        raise DbtRunError(
            f"dbt {args[0]} failed with exit code {completed.returncode}; "
            "see the output above or sparcs_dbt/logs/dbt.log"
        )


def run_dbt_build(
    db_path: Path,
    *,
    dbt_vars: Mapping[str, object] | None = None,
    target_path: Path | None = None,
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
) -> None:
    """Run `dbt build --target dev` against `db_path`; raise DbtRunError on failure."""
    project = ["--project-dir", str(DBT_PROJECT_DIR)]
    # `dbt deps` rejects --target-path, so only `build` gets it.
    target = ["--target-path", str(target_path)] if target_path is not None else []
    # The child gets its own environment; this process's os.environ is not changed.
    env = {**os.environ, "SPARCS_DUCKDB_PATH": str(db_path.resolve())}
    with _profiles_dir() as profiles:
        if not (DBT_PROJECT_DIR / "dbt_packages").exists():
            _invoke(["deps", *project, "--profiles-dir", str(profiles)], env, timeout_seconds)
        args = ["build", *project, *target, "--profiles-dir", str(profiles), "--target", "dev"]
        if dbt_vars:
            args += ["--vars", json.dumps(dict(dbt_vars))]  # JSON is valid YAML
        _invoke(args, env, timeout_seconds)
