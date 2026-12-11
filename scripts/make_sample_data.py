"""Build the sample BOQ and actuals CSVs for project-cashflow.

The project is a made up 4-storey residential block with 48 units, the
same block used by the other QS repos. The contract sum is SGD 12,400,000,
matching the variation-order-tracker sample, and the programme runs from
12 October 2026 to 30 June 2027. Preliminaries is the balancing item, so
the BOQ adds up to the contract sum exactly.

The actuals are certified values for October 2026 to February 2027. They
run a little behind the forecast, as real certified values usually do in
the first months while the site gets going. Run this script from the repo
root: python scripts/make_sample_data.py
"""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTRACT_SUM = 12_400_000.00

# id, description, trade, amount, start, finish, shape
ITEMS = [
    ("BQ-02", "Bored piling, 200 piles", "Substructure", 930_000, "2026-10-12", "2026-11-20", "s-curve"),
    ("BQ-03", "Pile caps and ground beams", "Substructure", 740_000, "2026-11-09", "2026-12-18", "s-curve"),
    ("BQ-04", "Ground floor slab", "Substructure", 410_000, "2026-12-07", "2027-01-15", "s-curve"),
    ("BQ-05", "RC frame, columns and beams", "Structure", 1_650_000, "2026-12-21", "2027-03-26", "s-curve"),
    ("BQ-06", "Floor slabs, first to third floor", "Structure", 1_020_000, "2027-01-04", "2027-03-26", "s-curve"),
    ("BQ-07", "Roof structure and covering", "Structure", 560_000, "2027-03-15", "2027-04-23", "s-curve"),
    ("BQ-08", "Brickwork and blockwork", "Architectural", 690_000, "2027-01-25", "2027-04-16", "s-curve"),
    ("BQ-09", "Plastering and screed", "Architectural", 540_000, "2027-02-22", "2027-05-14", "s-curve"),
    ("BQ-10", "Waterproofing to roofs and wet areas", "Architectural", 210_000, "2027-04-05", "2027-05-07", "bell"),
    ("BQ-11", "Tiling to floors and walls", "Finishes", 480_000, "2027-03-22", "2027-05-28", "s-curve"),
    ("BQ-12", "Painting, internal and external", "Finishes", 390_000, "2027-04-19", "2027-06-11", "s-curve"),
    ("BQ-13", "Joinery and doors", "Finishes", 670_000, "2027-03-29", "2027-06-04", "s-curve"),
    ("BQ-14", "Sanitary ware and plumbing", "MEP", 730_000, "2027-02-15", "2027-05-21", "s-curve"),
    ("BQ-15", "Electrical installation", "MEP", 730_000, "2027-02-08", "2027-06-04", "s-curve"),
    ("BQ-16", "Air conditioning", "MEP", 520_000, "2027-03-08", "2027-05-28", "bell"),
    ("BQ-17", "Lifts, 2 units", "MEP", 790_000, "2026-12-14", "2027-06-11", "front"),
    ("BQ-18", "External works and drainage", "External", 460_000, "2027-05-03", "2027-06-25", "s-curve"),
    ("BQ-19", "Landscaping", "External", 310_000, "2027-05-24", "2027-06-30", "back"),
]

# Certified values, October 2026 to February 2027. They run behind the
# forecast in the early months: piling finished a week late and the pile
# caps started late, so November and December certify less than planned.
# January and February catch up part of the gap but not all of it.
ACTUALS = [
    ("2026-10", 462_300.00),
    ("2026-11", 884_700.00),
    ("2026-12", 801_500.00),
    ("2027-01", 1_214_800.00),
    ("2027-02", 1_642_300.00),
]


def main() -> None:
    others = sum(item[3] for item in ITEMS)
    prelims = round(CONTRACT_SUM - others, 2)
    rows = [
        ("BQ-01", "Preliminaries", "Preliminaries", prelims,
         "2026-10-12", "2027-06-30", "linear")
    ] + list(ITEMS)
    rows.sort(key=lambda row: row[0])
    total = sum(row[3] for row in rows)
    assert abs(total - CONTRACT_SUM) < 0.01, f"BOQ total {total} is not the contract sum."
    boq_path = ROOT / "data" / "sample_boq.csv"
    with boq_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "description", "trade", "amount", "start", "finish", "shape"])
        for row in rows:
            writer.writerow([row[0], row[1], row[2], f"{row[3]:.2f}", row[4], row[5], row[6]])
    actuals_path = ROOT / "data" / "sample_actuals.csv"
    with actuals_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["month", "value"])
        for month, value in ACTUALS:
            writer.writerow([month, f"{value:.2f}"])
    print(f"Wrote {boq_path} ({len(rows)} items, SGD {total:,.2f})")
    print(f"Wrote {actuals_path} ({len(ACTUALS)} months)")


if __name__ == "__main__":
    main()
