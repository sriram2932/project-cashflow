"""Shared fixtures for the project-cashflow tests."""

from __future__ import annotations

import pytest

from project_cashflow.model import Item, parse_date


@pytest.fixture
def piling():
    """One piling item: SGD 100,000 over 10 days, s-curve by default."""
    return Item(
        id="BQ-02",
        description="Bored piling",
        trade="Substructure",
        amount=100_000,
        start=parse_date("2026-10-12"),
        finish=parse_date("2026-10-21"),
    )


@pytest.fixture
def two_items():
    """Two items in different months, so the forecast has two rows."""
    return [
        Item(
            id="A",
            description="First item",
            trade="Structure",
            amount=120_000,
            start=parse_date("2026-10-01"),
            finish=parse_date("2026-10-31"),
            shape="linear",
        ),
        Item(
            id="B",
            description="Second item",
            trade="Finishes",
            amount=60_000,
            start=parse_date("2026-11-01"),
            finish=parse_date("2026-11-30"),
            shape="linear",
        ),
    ]
