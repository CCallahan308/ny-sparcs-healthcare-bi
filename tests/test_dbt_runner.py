"""Unit tests for src.dbt_runner argument building and failure handling (no dbt run)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from src import dbt_runner


@pytest.fixture()
def calls(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[tuple[list[str], dict]]:
    """Record dbt invocations instead of running them; packages look missing."""
    recorded: list[tuple[list[str], dict]] = []
    monkeypatch.setattr(dbt_runner, "DBT_PROJECT_DIR", tmp_path / "proj")
    (tmp_path / "proj").mkdir()
    (tmp_path / "proj" / "profiles.example.yml").write_text("sparcs_dbt: {}\n")
    monkeypatch.delenv("DBT_PROFILES_DIR", raising=False)
    monkeypatch.setattr(
        dbt_runner,
        "_invoke",
        lambda args, env, timeout: recorded.append((args, dict(env))),
    )
    return recorded


def test_deps_never_gets_target_path(calls, tmp_path: Path) -> None:
    # Regression: `dbt deps` exits 2 on --target-path, which broke fresh clones.
    dbt_runner.run_dbt_build(tmp_path / "x.duckdb", target_path=tmp_path / "target")
    deps, build = calls[0][0], calls[1][0]
    assert deps[0] == "deps" and "--target-path" not in deps
    assert build[0] == "build" and "--target-path" in build
    assert build[build.index("--target") + 1] == "dev"


def test_build_passes_absolute_db_path_and_json_vars(calls, tmp_path: Path) -> None:
    dbt_runner.run_dbt_build(tmp_path / "x.duckdb", dbt_vars={"min_drg_volume": 1})
    args, env = calls[-1]
    assert env["SPARCS_DUCKDB_PATH"] == str((tmp_path / "x.duckdb").resolve())
    assert json.loads(args[args.index("--vars") + 1]) == {"min_drg_volume": 1}


def test_example_profile_used_when_no_profiles_yml(calls, tmp_path: Path) -> None:
    dbt_runner.run_dbt_build(tmp_path / "x.duckdb")
    profiles_dir = Path(calls[-1][0][calls[-1][0].index("--profiles-dir") + 1])
    assert profiles_dir != dbt_runner.DBT_PROJECT_DIR  # temporary copy, cleaned up after


def test_nonzero_exit_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, returncode=1)
    )
    with pytest.raises(dbt_runner.DbtRunError, match="exit code 1"):
        dbt_runner._invoke(["build"], {}, timeout_seconds=5)


def test_timeout_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    def slow(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="dbt", timeout=5)

    monkeypatch.setattr(subprocess, "run", slow)
    with pytest.raises(dbt_runner.DbtRunError, match="exceeded 5s"):
        dbt_runner._invoke(["build"], {}, timeout_seconds=5)
