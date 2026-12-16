"""CLI entry point for the customer data cleaning application."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from cleaner import CustomerDataCleaner, ProcessingSummary, create_sample_csv

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT_PATH = BASE_DIR / "data" / "customers_dirty.csv"
DEFAULT_OUTPUT_PATH = BASE_DIR / "output" / "customers_cleaned.json"
DEFAULT_LOG_PATH = BASE_DIR / "logs" / "errors.log"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments for input, output, and log paths."""
    parser = argparse.ArgumentParser(
        description="Clean and validate customer records from a CSV file and export valid rows to JSON."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=None,
        help=f"Path to input CSV file (default: {DEFAULT_INPUT_PATH})",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help=f"Path to output JSON file (default: {DEFAULT_OUTPUT_PATH})",
    )
    parser.add_argument(
        "--log",
        type=Path,
        default=DEFAULT_LOG_PATH,
        help=f"Path to error log file (default: {DEFAULT_LOG_PATH})",
    )
    return parser.parse_args(argv)


def print_summary(summary: ProcessingSummary) -> None:
    """Display the processing summary in the terminal."""
    print("\n=== Customer Data Cleaning Summary ===")
    print(f"Total records processed : {summary.total_records}")
    print(f"Valid records           : {summary.valid_records}")
    print(f"Invalid records         : {summary.invalid_records}")
    print(f"Duplicate records       : {summary.duplicate_records}")
    print(f"JSON output location    : {summary.output_path.resolve()}")
    print(f"Error log location      : {summary.log_path.resolve()}")


def main(argv: list[str] | None = None) -> int:
    """Run the customer data cleaning pipeline and return an exit code."""
    args = parse_args(argv)
    input_path = args.input if args.input is not None else DEFAULT_INPUT_PATH

    if args.input is None and not input_path.exists():
        print(f"Input file not found. Generating synthetic dataset at: {input_path}")
        create_sample_csv(input_path)

    try:
        with CustomerDataCleaner(log_path=args.log) as cleaner:
            summary = cleaner.clean_csv(input_path=input_path, output_path=args.output)
    except (FileNotFoundError, ValueError, csv.Error, OSError, UnicodeDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print_summary(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
