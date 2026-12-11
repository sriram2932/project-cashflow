"""Tests for loading actuals and comparing them with the forecast."""

from __future__ import annotations

import pytest

from project_cashflow.actuals import compare, load_actuals
from project_cashflow.forecast import forecast
from project_cashflow.model import CashflowError


def test_load_actuals_sample():
    actuals = load_actuals("data/sample_actuals.csv")
    assert len(actuals) == 5
    assert actuals[0] == ("2026-10", 462_300.0)
    assert actuals[-1] == ("2027-02", 1_642_300.0)


def test_load_actuals_sorts_months(tmp_path):
    path = tmp_path / "actuals.csv"
    path.write_text("month,value\n2026-11,200\n2026-10,100\n")
    assert load_actuals(path) == [("2026-10", 100.0), ("2026-11", 200.0)]


def test_load_actuals_bad_month(tmp_path):
    path = tmp_path / "actuals.csv"
    path.write_text("month,value\nOct 2026,100\n")
    with pytest.raises(CashflowError, match="bad month"):
        load_actuals(path)


def test_load_actuals_duplicate_month(tmp_path):
    path = tmp_path / "actuals.csv"
    path.write_text("month,value\n2026-10,100\n2026-10,200\n")
    with pytest.raises(CashflowError, match="duplicate month"):
        load_actuals(path)


def test_load_actuals_missing_file():
    with pytest.raises(CashflowError, match="not found"):
        load_actuals("data/nope.csv")


def test_compare_exact_match_is_zero_variance(two_items):
    rows = forecast(two_items, retention=0.0)
    compared, summary = compare(rows, [("2026-10", 120_000), ("2026-11", 60_000)])
    assert compared[0].variance == pytest.approx(0.0)
    assert compared[1].cumulative_variance == pytest.approx(0.0)
    assert summary["months_ahead_behind"] == pytest.approx(0.0)
    assert summary["cumulative_variance_pct"] == pytest.approx(0.0)


def test_compare_behind_shows_negative_variance(two_items):
    rows = forecast(two_items, retention=0.0)
    compared, summary = compare(rows, [("2026-10", 60_000)])
    assert compared[0].variance == pytest.approx(-60_000)
    assert compared[0].variance_pct == pytest.approx(-50.0)
    assert compared[0].cumulative_variance == pytest.approx(-60_000)
    assert summary["months_ahead_behind"] == pytest.approx(-0.5, abs=0.01)


def test_compare_ahead_shows_positive_position(two_items):
    rows = forecast(two_items, retention=0.0)
    # Certify all 180,000 in October: a full month ahead of the curve.
    _, summary = compare(rows, [("2026-10", 180_000)])
    assert summary["months_ahead_behind"] == pytest.approx(1.0, abs=0.01)


def test_compare_rejects_month_outside_forecast(two_items):
    rows = forecast(two_items, retention=0.0)
    with pytest.raises(CashflowError, match="outside the forecast"):
        compare(rows, [("2027-01", 1_000)])


def test_compare_sample_actuals_are_behind():
    from project_cashflow.model import load_boq

    items = load_boq("data/sample_boq.csv")
    rows = forecast(items, retention=0.05)
    compared, summary = compare(rows, load_actuals("data/sample_actuals.csv"))
    assert summary["months_compared"] == 5
    assert summary["last_actual_month"] == "2027-02"
    assert summary["cumulative_variance"] == pytest.approx(-425_265.73, abs=0.01)
    assert summary["cumulative_variance_pct"] == pytest.approx(-7.83, abs=0.01)
    assert summary["months_ahead_behind"] == pytest.approx(-0.24, abs=0.01)
    assert compared[0].variance == pytest.approx(-46_211.40, abs=0.01)
