"""Clean and validate the raw Delhi PM2.5 measurements."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_FILE = (
    PROJECT_ROOT / "data" / "raw"
    / "measurements_delhi_pm25_2024-11-01_to_2024-11-07.json"
)
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
CLEAN_FILE = PROCESSED_DIR / "cleaned_measurements.csv"
INVALID_FILE = PROCESSED_DIR / "invalid_measurements.csv"

REQUIRED_FIELDS = ["station_id", "parameter_name", "unit", "collected_at", "value"]
DUPLICATE_KEY = ["station_id", "parameter_name", "collected_at"]


def load_records(path):
    """Read the raw JSON file and return the records as a DataFrame."""
    with open(path, encoding="utf-8") as file:
        payload = json.load(file)

    records = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(records, list) or not all(isinstance(r, dict) for r in records):
        raise ValueError("Expected a 'data' array containing record objects.")

    meta = payload.get("meta", {})
    if meta.get("truncated"):
        print("Warning: the API marked this file as truncated.")
    if meta.get("rows") not in (None, len(records)):
        print(f"Warning: meta.rows is {meta['rows']}, but found {len(records)} records.")

    df = pd.DataFrame(records)
    # Add any required column that no record contained
    for field in REQUIRED_FIELDS:
        if field not in df.columns:
            df[field] = None
    return df


def find_missing(df):
    """Return a True/False table marking missing or blank required fields."""
    blank = df[REQUIRED_FIELDS].apply(
        lambda column: column.astype(str).str.strip() == ""
    )
    return df[REQUIRED_FIELDS].isna() | blank


def add_reason(reasons, mask, message):
    """Append a message to the error reason of every row selected by mask."""
    reasons.loc[mask] += message + "; "


def validate(df):
    """Split the data into valid and invalid rows."""
    missing = find_missing(df)
    timestamps = pd.to_datetime(df["collected_at"], format="ISO8601", errors="coerce")
    values = pd.to_numeric(df["value"], errors="coerce")

    reasons = pd.Series("", index=df.index)
    for field in REQUIRED_FIELDS:
        add_reason(reasons, missing[field], f"missing {field}")
    add_reason(reasons, ~missing["collected_at"] & timestamps.isna(), "bad timestamp")
    add_reason(reasons, ~missing["value"] & ~np.isfinite(values), "value not numeric")
    add_reason(reasons, values < 0, "negative value")

    converted = df.copy()
    converted["collected_at"] = timestamps
    converted["value"] = values

    # Look for duplicates only among otherwise valid rows; the first one is kept
    is_duplicate = pd.Series(False, index=df.index)
    passed = reasons == ""
    is_duplicate.loc[passed] = converted.loc[passed].duplicated(subset=DUPLICATE_KEY)
    add_reason(reasons, is_duplicate, "duplicate")

    valid = converted[reasons == ""]
    invalid = df[reasons != ""].copy()  # original, unconverted values
    invalid["error_reason"] = reasons[reasons != ""].str.rstrip("; ")
    invalid.insert(0, "record_number", invalid.index + 1)

    return valid, invalid, missing.sum(), int(is_duplicate.sum())


def save_csv(df, path):
    """Save a DataFrame as CSV. utf-8-sig lets Excel display µg/m³ correctly."""
    df.to_csv(path, index=False, encoding="utf-8-sig", date_format="%Y-%m-%d %H:%M:%S")


def print_summary(total, valid, invalid, missing_counts, duplicates):
    print(f"Total records:   {total}")
    print(f"Valid records:   {len(valid)}")
    print(f"Invalid records: {len(invalid)} (includes duplicates)")
    print(f"Duplicates:      {duplicates}")
    print("Missing values per required field:")
    print(missing_counts.to_string())
    if not valid.empty:
        print(f"Highest valid value: {valid['value'].max()}")
    print(f"Saved: {CLEAN_FILE}")
    print(f"Saved: {INVALID_FILE}")


def main():
    try:
        df = load_records(RAW_FILE)
        valid, invalid, missing_counts, duplicates = validate(df)
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        save_csv(valid, CLEAN_FILE)
        save_csv(invalid, INVALID_FILE)
    except (OSError, ValueError) as error:
        print(f"Error: {error}")
        return 1

    print_summary(len(df), valid, invalid, missing_counts, duplicates)
    return 0


if __name__ == "__main__":
    sys.exit(main())