import csv
import json
import time
from datetime import datetime, timezone
from pathlib import Path
import requests

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
AIR_VARS = "pm2_5,pm10"
WEATHER_VARS = "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"
TIMEOUT_SECONDS = 30

ROOT = Path(__file__).resolve().parent.parent

def fetch(url, latitude, longitude, hourly):
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": hourly,
        "timezone": "Asia/Ho_Chi_Minh",
        "past_days": 1,
    }
    response = requests.get(url, params=params, timeout=TIMEOUT_SECONDS)
    if not response.ok:
            print(response.status_code, response.text)
    response.raise_for_status()
    return response.json()

def read_locations():
    csv_path = ROOT / "config" / "locations.csv"
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def fetch_with_retry(url, latitude, longitude, hourly, attempts=3):
    for attempt in range(1, attempts + 1):
        try:
            return fetch(url, latitude, longitude, hourly)
        except requests.exceptions.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else None
            is_client_error = status is not None and 400 <= status < 500 and status != 429
            if is_client_error or attempt == attempts:
                raise
            time.sleep(2**attempt)
        except requests.exceptions.RequestException:
            if attempt == attempts:
                raise
            time.sleep(2**attempt)

def save_raw(data, source, location_id, fetched_at):
    out_dir = ROOT / "data" / "raw" / source
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{location_id}_{fetched_at}.json"
    with out_file.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return out_file

def main():
    fetched_at = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    locations = read_locations()

    sources = [
        ("air", AIR_URL, AIR_VARS),
        ("weather", WEATHER_URL, WEATHER_VARS),
    ]

    success_count = 0
    failure_count = 0

    for loc in locations:
        location_id = loc["location_id"]
        lat = float(loc["latitude"])
        lon = float(loc["longitude"])

        for source, url, hourly in sources:
            try:
                data = fetch_with_retry(url, lat, lon, hourly, attempts=3)
                save_raw(data, source, location_id, fetched_at)
                success_count += 1
            except Exception as exc:
                failure_count += 1
                print(f"[FAIL] {source} | {location_id}: {exc}")

    print(f"Done ({fetched_at}): success={success_count}, failed={failure_count}")

# def main():
#     air = fetch(AIR_URL, 21.03, 105.85, AIR_VARS)
#     weather = fetch(WEATHER_URL, 21.03, 105.85, WEATHER_VARS)
#     print(air["hourly_units"])
#     print(air["hourly"]["time"][:3])
#     print(air["hourly"]["pm2_5"][:3])

#     print(weather["hourly_units"])
#     print(weather["hourly"]["time"][:3])
#     print(weather["hourly"]["temperature_2m"][:3])


if __name__ == "__main__":
    main()
