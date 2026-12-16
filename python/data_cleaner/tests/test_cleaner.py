"""Unit tests for the customer data cleaning application."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

DATA_CLEANER_DIR = Path(__file__).resolve().parent.parent
if str(DATA_CLEANER_DIR) not in sys.path:
    sys.path.insert(0, str(DATA_CLEANER_DIR))

from cleaner import (  # noqa: E402
    CustomerDataCleaner,
    clean_whitespace,
    create_sample_csv,
    normalize_email,
    validate_age,
    validate_email,
)

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


class TestCleanerHelpers(unittest.TestCase):
    """Tests for whitespace normalization and field validators."""

    def test_clean_whitespace_collapses_spaces(self) -> None:
        self.assertEqual(clean_whitespace("  Alice   Johnson  "), "Alice Johnson")
        self.assertEqual(clean_whitespace(None), "")

    def test_normalize_email_lowercases_and_trims(self) -> None:
        self.assertEqual(normalize_email("  USER@Example.COM "), "user@example.com")

    def test_validate_age_accepts_valid_and_rejects_invalid(self) -> None:
        self.assertEqual(validate_age("29"), (29, None))
        self.assertEqual(validate_age("-1")[0], None)
        self.assertEqual(validate_age("17")[0], None)
        self.assertEqual(validate_age("121")[0], None)
        self.assertEqual(validate_age("25.5")[0], None)
        self.assertEqual(validate_age("2_9")[0], None)

    def test_validate_email_rejects_malformed_addresses(self) -> None:
        self.assertIsNone(validate_email("alice@example.com"))
        self.assertIsNotNone(validate_email("invalid-email"))
        self.assertIsNotNone(validate_email("user@localhost"))
        self.assertIsNotNone(validate_email("a..b@example.com"))


class TestBadInputFixtures(unittest.TestCase):
    """Tests against the three bad-input CSV test fixtures."""

    def _run_fixture(self, fixture_name: str) -> tuple[object, list[dict[str, object]], str]:
        fixture_path = FIXTURES_DIR / fixture_name
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            output_path = tmp_path / "cleaned.json"
            log_path = tmp_path / "errors.log"

            with CustomerDataCleaner(log_path=log_path) as cleaner:
                summary = cleaner.clean_csv(fixture_path, output_path)

            cleaned_data = json.loads(output_path.read_text(encoding="utf-8"))
            log_text = log_path.read_text(encoding="utf-8")
            return summary, cleaned_data, log_text

    def test_missing_values_fixture(self) -> None:
        summary, cleaned_data, log_text = self._run_fixture("missing_values.csv")

        self.assertEqual(summary.total_records, 6)
        self.assertEqual(summary.valid_records, 2)
        self.assertEqual(summary.invalid_records, 4)
        self.assertEqual(summary.duplicate_records, 0)
        self.assertEqual(len(cleaned_data), 2)
        self.assertEqual(cleaned_data[0]["name"], "Sara Connor")
        self.assertEqual(cleaned_data[0]["email"], "sara.connor@example.com")
        self.assertIn("Missing customer_id", log_text)
        self.assertIn("Missing name", log_text)
        self.assertIn("Missing age", log_text)
        self.assertIn("Missing email", log_text)

    def test_invalid_age_email_fixture(self) -> None:
        summary, cleaned_data, log_text = self._run_fixture("invalid_age_email.csv")

        self.assertEqual(summary.total_records, 8)
        self.assertEqual(summary.valid_records, 2)
        self.assertEqual(summary.invalid_records, 6)
        self.assertEqual(summary.duplicate_records, 0)
        self.assertEqual([item["customer_id"] for item in cleaned_data], ["A-001", "A-002"])
        self.assertIn("Invalid age", log_text)
        self.assertIn("Invalid email format", log_text)

    def test_duplicate_and_malformed_fixture(self) -> None:
        summary, cleaned_data, log_text = self._run_fixture("duplicate_malformed.csv")

        self.assertEqual(summary.total_records, 7)
        self.assertEqual(summary.valid_records, 2)
        self.assertEqual(summary.invalid_records, 3)
        self.assertEqual(summary.duplicate_records, 2)
        self.assertEqual([item["customer_id"] for item in cleaned_data], ["D-001", "D-002"])
        self.assertIn("Duplicate customer_id", log_text)
        self.assertIn("Malformed row", log_text)
        self.assertIn("Invalid customer_id format", log_text)


class TestErrorHandlingAndSyntheticDataset(unittest.TestCase):
    """Tests exception handling and synthetic CSV generation."""

    def test_missing_file_raises_file_not_found(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            with CustomerDataCleaner(log_path=tmp_path / "errors.log") as cleaner:
                with self.assertRaises(FileNotFoundError):
                    cleaner.clean_csv(tmp_path / "does_not_exist.csv", tmp_path / "out.json")

    def test_missing_required_headers_raises_value_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            bad_csv = tmp_path / "bad_header.csv"
            bad_csv.write_text("customer_id,name\nC1,Alice\n", encoding="utf-8")

            with CustomerDataCleaner(log_path=tmp_path / "errors.log") as cleaner:
                with self.assertRaises(ValueError):
                    cleaner.clean_csv(bad_csv, tmp_path / "out.json")

    def test_create_sample_csv_generates_processable_dataset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            sample_csv = create_sample_csv(tmp_path / "sample.csv")
            output_json = tmp_path / "cleaned.json"
            log_file = tmp_path / "errors.log"

            with CustomerDataCleaner(log_path=log_file) as cleaner:
                summary = cleaner.clean_csv(sample_csv, output_json)

            self.assertTrue(output_json.is_file())
            self.assertGreater(summary.valid_records, 0)
            self.assertGreater(summary.invalid_records, 0)
            self.assertGreater(summary.duplicate_records, 0)


if __name__ == "__main__":
    unittest.main()
