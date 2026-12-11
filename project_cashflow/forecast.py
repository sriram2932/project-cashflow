"""Turn BOQ items into a monthly forecast and an S-curve.

The forecast adds every item's daily amounts into calendar months, then
works out the cumulative value and the cumulative share of the contract
sum. Retention is held back each month and released in the final month,
so the net cash column is what the contractor actually receives.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .model import Item


@dataclass
class MonthRow:
    """One month of the forecast."""

    month: str  # YYYY-MM
    gross: float
    cumulative_gross: float
    cumulative_pct: float
    net: float
    cumulative_net: float
    retention_held: float


def _month_key(day: date) -> str:
    return f"{day.year:04d}-{day.month:02d}"


def _months_between(start: date, finish: date) -> list[str]:
    months: list[str] = []
    year, month = start.year, start.month
    while (year, month) <= (finish.year, finish.month):
        months.append(f"{year:04d}-{month:02d}")
        month += 1
        if month == 13:
            month = 1
            year += 1
    return months


def forecast(items: list[Item], retention: float = 0.05) -> list[MonthRow]:
    """Build the monthly forecast for a list of BOQ items.

    Retention must be between 0 and 1. It is held back from each month's
    gross value and paid back in full in the final month, so the net
    column ends at the contract sum.
    """
    if not items:
        raise ValueError("Forecast needs at least one BOQ item.")
    if not 0.0 <= retention <= 1.0:
        raise ValueError("Retention must be between 0 and 1.")
    start = min(item.start for item in items)
    finish = max(item.finish for item in items)
    months = _months_between(start, finish)
    gross_by_month = {key: 0.0 for key in months}
    for item in items:
        for day, value in item.daily_amounts():
            gross_by_month[_month_key(day)] += value
    total = round(sum(gross_by_month.values()), 2)
    rows: list[MonthRow] = []
    cum_gross = 0.0
    cum_net = 0.0
    held = 0.0
    for index, key in enumerate(months):
        gross = round(gross_by_month[key], 2)
        cum_gross = round(cum_gross + gross, 2)
        pct = round(100.0 * cum_gross / total, 2) if total else 0.0
        last_month = index == len(months) - 1
        month_held = round(gross * retention, 2)
        held = round(held + month_held, 2)
        net = round(gross - month_held, 2)
        if last_month and held:
            net = round(net + held, 2)
            held = 0.0
        cum_net = round(cum_net + net, 2)
        rows.append(
            MonthRow(
                month=key,
                gross=gross,
                cumulative_gross=cum_gross,
                cumulative_pct=pct,
                net=net,
                cumulative_net=cum_net,
                retention_held=round(held, 2),
            )
        )
    return rows


def summarise(items: list[Item], rows: list[MonthRow]) -> dict:
    """Headline figures for the forecast: totals, peak month, halfway point."""
    total = round(sum(item.amount for item in items), 2)
    peak = max(rows, key=lambda row: row.gross)
    halfway = next(
        (row for row in rows if row.cumulative_pct >= 50.0),
        rows[-1] if rows else None,
    )
    average = round(total / len(rows), 2) if rows else 0.0
    return {
        "contract_sum": total,
        "items": len(items),
        "start": min(item.start for item in items).isoformat(),
        "finish": max(item.finish for item in items).isoformat(),
        "months": len(rows),
        "peak_month": peak.month,
        "peak_value": peak.gross,
        "halfway_month": halfway.month if halfway else None,
        "halfway_pct": halfway.cumulative_pct if halfway else None,
        "average_monthly": average,
        "total_net": rows[-1].cumulative_net if rows else 0.0,
    }
