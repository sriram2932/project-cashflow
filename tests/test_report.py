"""Tests for the text, Markdown, JSON and CSV reports."""

from __future__ import annotations

import json

import pytest

from project_cashflow.actuals import compare, load_actuals
from project_cashflow.forecast import forecast, summarise
from project_cashflow.model import load_boq
from project_cashflow.report import (
    forecast_csv,
    forecast_json,
    markdown_report,
    money,
    month_label,
    s_curve_bar,
    signed_money,
    text_report,
)


def test_money_formats_with_commas():
    assert money(1_234_567.8) == "1,234,567.80"
    assert money(0) == "0.00"


def test_signed_money_signs():
    assert signed_money(100) == "+100.00"
    assert signed_money(-100) == "-100.00"
    assert signed_money(0) == "+0.00"


def test_month_label():
    assert month_label("2026-10") == "Oct 2026"
    assert month_label("2027-01") == "Jan 2027"


def test_s_curve_bar_scales():
    assert s_curve_bar(0) == "." * 40
    assert s_curve_bar(100) == "#" * 40
    assert s_curve_bar(50) == "#" * 20 + "." * 20
    assert s_curve_bar(150) == "#" * 40


def test_text_report_has_headlines(two_items):
    rows = forecast(two_items)
    summary = summarise(two_items, rows)
    text = text_report(rows, summary, 0.05)
    assert "SGD 180,000.00" in text
    assert "Peak month: Oct 2026" in text
    assert "Oct 2026" in text and "Nov 2026" in text
    assert "S-curve" in text


def test_text_report_without_compare_has_no_actuals_section(two_items):
    rows = forecast(two_items)
    summary = summarise(two_items, rows)
    assert "Forecast against actuals" not in text_report(rows, summary, 0.05)


def test_text_report_with_compare(two_items):
    rows = forecast(two_items, retention=0.0)
    compared, compare_summary = compare(rows, [("2026-10", 60_000)])
    text = text_report(rows, summarise(two_items, rows), 0.0, compared, compare_summary)
    assert "Forecast against actuals" in text
    assert "-60,000.00" in text
    assert "0.50 months behind" in text


def test_markdown_report_has_table(two_items):
    rows = forecast(two_items)
    summary = summarise(two_items, rows)
    text = markdown_report(rows, summary, 0.05)
    assert text.startswith("# Project cashflow forecast")
    assert "| Month | Gross SGD |" in text
    assert "| Oct 2026 | 120,000.00 |" in text


def test_forecast_json_round_trips(two_items):
    rows = forecast(two_items)
    summary = summarise(two_items, rows)
    data = json.loads(forecast_json(rows, summary, 0.05))
    assert data["summary"]["contract_sum"] == pytest.approx(180_000)
    assert data["retention"] == 0.05
    assert len(data["months"]) == 2
    assert data["months"][0]["month"] == "2026-10"
    assert data["months"][0]["gross"] == pytest.approx(120_000)
    assert data["months"][1]["cumulative_gross"] == pytest.approx(180_000)


def test_forecast_csv_columns(two_items):
    rows = forecast(two_items)
    lines = forecast_csv(rows).strip().splitlines()
    assert lines[0] == (
        "month,gross,cumulative_gross,cumulative_pct,net,cumulative_net,"
        "retention_held"
    )
    assert lines[1].startswith("2026-10,120000.00,120000.00,66.67,")
    assert len(lines) == 3


def test_sample_report_numbers():
    items = load_boq("data/sample_boq.csv")
    rows = forecast(items, retention=0.05)
    summary = summarise(items, rows)
    compared, compare_summary = compare(rows, load_actuals("data/sample_actuals.csv"))
    text = text_report(rows, summary, 0.05, compared, compare_summary)
    assert "SGD 12,400,000.00" in text
    assert "Peak month: Apr 2027 at SGD 2,505,614.83" in text
    assert "Halfway point: Mar 2027 (61.57% of the contract sum)" in text
    assert "SGD -425,265.73" in text
    assert "0.24 months behind" in text
    assert "Jun 2027" in text
