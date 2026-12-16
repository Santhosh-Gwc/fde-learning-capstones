# FDE Capstone Project — Customer Data Cleaning & Git/GitHub Setup

This repository contains the FDE capstone deliverables:

1. **Python — Data Cleaning Script (1.1):** Reads customer records from a dirty CSV file, cleans and validates fields, removes duplicate customer IDs, logs rejected records with reasons, and exports valid records to JSON.
2. **Git & GitHub — Team Repository Setup (0.1):** Structured repository with `.gitignore`, clean `main` branch workflow, feature branching, PR review, merge conflict resolution, and release tagging.

---

## Project Structure

```text
FDE_PROJECT/
├── .venv/                          # Local Python virtual environment (git-ignored)
├── python/
│   └── data_cleaner/
│       ├── cleaner.py              # Core validation, cleaning, logging, and JSON export logic
│       ├── main.py                 # CLI entry point and terminal summary
│       ├── data/
│       │   └── customers_dirty.csv # Input dataset (auto-generated if missing)
│       ├── output/
│       │   └── customers_cleaned.json # Validated JSON output
│       ├── logs/
│       │   └── errors.log          # Rejected records and validation error log
│       └── tests/
│           ├── test_cleaner.py     # Standard-library unittest suite
│           └── fixtures/
│               ├── missing_values.csv
│               ├── invalid_age_email.csv
│               └── duplicate_malformed.csv
├── .gitignore
└── README.md
```

---

## Environment Setup

1. Create and activate the virtual environment (PowerShell on Windows):

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Verify Python (no external packages are required; uses Python standard libraries only):

   ```powershell
   python --version
   ```

---

## Running the Data Cleaning Script

Run with the default paths (`data/customers_dirty.csv`, `output/customers_cleaned.json`, `logs/errors.log`):

```powershell
.\.venv\Scripts\python.exe python\data_cleaner\main.py
```

If `data/customers_dirty.csv` is not present and `--input` is omitted, the script automatically generates a synthetic dirty dataset before cleaning.

Run with custom file paths:

```powershell
.\.venv\Scripts\python.exe python\data_cleaner\main.py `
  --input python\data_cleaner\tests\fixtures\missing_values.csv `
  --output python\data_cleaner\output\customers_cleaned.json `
  --log python\data_cleaner\logs\errors.log
```

---

## Running Tests

Execute the unit tests (including the three bad-input CSV test fixtures):

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s python\data_cleaner\tests -v
```

---

## Cleaning & Validation Rules

- **Whitespace:** Trims leading/trailing whitespace and collapses internal extra spaces.
- **Customer ID:** Required; must match `^[A-Za-z0-9_-]+$`. Duplicate IDs are rejected and logged.
- **Name:** Required; must contain at least one letter and only letters, spaces, periods, apostrophes, or hyphens.
- **Age:** Required integer between `18` and `120` inclusive.
- **Email:** Normalized to lowercase and validated against standard `local@domain.tld` format (rejects missing `@`, missing TLD, spaces, or consecutive dots).
- **Malformed Rows:** Rows with missing or extra columns are rejected cleanly without crashing and recorded in `logs/errors.log`.

---

## Git & GitHub Workflow

1. Initialize Git locally (`git init -b main`) and verify `git status` excludes `.venv/`.
2. Create a feature branch (`git checkout -b feature/<name>`), commit changes, and push to your GitHub remote.
3. Open a Pull Request on GitHub, complete code review, resolve any merge conflicts cleanly, and merge into `main`.
4. Tag releases using annotated tags (e.g., `git tag -a v1.0.0 -m "Release v1.0.0"`).
