# --- Imports: Standard libraries for file paths, logging, time, and HTTP requests ---
import json
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

# --- Configuration: Coordinates for major South African cities ---
CITIES = {
    "johannesburg": {"latitude": -26.2041, "longitude": 28.0473},
    "cape_town": {"latitude": -33.9249, "longitude": 18.4241},
    "durban": {"latitude": -29.8587, "longitude": 31.0218},
    "pretoria": {"latitude": -25.7479, "longitude": 28.2293},
    "bloemfontein": {"latitude": -29.0852, "longitude": 26.1596},
}

# --- Timezone: Explicitly set to SAST for accurate API timestamps ---
TIMEZONE = "Africa/Johannesburg"

# --- The function takes a city name, looks up its coordinates. --- 
# --- Asks the API for the daily weather, and returns the response as a Python dictionary.---
# --- The timeout stops the script from hanging forever if the API doesn't answer. --- 
# --- Raise_for_status() makes it fail loudly on an HTTP error instead of continuing quietly.---
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"


def fetch_weather(city):
    coords = CITIES[city]
    params = {
        "latitude": coords["latitude"],
        "longitude": coords["longitude"],
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max,uv_index_max",
        "timezone": TIMEZONE,
        "past_days": 1,
    }
    response = requests.get(WEATHER_URL, params=params, timeout=30)
    response.raise_for_status()
    return response.json()

    # --- Let's run a simple test to see if the function works as expected.--- 
    # --- If it does, we can move on to the next step of saving the data to a file. ---
#data = fetch_weather("pretoria")
#print(data["daily"])

AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"


def fetch_air_quality(city):
    # Look up this city's coordinates
    coords = CITIES[city]

    # Ask for hourly pollution readings: PM10, PM2.5 and the US air quality index
    params = {
        "latitude": coords["latitude"],
        "longitude": coords["longitude"],
        "hourly": "pm10,pm2_5,us_aqi",
        "timezone": TIMEZONE,
        "past_days": 1,
    }

    # Same pattern as fetch_weather: call the API, fail loudly on errors
    response = requests.get(AIR_QUALITY_URL, params=params, timeout=30)
    response.raise_for_status()
    return response.json()


# --- Builds the folder path (source/city/date), wraps the API response in a metadata. ---
# --- Envelope, and writes a date-stamped JSON file. The date in the filename ensures. ---
# --- Idempotency, so running the script twice on the same day overwrites the file. ---
# --- Instead of creating duplicates. ---
def save_raw(source, city, data):
    ingest_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    folder = Path("data/raw") / source / f"city={city}" / f"ingest_date={ingest_date}"
    folder.mkdir(parents=True, exist_ok=True)

    record = {
        "metadata": {
            "source": source,
            "city": city,
            "ingested_at_utc": datetime.now(timezone.utc).isoformat(),
        },
        "payload": data,
    }

    path = folder / f"{source}_{city}_{ingest_date}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(record, f, indent=2)
    return path


def main():
    # Set up logging so each step prints a timestamped message in the terminal
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    # Keep track of any cities that fail so we can report them at the end
    failures = []

    # Repeat the same steps for every city in our CITIES dictionary
    for city in CITIES:
        try:
            # 1. Call the API for this city
            data = fetch_weather(city)

            # 2. Save the raw response to a JSON file
            path = save_raw("weather", city, data)

            logging.info("OK   weather / %s -> %s", city, path)

            # 3. Air quality: same steps with the second API
            air = fetch_air_quality(city)
            path = save_raw("air_quality", city, air)
            logging.info("OK   air_quality / %s -> %s", city, path)
        except requests.RequestException as exc:
            # If either API call fails, log it and carry on with the next city
            logging.error("FAIL %s: %s", city, exc)
            failures.append(city)

        # Short pause between calls to be polite to a free API
        time.sleep(0.5)

    # Exit with an error code if any city failed, so a scheduler can detect it
    if failures:
        sys.exit(1)


# Only run main() when this file is executed directly (python ingest.py),
# not when it is imported from another file
if __name__ == "__main__":
    main()