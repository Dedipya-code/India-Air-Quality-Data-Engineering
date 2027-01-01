"""Download a sample of PM2.5 measurements and save the raw JSON response."""

import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

API_URL = "https://airquality.xkdr.org/v1/measurements"
QUERY = {
    "city": "Delhi",
    "parameter": "PM2.5",
    "start": "2024-11-01",
    "end": "2024-11-07",
    "format": "json",
}
# A little longer than the API's own 90-second query timeout
TIMEOUT_SECONDS = 100

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_FILE = (
    PROJECT_ROOT / "data" / "raw"
    / "measurements_delhi_pm25_2024-11-01_to_2024-11-07.json"
)


def get_api_key():
    """Return the API key from .env, or None if it is not set."""
    load_dotenv(PROJECT_ROOT / ".env")
    api_key = os.getenv("AQI_API_KEY", "").strip()
    if not api_key or api_key == "your_api_key_here":
        return None
    return api_key


def fetch_measurements(api_key):
    """Request the data. Return the response, or None if anything fails."""
    headers = {"Authorization": f"Bearer {api_key}"}

    try:
        response = requests.get(
            API_URL, headers=headers, params=QUERY, timeout=TIMEOUT_SECONDS
        )
        response.raise_for_status()
        response.json()  # only checks that the body is valid JSON
        return response
    except requests.exceptions.Timeout:
        print(f"Error: the request timed out ({TIMEOUT_SECONDS} seconds).")
    except requests.exceptions.ConnectionError:
        print("Error: could not connect. Check your internet connection.")
    except requests.exceptions.HTTPError as error:
        print_http_error(error.response)
    except requests.exceptions.JSONDecodeError:
        print("Error: the API returned invalid JSON. Nothing was saved.")
    except requests.exceptions.RequestException as error:
        # Print only the error type, so request headers can never leak
        print(f"Error: request failed ({type(error).__name__}).")
    return None


def print_http_error(response):
    """Show the status code and the API's documented error fields."""
    print(f"Error: HTTP {response.status_code} {response.reason}")
    try:
        body = response.json()
        print(f"{body.get('error')}: {body.get('detail')}")
    except (ValueError, AttributeError):
        print("The API did not return a readable error message.")


def save_raw_response(response):
    """Write the response bytes to disk exactly as received."""
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_bytes(response.content)


def print_summary(response):
    """Report the row count, truncation status and output path."""
    row_count = response.headers.get("X-Row-Count", "not provided")
    truncated = response.headers.get("X-Truncated", "not provided")

    print(f"Records returned (X-Row-Count): {row_count}")
    print(f"Truncated (X-Truncated): {truncated}")
    if truncated.lower() == "true":
        print("Warning: this is only part of the matching data.")
    print(f"Saved to: {OUTPUT_FILE}")


def main():
    api_key = get_api_key()
    if api_key is None:
        print("Error: AQI_API_KEY is missing. Add it to the .env file.")
        return 1

    response = fetch_measurements(api_key)
    if response is None:
        return 1

    try:
        save_raw_response(response)
    except OSError as error:
        print(f"Error: could not save the file: {error}")
        return 1

    print_summary(response)
    return 0


if __name__ == "__main__":
    sys.exit(main())