"""BOQ items and the daily spread shapes that turn them into cashflow.

A BOQ item is one priced line with a start and a finish date from the
programme. Its value is spread across the days it runs, following a shape:

- linear: the same amount every day.
- front: heavy at the start, tailing off (a deposit, or early materials).
- back: light at the start, heavy at the end (finishes, snagging).
- bell: a hump in the middle, quiet at both ends.
- s-curve: slow start, fast middle, slow finish. This is the usual shape
  for construction work, and the default.

Each shape is a cumulative curve from 0 to 1. A day's share is the rise in
that curve over the day, so the shares always add up to the item's amount.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from datetime import date
from pathlib import Path


class CashflowError(ValueError):
    """A problem with the BOQ, the actuals file, or a date."""


def parse_date(text: str) -> date:
    """Parse an ISO date (YYYY-MM-DD) or raise a plain CashflowError."""
    try:
        return date.fromisoformat(text.strip())
    except (ValueError, AttributeError) as exc:
        raise CashflowError(f"Bad date {text!r}: use YYYY-MM-DD.") from exc


def parse_amount(text: str) -> float:
    """Parse a money figure, allowing commas and a leading SGD or $."""
    cleaned = text.strip().replace(",", "")
    for prefix in ("SGD ", "SGD", "$"):
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix):].strip()
            break
    try:
        value = float(cleaned)
    except ValueError as exc:
        raise CashflowError(f"Bad amount {text!r}: not a number.") from exc
    if value < 0:
        raise CashflowError(f"Bad amount {text!r}: amounts cannot be negative.")
    return value


def _linear(t: float) -> float:
    return t


def _front(t: float) -> float:
    return 1.0 - (1.0 - t) ** 2


def _back(t: float) -> float:
    return t ** 2


def _bell(t: float) -> float:
    return (1.0 - math.cos(math.pi * t)) / 2.0


def _s_curve(t: float) -> float:
    return 3.0 * t ** 2 - 2.0 * t ** 3


SHAPES = {
    "linear": _linear,
    "front": _front,
    "back": _back,
    "bell": _bell,
    "s-curve": _s_curve,
}

SHAPE_DESCRIPTIONS = {
    "linear": "same amount every day",
    "front": "heavy at the start, tailing off",
    "back": "light at the start, heavy at the end",
    "bell": "a hump in the middle, quiet at both ends",
    "s-curve": "slow start, fast middle, slow finish",
}


def normalise_shape(text: str) -> str:
    """Lowercase a shape name and check it is one of the five known shapes."""
    shape = text.strip().lower().replace("_", "-")
    if shape not in SHAPES:
        known = ", ".join(sorted(SHAPES))
        raise CashflowError(f"Unknown shape {text!r}: use one of {known}.")
    return shape


@dataclass
class Item:
    """One priced BOQ line with programme dates and a spread shape."""

    id: str
    description: str
    trade: str
    amount: float
    start: date
    finish: date
    shape: str = "s-curve"

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise CashflowError("A BOQ item needs an id.")
        if not self.description.strip():
            raise CashflowError(f"Item {self.id} needs a description.")
        if self.amount < 0:
            raise CashflowError(f"Item {self.id} has a negative amount.")
        if self.finish < self.start:
            raise CashflowError(
                f"Item {self.id} finishes {self.finish} before it starts {self.start}."
            )
        self.shape = normalise_shape(self.shape)

    @property
    def days(self) -> int:
        """Working days the item runs, counting both the start and finish day."""
        return (self.finish - self.start).days + 1

    def daily_amounts(self) -> list[tuple[date, float]]:
        """One (date, amount) pair per day, adding up to the item amount.

        The last day takes whatever is left after rounding, so the total is
        exact to the cent instead of drifting by a few cents.
        """
        curve = SHAPES[self.shape]
        n = self.days
        shares: list[float] = []
        for i in range(n):
            start_share = curve(i / n)
            end_share = curve((i + 1) / n)
            shares.append(end_share - start_share)
        amounts = [round(self.amount * share, 2) for share in shares]
        drift = round(self.amount - sum(amounts), 2)
        if drift:
            amounts[-1] = round(amounts[-1] + drift, 2)
        day = self.start
        result = []
        for value in amounts:
            result.append((day, value))
            day = date.fromordinal(day.toordinal() + 1)
        return result


def load_boq(path: str | Path) -> list[Item]:
    """Read a BOQ CSV into items.

    Columns: id, description, trade, amount, start, finish, shape.
    The shape column is optional and defaults to s-curve. Amounts may
    carry commas, a $ sign or an SGD prefix.
    """
    path = Path(path)
    if not path.exists():
        raise CashflowError(f"BOQ file not found: {path}.")
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise CashflowError(f"BOQ file is empty: {path}.")
    required = {"id", "description", "trade", "amount", "start", "finish"}
    missing = required - set(rows[0].keys() or [])
    if missing:
        raise CashflowError(
            f"BOQ file is missing columns: {', '.join(sorted(missing))}."
        )
    items: list[Item] = []
    seen: set[str] = set()
    for line_no, row in enumerate(rows, start=2):
        item_id = (row.get("id") or "").strip()
        if item_id in seen:
            raise CashflowError(f"Line {line_no}: duplicate item id {item_id!r}.")
        seen.add(item_id)
        try:
            items.append(
                Item(
                    id=item_id,
                    description=(row.get("description") or "").strip(),
                    trade=(row.get("trade") or "").strip(),
                    amount=parse_amount(row.get("amount") or ""),
                    start=parse_date(row.get("start") or ""),
                    finish=parse_date(row.get("finish") or ""),
                    shape=(row.get("shape") or "s-curve").strip() or "s-curve",
                )
            )
        except CashflowError as exc:
            raise CashflowError(f"Line {line_no}: {exc}") from exc
    return items
