"""Compare certified actuals against the forecast.

Actuals are monthly certified values: one row per month, YYYY-MM and a
value. The comparison works out, for each month with actuals, the variance
in dollars and as a share of the forecast, and the cumulative variance.
It also estimates how far ahead or behind the programme the work is, in
months, by finding when the forecast cumulative reaches the actual
cumulative value and comparing that date with the last actual month.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path

from .forecast import MonthRow
from .model import CashflowError, parse_amount

_MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


@dataclass
class CompareRow:
    """One month of forecast against actuals."""

    month: str
    forecast: float
    actual: float
    variance: float
    variance_pct: float | None
    cumulative_forecast: float
    cumulative_actual: float
    cumulative_variance: float
    cumulative_variance_pct: float | None


def load_actuals(path: str | Path) -> list[tuple[str, float]]:
    """Read an actuals CSV (columns: month, value) into (month, value) pairs."""
    path = Path(path)
    if not path.exists():
        raise CashflowError(f"Actuals file not found: {path}.")
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise CashflowError(f"Actuals file is empty: {path}.")
    missing = {"month", "value"} - set(rows[0].keys() or [])
    if missing:
        raise CashflowError(
            f"Actuals file is missing columns: {', '.join(sorted(missing))}."
        )
    actuals: list[tuple[str, float]] = []
    seen: set[str] = set()
    for line_no, row in enumerate(rows, start=2):
        month = (row.get("month") or "").strip()
        if not _MONTH_RE.match(month):
            raise CashflowError(f"Line {line_no}: bad month {month!r}: use YYYY-MM.")
        if month in seen:
            raise CashflowError(f"Line {line_no}: duplicate month {month!r}.")
        seen.add(month)
        try:
            value = parse_amount(row.get("value") or "")
        except CashflowError as exc:
            raise CashflowError(f"Line {line_no}: {exc}") from exc
        actuals.append((month, value))
    actuals.sort()
    return actuals


def _month_index(month: str) -> int:
    year, mon = month.split("-")
    return int(year) * 12 + int(mon)


def compare(
    rows: list[MonthRow], actuals: list[tuple[str, float]]
) -> tuple[list[CompareRow], dict]:
    """Compare forecast months with actual certified values.

    Returns the per-month rows and a summary with the last actual month,
    the cumulative variance, and the programme position in months (negative
    means behind, positive means ahead). The position is found by linear
    interpolation on the forecast cumulative curve.
    """
    by_month = {row.month: row for row in rows}
    unknown = [month for month, _ in actuals if month not in by_month]
    if unknown:
        raise CashflowError(
            f"Actuals cover months outside the forecast: {', '.join(unknown)}."
        )
    result: list[CompareRow] = []
    cum_actual = 0.0
    for month, value in actuals:
        row = by_month[month]
        cum_actual = round(cum_actual + value, 2)
        variance = round(value - row.gross, 2)
        variance_pct = (
            round(100.0 * variance / row.gross, 2) if row.gross else None
        )
        cum_variance = round(cum_actual - row.cumulative_gross, 2)
        cum_variance_pct = (
            round(100.0 * cum_variance / row.cumulative_gross, 2)
            if row.cumulative_gross
            else None
        )
        result.append(
            CompareRow(
                month=month,
                forecast=row.gross,
                actual=value,
                variance=variance,
                variance_pct=variance_pct,
                cumulative_forecast=row.cumulative_gross,
                cumulative_actual=cum_actual,
                cumulative_variance=cum_variance,
                cumulative_variance_pct=cum_variance_pct,
            )
        )
    summary: dict = {
        "months_compared": len(result),
        "last_actual_month": result[-1].month if result else None,
        "cumulative_variance": result[-1].cumulative_variance if result else 0.0,
        "cumulative_variance_pct": (
            result[-1].cumulative_variance_pct if result else None
        ),
        "months_ahead_behind": None,
    }
    if result:
        target = result[-1].cumulative_actual
        position = _position_on_curve(rows, target)
        if position is not None:
            last_index = _month_index(result[-1].month)
            summary["months_ahead_behind"] = round(position - last_index, 2)
    return result, summary


def _position_on_curve(rows: list[MonthRow], target: float) -> float | None:
    """Where on the forecast curve, in fractional months, a cumulative value sits.

    Returns the month index (year * 12 + month) as a float, interpolating
    between the two months that bracket the target. None if the target is
    below the first month's cumulative or above the last.
    """
    if target <= 0:
        return float(_month_index(rows[0].month)) - 1.0
    for index, row in enumerate(rows):
        if row.cumulative_gross >= target:
            if index == 0:
                # Before the first month nothing is certified, so the
                # position runs from the month before the first month.
                return (
                    _month_index(row.month) - 1.0
                    + target / row.cumulative_gross
                )
            previous = rows[index - 1]
            span = row.cumulative_gross - previous.cumulative_gross
            if span <= 0:
                return float(_month_index(row.month))
            fraction = (target - previous.cumulative_gross) / span
            return _month_index(previous.month) + fraction
    return None
