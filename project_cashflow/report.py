"""Text, Markdown, JSON and CSV reports for the cashflow forecast."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from .actuals import CompareRow
from .forecast import MonthRow


def money(value: float) -> str:
    """Format a dollar figure with commas and two decimals."""
    return f"{value:,.2f}"


def signed_money(value: float) -> str:
    """Format a variance with an explicit + or - sign."""
    sign = "+" if value >= 0 else "-"
    return f"{sign}{abs(value):,.2f}"


def month_label(month: str) -> str:
    """Turn YYYY-MM into a short label like Oct 2026."""
    year, mon = month.split("-")
    names = [
        "Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
    ]
    return f"{names[int(mon) - 1]} {year}"


def s_curve_bar(pct: float, width: int = 40) -> str:
    """A text bar for the S-curve: one # per 100/width percent."""
    filled = min(width, max(0, round(pct / 100.0 * width)))
    return "#" * filled + "." * (width - filled)


def forecast_table(rows: list[MonthRow]) -> str:
    """The monthly table as plain text, with an S-curve bar per month."""
    lines = [
        f"{'Month':<10} {'Gross SGD':>14} {'Cumulative':>14} {'Cum %':>7} "
        f"{'Net cash':>14} {'S-curve':<42}",
        "-" * 105,
    ]
    for row in rows:
        lines.append(
            f"{month_label(row.month):<10} {money(row.gross):>14} "
            f"{money(row.cumulative_gross):>14} {row.cumulative_pct:>6.2f}% "
            f"{money(row.net):>14} {s_curve_bar(row.cumulative_pct)}"
        )
    return "\n".join(lines)


def text_report(
    rows: list[MonthRow],
    summary: dict,
    retention: float,
    compare_rows: list[CompareRow] | None = None,
    compare_summary: dict | None = None,
) -> str:
    """A plain text forecast report, optionally with the actuals comparison."""
    lines = [
        "Project cashflow forecast",
        "=========================",
        "",
        f"Contract sum: SGD {money(summary['contract_sum'])} "
        f"across {summary['items']} BOQ items.",
        f"Programme: {summary['start']} to {summary['finish']} "
        f"({summary['months']} months).",
        f"Peak month: {month_label(summary['peak_month'])} "
        f"at SGD {money(summary['peak_value'])}.",
        f"Halfway point: {month_label(summary['halfway_month'])} "
        f"({summary['halfway_pct']:.2f}% of the contract sum).",
        f"Average monthly value: SGD {money(summary['average_monthly'])}.",
        f"Retention held at {retention * 100:.0f}% and released in the final "
        f"month; total net cash equals the contract sum.",
        "",
        forecast_table(rows),
        "",
        "The S-curve bar shows the cumulative share of the contract sum. "
        "It starts flat, climbs steeply in the middle months, and flattens "
        "again at the end. That is the shape to check against the programme: "
        "if the steep part lands in the wrong months, the dates are wrong.",
    ]
    if compare_rows and compare_summary:
        lines += [
            "",
            "Forecast against actuals",
            "-------------------------",
            f"Actuals cover {compare_summary['months_compared']} months, "
            f"up to {month_label(compare_summary['last_actual_month'])}.",
            f"Cumulative variance: SGD "
            f"{signed_money(compare_summary['cumulative_variance'])} "
            f"({compare_summary['cumulative_variance_pct']:+.2f}% of forecast).",
        ]
        position = compare_summary["months_ahead_behind"]
        if position is not None:
            if position > 0:
                lines.append(
                    f"The work is about {position:.2f} months ahead of the "
                    "forecast curve."
                )
            elif position < 0:
                lines.append(
                    f"The work is about {abs(position):.2f} months behind the "
                    "forecast curve."
                )
            else:
                lines.append("The work is exactly on the forecast curve.")
        lines += [
            "",
            f"{'Month':<10} {'Forecast':>14} {'Actual':>14} {'Variance':>14} "
            f"{'Cum variance':>14}",
            "-" * 70,
        ]
        for row in compare_rows:
            lines.append(
                f"{month_label(row.month):<10} {money(row.forecast):>14} "
                f"{money(row.actual):>14} {signed_money(row.variance):>14} "
                f"{signed_money(row.cumulative_variance):>14}"
            )
    return "\n".join(lines) + "\n"


