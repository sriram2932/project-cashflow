"""Tests for the monthly forecast, retention and summary figures."""

from __future__ import annotations

import pytest

from project_cashflow.forecast import forecast, summarise
from project_cashflow.model import Item, load_boq, parse_date


def test_forecast_two_linear_items(two_items):
    rows = forecast(two_items, retention=0.0)
    assert [row.month for row in rows] == ["2026-10", "2026-11"]
    assert rows[0].gross == pytest.approx(120_000)
    assert rows[1].gross == pytest.approx(60_000)
    assert rows[0].cumulative_gross == pytest.approx(120_000)
    assert rows[1].cumulative_gross == pytest.approx(180_000)
    assert rows[0].cumulative_pct == pytest.approx(66.67, abs=0.01)
    assert rows[1].cumulative_pct == pytest.approx(100.0)


def test_forecast_splits_item_across_months():
    item = Item(
        id="A", description="Spans two months", trade="T", amount=31_000,
        start=parse_date("2026-10-16"), finish=parse_date("2026-11-15"),
        shape="linear",
    )
    rows = forecast([item], retention=0.0)
    # 16 days in October, 15 days in November, at 1,000 a day.
    assert len(rows) == 2
    assert rows[0].gross == pytest.approx(16_000)
    assert rows[1].gross == pytest.approx(15_000)


def test_forecast_total_equals_contract_sum(two_items):
    rows = forecast(two_items)
    assert rows[-1].cumulative_gross == pytest.approx(180_000)


def test_forecast_months_are_continuous_even_when_empty():
    items = [
        Item(
            id="A", description="October", trade="T", amount=10_000,
            start=parse_date("2026-10-01"), finish=parse_date("2026-10-31"),
            shape="linear",
        ),
        Item(
            id="B", description="December", trade="T", amount=10_000,
            start=parse_date("2026-12-01"), finish=parse_date("2026-12-31"),
            shape="linear",
        ),
    ]
    rows = forecast(items, retention=0.0)
    assert [row.month for row in rows] == ["2026-10", "2026-11", "2026-12"]
    assert rows[1].gross == pytest.approx(0.0)
    assert rows[1].cumulative_gross == pytest.approx(10_000)


def test_forecast_retention_held_and_released(two_items):
    rows = forecast(two_items, retention=0.05)
    assert rows[0].net == pytest.approx(114_000)
    assert rows[0].retention_held == pytest.approx(6_000)
    # Final month: 60,000 less 5% plus all 9,000 of retention back.
    assert rows[1].net == pytest.approx(66_000)
    assert rows[1].retention_held == pytest.approx(0.0)
    assert rows[1].cumulative_net == pytest.approx(180_000)


def test_forecast_zero_retention(two_items):
    rows = forecast(two_items, retention=0.0)
    assert rows[0].net == pytest.approx(120_000)
    assert rows[1].net == pytest.approx(60_000)


def test_forecast_retention_bounds(two_items):
    with pytest.raises(ValueError, match="Retention"):
        forecast(two_items, retention=1.5)
    with pytest.raises(ValueError, match="Retention"):
        forecast(two_items, retention=-0.1)


def test_forecast_empty_items():
    with pytest.raises(ValueError, match="at least one"):
        forecast([])


def test_forecast_cumulative_never_falls(two_items):
    rows = forecast(two_items)
    cumulative = [row.cumulative_gross for row in rows]
    assert cumulative == sorted(cumulative)


def test_summarise_two_items(two_items):
    rows = forecast(two_items)
    summary = summarise(two_items, rows)
    assert summary["contract_sum"] == pytest.approx(180_000)
    assert summary["items"] == 2
    assert summary["start"] == "2026-10-01"
    assert summary["finish"] == "2026-11-30"
    assert summary["months"] == 2
    assert summary["peak_month"] == "2026-10"
    assert summary["peak_value"] == pytest.approx(120_000)
    assert summary["halfway_month"] == "2026-10"
    assert summary["average_monthly"] == pytest.approx(90_000)


def test_sample_boq_forecast_matches_readme():
    items = load_boq("data/sample_boq.csv")
    rows = forecast(items, retention=0.05)
    summary = summarise(items, rows)
    assert summary["contract_sum"] == pytest.approx(12_400_000)
    assert summary["months"] == 9
    assert summary["peak_month"] == "2027-04"
    assert summary["peak_value"] == pytest.approx(2_505_614.83, abs=0.01)
    assert summary["halfway_month"] == "2027-03"
    assert summary["halfway_pct"] == pytest.approx(61.57, abs=0.01)
    assert rows[-1].cumulative_gross == pytest.approx(12_400_000)
    assert rows[-1].cumulative_net == pytest.approx(12_400_000)
    assert rows[0].gross == pytest.approx(508_511.40, abs=0.01)
    assert rows[5].gross == pytest.approx(2_203_599.59, abs=0.01)
