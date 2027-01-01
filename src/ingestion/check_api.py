import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv


# API metadata endpoint
META_URL = "https://airquality.xkdr.org/v1/meta"

# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]


def get_api_key():
    """Read the API key from the .env file."""

    load_dotenv(PROJECT_ROOT / ".env")

    api_key = os.getenv("AQI_API_KEY", "").strip()

    if not api_key or api_key == "your_api_key_here":
        return None

    return api_key


def check_api(api_key):
    """Connect to the air quality API."""

    headers = {
        "Authorization": f"Bearer {api_key}"
    }

    try:
        response = requests.get(
            META_URL,
            headers=headers,
            timeout=30
        )

        response.raise_for_status()

        metadata = response.json()

        print("\nAPI connection successful!")
        print("\nAPI Metadata:")
        print(json.dumps(metadata, indent=4)[:3000])

        return True

    except requests.exceptions.Timeout:
        print("Error: API request timed out.")

    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to the API.")

    except requests.exceptions.HTTPError:
        print(f"HTTP Error: {response.status_code}")
        if response.status_code in (401, 403):
            print("Check your API key in the .env file.")

    except requests.exceptions.RequestException as error:
        print(f"Request Error: {error}")

    except ValueError:
        print("Error: API did not return valid JSON.")

    return False


def main():

    api_key = get_api_key()

    if api_key is None:
        print("Error: API key missing. Check your .env file.")
        return 1

    success = check_api(api_key)

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())