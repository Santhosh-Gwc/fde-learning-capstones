"""Customer data cleaning module.

Reads raw customer records from a CSV file, cleans formatting,
validates fields, removes duplicate customer IDs, logs rejected
records with clear reasons, and exports valid records to JSON.
"""

from __future__ import annotations

import csv
import json
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REQUIRED_COLUMNS: set[str] = {"customer_id", "name", "age", "email"}
MIN_AGE: int = 18
MAX_AGE: int = 120

CUSTOMER_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")
NAME_PATTERN = re.compile(r"^[A-Za-z .'-]+$")
EMAIL_PATTERN = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$")


@dataclass
class CustomerRecord:
    """Represents a validated and cleaned customer record."""

    customer_id: str
    name: str
    age: int
    email: str

    def to_dict(self) -> dict[str, Any]:
        """Convert the customer record to a JSON-serializable dictionary."""
        return {
            "customer_id": self.customer_id,
            "name": self.name,
            "age": self.age,
            "email": self.email,
        }


@dataclass
class ProcessingSummary:
    """Holds counts and file locations from a cleaning run."""

    total_records: int
    valid_records: int
    invalid_records: int
    duplicate_records: int
    output_path: Path
    log_path: Path


def clean_whitespace(value: str | None) -> str:
    """Trim outer whitespace and collapse internal spaces."""
    if value is None:
        return ""
    return " ".join(value.split())


def normalize_email(value: str | None) -> str:
    """Trim whitespace and lowercase an email address."""
    return clean_whitespace(value).lower()


def validate_customer_id(customer_id: str) -> str | None:
    """Return an error reason if customer_id is invalid, else None."""
    if not customer_id:
        return "Missing customer_id"
    if not CUSTOMER_ID_PATTERN.fullmatch(customer_id):
        return f"Invalid customer_id format: '{customer_id}'"
    return None


def validate_name(name: str) -> str | None:
    """Return an error reason if name is invalid, else None."""
    if not name:
        return "Missing name"
    if not NAME_PATTERN.fullmatch(name) or not any(ch.isalpha() for ch in name):
        return f"Invalid name: '{name}'"
    return None


def validate_age(age_text: str) -> tuple[int | None, str | None]:
    """Parse and validate age; return (age, None) or (None, error_reason)."""
    if not age_text:
        return None, "Missing age"
    if not re.fullmatch(r"-?\d+", age_text):
        return None, f"Invalid age (not an integer): '{age_text}'"

    age = int(age_text)
    if age < MIN_AGE or age > MAX_AGE:
        return None, f"Invalid age (must be {MIN_AGE}-{MAX_AGE}): {age}"
    return age, None


def validate_email(email: str) -> str | None:
    """Return an error reason if normalized email is invalid, else None."""
    if not email:
        return "Missing email"
    if ".." in email or not EMAIL_PATTERN.fullmatch(email):
        return f"Invalid email format: '{email}'"
    local_part, domain_part = email.split("@", maxsplit=1)
    if local_part.startswith(".") or local_part.endswith("."):
        return f"Invalid email format: '{email}'"
    if domain_part.startswith(".") or domain_part.startswith("-") or domain_part.endswith("-"):
        return f"Invalid email format: '{email}'"
    return None


def create_sample_csv(csv_path: Path) -> Path:
    """Create a synthetic dirty customer CSV dataset if none is provided."""
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    sample_rows = [
        ["customer_id", "name", "age", "email"],
        ["CUST-101", "  Alice   Johnson ", "29", "  ALICE.JOHNSON@Example.COM "],
        ["CUST-102", "Bob Smith", "34", "bob.smith@company.org"],
        ["CUST-103", "Dr. Clara O'Connor", "41", "Clara.OConnor@mail.co.uk"],
        ["", "Missing ID User", "25", "noid@example.com"],
        ["CUST-104", "", "30", "noname@example.com"],
        ["CUST-105", "David Lee", "-5", "david.lee@example.com"],
        ["CUST-106", "Eva Martinez", "twenty-eight", "eva@example.com"],
        ["CUST-107", "Frank White", "45", "frank.white@invalid"],
        ["CUST-101", "Alice Duplicate", "29", "alice.dup@example.com"],
        ["CUST-108", "Grace Kim", "52", ""],
        ["CUST-109", "Henry Brown", "150", "henry.brown@example.com"],
        ["CUST-110", "Ivy   Chen", "27", "ivy.chen@example.net", "extra_column"],
    ]

    with csv_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerows(sample_rows)

    return csv_path