def markdown_report(
    rows: list[MonthRow],
    summary: dict,
    retention: float,
    compare_rows: list[CompareRow] | None = None,
    compare_summary: dict | None = None,
) -> str:
    """A Markdown version of the forecast report."""
    lines = [
        "# Project cashflow forecast",
        "",
        f"- Contract sum: SGD {money(summary['contract_sum'])} across "
        f"{summary['items']} BOQ items.",
        f"- Programme: {summary['start']} to {summary['finish']} "
        f"({summary['months']} months).",
        f"- Peak month: {month_label(summary['peak_month'])} at SGD "
        f"{money(summary['peak_value'])}.",
        f"- Halfway point: {month_label(summary['halfway_month'])} "
        f"({summary['halfway_pct']:.2f}% of the contract sum).",
        f"- Average monthly value: SGD {money(summary['average_monthly'])}.",
        f"- Retention held at {retention * 100:.0f}% and released in the "
        "final month; total net cash equals the contract sum.",
        "",
        "| Month | Gross SGD | Cumulative SGD | Cum % | Net cash SGD |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        lines.append(
            f"| {month_label(row.month)} | {money(row.gross)} | "
            f"{money(row.cumulative_gross)} | {row.cumulative_pct:.2f}% | "
            f"{money(row.net)} |"
        )
    lines += [
        "",
        "```",
        forecast_table(rows),
        "```",
        "",
        "The S-curve bar shows the cumulative share of the contract sum. It "
        "starts flat, climbs steeply in the middle months, and flattens again "
        "at the end.",
    ]
    if compare_rows and compare_summary:
        lines += [
            "",
            "## Forecast against actuals",
            "",
            f"Actuals cover {compare_summary['months_compared']} months, up "
            f"to {month_label(compare_summary['last_actual_month'])}.",
            "",
            f"Cumulative variance: SGD "
            f"{signed_money(compare_summary['cumulative_variance'])} "
            f"({compare_summary['cumulative_variance_pct']:+.2f}% of forecast).",
            "",
        ]
        position = compare_summary["months_ahead_behind"]
        if position is not None:
            if position > 0:
                lines.append(
                    f"The work is about {position:.2f} months ahead of the "
                    "forecast curve."
                )
            elif position < 0:
                lines.append(
                    f"The work is about {abs(position):.2f} months behind the "
                    "forecast curve."
                )
            else:
                lines.append("The work is exactly on the forecast curve.")
            lines.append("")
        lines += [
            "| Month | Forecast SGD | Actual SGD | Variance SGD | "
            "Cumulative variance SGD |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
        for row in compare_rows:
            lines.append(
                f"| {month_label(row.month)} | {money(row.forecast)} | "
                f"{money(row.actual)} | {signed_money(row.variance)} | "
                f"{signed_money(row.cumulative_variance)} |"
            )
    return "\n".join(lines) + "\n"


def forecast_json(rows: list[MonthRow], summary: dict, retention: float) -> str:
    """The forecast as JSON, for other tools to read."""
    return json.dumps(
        {
            "summary": summary,
            "retention": retention,
            "months": [
                {
                    "month": row.month,
                    "gross": row.gross,
                    "cumulative_gross": row.cumulative_gross,
                    "cumulative_pct": row.cumulative_pct,
                    "net": row.net,
                    "cumulative_net": row.cumulative_net,
                    "retention_held": row.retention_held,
                }
                for row in rows
            ],
        },
        indent=2,
    ) + "\n"


def forecast_csv(rows: list[MonthRow]) -> str:
    """The forecast as CSV text."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        ["month", "gross", "cumulative_gross", "cumulative_pct", "net",
         "cumulative_net", "retention_held"]
    )
    for row in rows:
        writer.writerow(
            [
                row.month,
                f"{row.gross:.2f}",
                f"{row.cumulative_gross:.2f}",
                f"{row.cumulative_pct:.2f}",
                f"{row.net:.2f}",
                f"{row.cumulative_net:.2f}",
                f"{row.retention_held:.2f}",
            ]
        )
    return buffer.getvalue()


def write_text(path: str | Path, text: str) -> None:
    """Write report text to a file, creating parent folders as needed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
