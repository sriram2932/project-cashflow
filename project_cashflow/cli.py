"""Command line interface for the project cashflow forecaster.

Commands:
  forecast BOQ.csv   Build the monthly S-curve forecast.
  compare BOQ.csv ACTUALS.csv
                      Forecast, then compare it with certified actuals.
  summary BOQ.csv    Headline figures only.

Exit codes: 0 on success, 2 for a bad input file or bad arguments.
"""

from __future__ import annotations

import argparse
import sys

from .actuals import compare, load_actuals
from .forecast import forecast, summarise
from .model import CashflowError, load_boq
from .report import (
    forecast_csv,
    forecast_json,
    markdown_report,
    text_report,
    write_text,
)


def _retention(value: str) -> float:
    try:
        number = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Retention must be a number, got {value!r}."
        ) from exc
    if not 0.0 <= number <= 1.0:
        raise argparse.ArgumentTypeError("Retention must be between 0 and 1.")
    return number


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="project-cashflow",
        description="S-curve cashflow forecast from a BOQ and programme dates.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    forecast_parser = sub.add_parser(
        "forecast", help="Build the monthly forecast from a BOQ CSV."
    )
    forecast_parser.add_argument("boq", help="BOQ CSV file.")
    forecast_parser.add_argument(
        "--retention", type=_retention, default=0.05,
        help="Retention held back each month, 0 to 1 (default 0.05).",
    )
    forecast_parser.add_argument(
        "--format", choices=["text", "markdown", "json"], default="text",
        help="Report format (default text).",
    )
    forecast_parser.add_argument(
        "--output", help="Write the report to this file instead of printing it."
    )
    forecast_parser.add_argument(
        "--csv", help="Also write the monthly forecast as CSV to this file."
    )

    compare_parser = sub.add_parser(
        "compare",
        help="Forecast, then compare it with monthly certified actuals.",
    )
    compare_parser.add_argument("boq", help="BOQ CSV file.")
    compare_parser.add_argument("actuals", help="Actuals CSV file.")
    compare_parser.add_argument(
        "--retention", type=_retention, default=0.05,
        help="Retention held back each month, 0 to 1 (default 0.05).",
    )
    compare_parser.add_argument(
        "--format", choices=["text", "markdown"], default="text",
        help="Report format (default text).",
    )
    compare_parser.add_argument(
        "--output", help="Write the report to this file instead of printing it."
    )

    summary_parser = sub.add_parser(
        "summary", help="Headline figures for a BOQ CSV."
    )
    summary_parser.add_argument("boq", help="BOQ CSV file.")
    summary_parser.add_argument(
        "--retention", type=_retention, default=0.05,
        help="Retention held back each month, 0 to 1 (default 0.05).",
    )
    return parser


def _render(rows, summary, retention, fmt, compare_rows=None, compare_summary=None):
    if fmt == "markdown":
        return markdown_report(rows, summary, retention, compare_rows, compare_summary)
    if fmt == "json":
        return forecast_json(rows, summary, retention)
    return text_report(rows, summary, retention, compare_rows, compare_summary)


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        items = load_boq(args.boq)
        rows = forecast(items, retention=args.retention)
        summary = summarise(items, rows)
        if args.command == "summary":
            print(f"Contract sum: SGD {summary['contract_sum']:,.2f}")
            print(f"Items: {summary['items']}")
            print(
                f"Programme: {summary['start']} to {summary['finish']} "
                f"({summary['months']} months)"
            )
            print(
                f"Peak month: {summary['peak_month']} at "
                f"SGD {summary['peak_value']:,.2f}"
            )
            print(
                f"Halfway point: {summary['halfway_month']} "
                f"({summary['halfway_pct']:.2f}%)"
            )
            print(f"Average monthly value: SGD {summary['average_monthly']:,.2f}")
            return 0
        compare_rows = None
        compare_summary = None
        if args.command == "compare":
            actuals = load_actuals(args.actuals)
            compare_rows, compare_summary = compare(rows, actuals)
        text = _render(
            rows, summary, args.retention, args.format, compare_rows, compare_summary
        )
        if args.output:
            write_text(args.output, text)
            print(f"Wrote {args.output}")
        else:
            print(text, end="")
        if args.command == "forecast" and args.csv:
            write_text(args.csv, forecast_csv(rows))
            print(f"Wrote {args.csv}")
        return 0
    except CashflowError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