class CustomerDataCleaner:
    """Cleans, validates, deduplicates, and exports customer CSV records."""

    def __init__(self, log_path: Path) -> None:
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._logger = self._create_logger()

    def _create_logger(self) -> logging.Logger:
        """Configure a dedicated file logger for rejected records."""
        logger_name = f"customer_data_cleaner.{id(self)}"
        logger = logging.getLogger(logger_name)
        logger.setLevel(logging.INFO)
        logger.propagate = False

        handler = logging.FileHandler(self.log_path, mode="w", encoding="utf-8")
        formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        return logger

    def close(self) -> None:
        """Flush and close all file handlers attached to the cleaner logger."""
        for handler in list(self._logger.handlers):
            handler.flush()
            handler.close()
            self._logger.removeHandler(handler)

    def __enter__(self) -> CustomerDataCleaner:
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()

    def _log_rejection(self, row_number: int, customer_id: str, reasons: list[str]) -> None:
        """Write a structured rejection entry to the error log."""
        id_label = customer_id if customer_id else "<empty>"
        joined_reasons = "; ".join(reasons)
        self._logger.warning(
            "Row %d rejected | customer_id=%s | reason=%s",
            row_number,
            id_label,
            joined_reasons,
        )

    def clean_csv(self, input_path: Path, output_path: Path) -> ProcessingSummary:
        """Read input CSV, validate records, log rejections, and write JSON."""
        input_path = Path(input_path)
        output_path = Path(output_path)

        if not input_path.is_file():
            self._logger.error("Input CSV file not found: %s", input_path)
            raise FileNotFoundError(f"Input CSV file not found: {input_path}")

        valid_customers: list[CustomerRecord] = []
        seen_ids: set[str] = set()
        total_records = 0
        invalid_records = 0
        duplicate_records = 0

        try:
            with input_path.open("r", encoding="utf-8-sig", newline="") as csv_file:
                reader = csv.DictReader(csv_file, restkey="__extra__", restval=None)
                if reader.fieldnames is None:
                    raise ValueError(f"CSV file '{input_path}' is empty or missing a header row.")

                header_columns = {col.strip() for col in reader.fieldnames if col is not None}
                missing_columns = REQUIRED_COLUMNS - header_columns
                if missing_columns:
                    missing_list = ", ".join(sorted(missing_columns))
                    raise ValueError(f"CSV file is missing required columns: {missing_list}")

                for row_number, raw_row in enumerate(reader, start=2):
                    total_records += 1
                    row = {
                        (k.strip() if isinstance(k, str) else k): v
                        for k, v in raw_row.items()
                    }

                    if "__extra__" in row:
                        invalid_records += 1
                        raw_id = clean_whitespace(row.get("customer_id"))
                        self._log_rejection(
                            row_number,
                            raw_id,
                            ["Malformed row: unexpected extra column(s)"],
                        )
                        continue

                    if any(row.get(col) is None for col in REQUIRED_COLUMNS):
                        invalid_records += 1
                        raw_id = clean_whitespace(row.get("customer_id"))
                        self._log_rejection(
                            row_number,
                            raw_id,
                            ["Malformed row: missing column(s)"],
                        )
                        continue

                    customer_id = clean_whitespace(row["customer_id"])
                    name = clean_whitespace(row["name"])
                    age_text = clean_whitespace(row["age"])
                    email = normalize_email(row["email"])

                    id_error = validate_customer_id(customer_id)
                    if id_error:
                        invalid_records += 1
                        self._log_rejection(row_number, customer_id, [id_error])
                        continue

                    if customer_id in seen_ids:
                        duplicate_records += 1
                        self._log_rejection(
                            row_number,
                            customer_id,
                            [f"Duplicate customer_id: '{customer_id}'"],
                        )
                        continue

                    errors: list[str] = []
                    name_error = validate_name(name)
                    if name_error:
                        errors.append(name_error)

                    age, age_error = validate_age(age_text)
                    if age_error:
                        errors.append(age_error)

                    email_error = validate_email(email)
                    if email_error:
                        errors.append(email_error)

                    if errors or age is None:
                        invalid_records += 1
                        self._log_rejection(row_number, customer_id, errors)
                        continue

                    seen_ids.add(customer_id)
                    valid_customers.append(
                        CustomerRecord(
                            customer_id=customer_id,
                            name=name,
                            age=age,
                            email=email,
                        )
                    )
        except (OSError, UnicodeDecodeError, csv.Error, ValueError) as exc:
            self._logger.error("Failed to process CSV '%s': %s", input_path, exc)
            raise

        output_path.parent.mkdir(parents=True, exist_ok=True)
        payload = [record.to_dict() for record in valid_customers]
        try:
            with output_path.open("w", encoding="utf-8") as json_file:
                json.dump(payload, json_file, indent=2, ensure_ascii=False)
                json_file.write("\n")
        except OSError as exc:
            self._logger.error("Failed to write JSON output '%s': %s", output_path, exc)
            raise

        return ProcessingSummary(
            total_records=total_records,
            valid_records=len(valid_customers),
            invalid_records=invalid_records,
            duplicate_records=duplicate_records,
            output_path=output_path,
            log_path=self.log_path,
        )
