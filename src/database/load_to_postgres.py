"""Load cleaned air quality measurements into PostgreSQL."""

import csv
import os
import sys
from datetime import datetime
from pathlib import Path

import psycopg
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CSV_FILE = PROJECT_ROOT / "data" / "processed" / "cleaned_measurements.csv"
ENV_VARS = ["DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD"]

INSERT_SQL = """
    INSERT INTO air_quality_measurements
        (station_id, parameter_name, unit, collected_at, value)
    VALUES (%s, %s, %s, %s, %s)
    ON CONFLICT (station_id, parameter_name, collected_at) DO NOTHING
"""


def get_db_settings():
    """Read the database credentials from .env."""
    load_dotenv(PROJECT_ROOT / ".env")
    missing = [name for name in ENV_VARS if not os.getenv(name)]
    if missing:
        raise ValueError(f"Missing in .env: {', '.join(missing)}")

    return {
        "host": os.getenv("DB_HOST"),
        "port": os.getenv("DB_PORT"),
        "dbname": os.getenv("DB_NAME"),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
        "connect_timeout": 10,
    }


def read_rows(path):
    """Read the CSV and return a list of tuples ready for insertion."""
    # utf-8-sig removes the byte order mark written by the cleaning script
    with open(path, newline="", encoding="utf-8-sig") as file:
        return [
            (
                row["station_id"],
                row["parameter_name"],
                row["unit"],
                datetime.fromisoformat(row["collected_at"]),
                float(row["value"]),
            )
            for row in csv.DictReader(file)
        ]


def load_rows(settings, rows):
    """Insert all rows in one transaction and return the number inserted."""
    # The with block commits on success, rolls back on error, then closes
    with psycopg.connect(**settings) as connection:
        with connection.cursor() as cursor:
            cursor.executemany(INSERT_SQL, rows)
            inserted = cursor.rowcount
    return inserted


def main():
    try:
        settings = get_db_settings()
        rows = read_rows(CSV_FILE)
        if not rows:
            print("The CSV has no data rows. Nothing to load.")
            return 0
        inserted = load_rows(settings, rows)
    except FileNotFoundError:
        print(f"Error: CSV file not found: {CSV_FILE}")
    except KeyError as error:
        print(f"Error: the CSV is missing the column {error}.")
    except (ValueError, OSError) as error:
        print(f"Error: {error}")
    except psycopg.OperationalError as error:
        print(f"Database connection or server error: {error}")
    except psycopg.Error as error:
        print(f"Database error, transaction rolled back: {error}")
    else:
        print(f"Records read:     {len(rows)}")
        print(f"Records inserted: {inserted}")
        print(f"Records skipped:  {len(rows) - inserted}")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())