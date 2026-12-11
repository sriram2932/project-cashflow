"""End-to-end tests for the project-cashflow CLI."""

from __future__ import annotations

import json
import subprocess
import sys

import pytest

BOQ = "data/sample_boq.csv"
ACTUALS = "data/sample_actuals.csv"


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "project_cashflow", *args],
        capture_output=True,
        text=True,
    )


def test_cli_forecast_prints_report():
    result = run_cli("forecast", BOQ)
    assert result.returncode == 0
    assert "Project cashflow forecast" in result.stdout
    assert "SGD 12,400,000.00" in result.stdout
    assert "Apr 2027" in result.stdout


def test_cli_forecast_json(tmp_path):
    out = tmp_path / "forecast.json"
    result = run_cli("forecast", BOQ, "--format", "json", "--output", str(out))
    assert result.returncode == 0
    data = json.loads(out.read_text())
    assert data["summary"]["contract_sum"] == pytest.approx(12_400_000)
    assert len(data["months"]) == 9


def test_cli_forecast_csv(tmp_path):
    out = tmp_path / "forecast.csv"
    result = run_cli("forecast", BOQ, "--csv", str(out))
    assert result.returncode == 0
    lines = out.read_text().strip().splitlines()
    assert len(lines) == 10  # header plus 9 months
    assert lines[-1].startswith("2027-06,620109.59,12400000.00,100.00,")


def test_cli_forecast_markdown(tmp_path):
    out = tmp_path / "report.md"
    result = run_cli(
        "forecast", BOQ, "--format", "markdown", "--output", str(out)
    )
    assert result.returncode == 0
    assert out.read_text().startswith("# Project cashflow forecast")


def test_cli_compare_reports_variance():
    result = run_cli("compare", BOQ, ACTUALS)
    assert result.returncode == 0
    assert "Forecast against actuals" in result.stdout
    assert "-425,265.73" in result.stdout
    assert "0.24 months behind" in result.stdout


def test_cli_summary():
    result = run_cli("summary", BOQ)
    assert result.returncode == 0
    assert "Contract sum: SGD 12,400,000.00" in result.stdout
    assert "Peak month: 2027-04" in result.stdout
    assert "Halfway point: 2027-03" in result.stdout


def test_cli_no_retention():
    result = run_cli("forecast", BOQ, "--retention", "0")
    assert result.returncode == 0
    assert "Retention held at 0%" in result.stdout


def test_cli_missing_file_is_exit_2():
    result = run_cli("forecast", "data/nope.csv")
    assert result.returncode == 2
    assert "Error:" in result.stderr


def test_cli_bad_retention_is_exit_2():
    result = run_cli("forecast", BOQ, "--retention", "2")
    assert result.returncode == 2


def test_cli_no_command_is_exit_2():
    result = run_cli()
    assert result.returncode == 2
