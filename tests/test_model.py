"""Tests for BOQ item validation, spread shapes and CSV loading."""

from __future__ import annotations

import pytest

from project_cashflow.model import (
    SHAPES,
    CashflowError,
    Item,
    load_boq,
    normalise_shape,
    parse_amount,
    parse_date,
)


def test_parse_date_ok():
    assert parse_date("2026-10-12").isoformat() == "2026-10-12"


@pytest.mark.parametrize("bad", ["2026-13-01", "12-10-2026", "hello", ""])
def test_parse_date_bad(bad):
    with pytest.raises(CashflowError):
        parse_date(bad)


@pytest.mark.parametrize(
    "text,expected",
    [
        ("1000", 1000.0),
        ("1,234.50", 1234.50),
        ("$1,234.50", 1234.50),
        ("SGD 1,234.50", 1234.50),
        ("SGD1,234.50", 1234.50),
        ("0", 0.0),
    ],
)
def test_parse_amount_ok(text, expected):
    assert parse_amount(text) == expected


@pytest.mark.parametrize("bad", ["abc", "-100", "", "1.2.3"])
def test_parse_amount_bad(bad):
    with pytest.raises(CashflowError):
        parse_amount(bad)


@pytest.mark.parametrize("shape", sorted(SHAPES))
def test_normalise_shape_ok(shape):
    assert normalise_shape(shape) == shape
    assert normalise_shape(shape.upper()) == shape
    assert normalise_shape(shape.replace("-", "_")) == shape


def test_normalise_shape_bad():
    with pytest.raises(CashflowError, match="Unknown shape"):
        normalise_shape("wavy")


def test_item_days_counts_both_ends(piling):
    assert piling.days == 10


def test_item_single_day():
    item = Item(
        id="X", description="One day", trade="T", amount=500,
        start=parse_date("2026-10-12"), finish=parse_date("2026-10-12"),
    )
    assert item.days == 1
    assert item.daily_amounts() == [(parse_date("2026-10-12"), 500.0)]


def test_item_finish_before_start():
    with pytest.raises(CashflowError, match="before it starts"):
        Item(
            id="X", description="Bad dates", trade="T", amount=500,
            start=parse_date("2026-10-12"), finish=parse_date("2026-10-11"),
        )


def test_item_negative_amount():
    with pytest.raises(CashflowError, match="negative"):
        Item(
            id="X", description="Bad amount", trade="T", amount=-1,
            start=parse_date("2026-10-12"), finish=parse_date("2026-10-13"),
        )


def test_item_empty_id():
    with pytest.raises(CashflowError, match="needs an id"):
        Item(
            id=" ", description="No id", trade="T", amount=100,
            start=parse_date("2026-10-12"), finish=parse_date("2026-10-13"),
        )


@pytest.mark.parametrize("shape", sorted(SHAPES))
def test_daily_amounts_add_up_to_item_amount(piling, shape):
    piling.shape = shape
    amounts = piling.daily_amounts()
    assert len(amounts) == 10
    assert sum(value for _, value in amounts) == pytest.approx(100_000, abs=0.01)
    assert all(value >= 0 for _, value in amounts)
    assert amounts[0][0] == parse_date("2026-10-12")
    assert amounts[-1][0] == parse_date("2026-10-21")


def test_linear_spread_is_even(piling):
    piling.shape = "linear"
    amounts = [value for _, value in piling.daily_amounts()]
    assert amounts == [10_000.0] * 10


def test_front_spread_falls(piling):
    piling.shape = "front"
    amounts = [value for _, value in piling.daily_amounts()]
    assert amounts[0] > amounts[-1]
    assert amounts[0] > 10_000 > amounts[-1]


def test_back_spread_rises(piling):
    piling.shape = "back"
    amounts = [value for _, value in piling.daily_amounts()]
    assert amounts[-1] > amounts[0]
    assert amounts[-1] > 10_000 > amounts[0]


def test_s_curve_spread_peaks_in_middle(piling):
    piling.shape = "s-curve"
    amounts = [value for _, value in piling.daily_amounts()]
    middle = max(amounts)
    assert amounts[0] < middle and amounts[-1] < middle
    assert amounts[0] == pytest.approx(amounts[-1], abs=0.01)


def test_bell_spread_peaks_in_middle(piling):
    piling.shape = "bell"
    amounts = [value for _, value in piling.daily_amounts()]
    assert amounts[4] == max(amounts) or amounts[5] == max(amounts)
    assert amounts[0] < amounts[4]


def test_zero_amount_item_spreads_zero(piling):
    piling.amount = 0
    assert all(value == 0 for _, value in piling.daily_amounts())


def test_load_boq_sample():
    items = load_boq("data/sample_boq.csv")
    assert len(items) == 19
    assert sum(item.amount for item in items) == pytest.approx(12_400_000)
    assert items[0].id == "BQ-01"
    assert items[0].shape == "linear"


def test_load_boq_missing_file():
    with pytest.raises(CashflowError, match="not found"):
        load_boq("data/nope.csv")


def test_load_boq_missing_column(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("id,description,amount,start,finish\nA,Item,100,2026-10-01,2026-10-31\n")
    with pytest.raises(CashflowError, match="missing columns"):
        load_boq(path)


def test_load_boq_duplicate_id(tmp_path):
    path = tmp_path / "dup.csv"
    path.write_text(
        "id,description,trade,amount,start,finish,shape\n"
        "A,First,Structure,100,2026-10-01,2026-10-31,linear\n"
        "A,Second,Structure,100,2026-11-01,2026-11-30,linear\n"
    )
    with pytest.raises(CashflowError, match="duplicate item id"):
        load_boq(path)


def test_load_boq_bad_shape(tmp_path):
    path = tmp_path / "shape.csv"
    path.write_text(
        "id,description,trade,amount,start,finish,shape\n"
        "A,Item,Structure,100,2026-10-01,2026-10-31,wavy\n"
    )
    with pytest.raises(CashflowError, match="Unknown shape"):
        load_boq(path)


def test_load_boq_empty(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_text("id,description,trade,amount,start,finish\n")
    with pytest.raises(CashflowError, match="empty"):
        load_boq(path)
