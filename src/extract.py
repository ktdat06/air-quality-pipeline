import csv
import json
import time
from datetime import datetime, timezone
from pathlib import Path
import requests
import argparse

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

AIR_VARS = "pm2_5,pm10"
WEATHER_VARS = "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"
TIMEOUT_SECONDS = 30

DEFAULT_PAST_DAYS = 2
MAX_PAST_DAYS = 92

ROOT = Path(__file__).resolve().parent.parent

def past_days_type(value):
    n = int(value)
    if not 0 <= n <= MAX_PAST_DAYS:
        raise argparse.ArgumentTypeError(f"phải trong khoảng 0..{MAX_PAST_DAYS}, nhận {n}")
    return n

def parse_args():
    parser = argparse.ArgumentParser(description="Extract air + weather từ Open-Meteo")
    parser.add_argument(
        "--past-days", type=past_days_type, default=DEFAULT_PAST_DAYS,
        help=f"Số ngày quá khứ cần lấy (mặc định {DEFAULT_PAST_DAYS}, backfill tối đa {MAX_PAST_DAYS})",
    )
    return parser.parse_args()

def fetch(url, latitude, longitude, hourly, past_days):
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "hourly": hourly,
        "timezone": "Asia/Ho_Chi_Minh",
        "past_days": past_days,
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


def fetch_with_retry(url, latitude, longitude, hourly, past_days, attempts=3):
    for attempt in range(1, attempts + 1):
        try:
            return fetch(url, latitude, longitude, hourly, past_days)
        except requests.exceptions.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else None
            is_client_error = status is not None and 400 <= status < 500 and status != 429
            if is_client_error or attempt == attempts:
                raise
            delay = 2**attempt
            print(f"[RETRY] attempt {attempt}/{attempts}, sleep {delay}s due to HTTPError ({status}): {exc}")
            time.sleep(delay)
        except requests.exceptions.RequestException as exc:
            if attempt == attempts:
                raise
            delay = 2**attempt
            print(f"[RETRY] attempt {attempt}/{attempts}, sleep {delay}s due to RequestException: {exc}")
            time.sleep(delay)


def save_raw(data, source, location_id, fetched_at):
    out_dir = ROOT / "data" / "raw" / source
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{location_id}_{fetched_at}.json"
    with out_file.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return out_file


def main():
    args = parse_args()
    fetched_at = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    locations = read_locations()
    print(f"Start ({fetched_at}): past_days={args.past_days}, locations={len(locations)}")

    sources = [
        ("air", AIR_URL, AIR_VARS),
        ("weather", WEATHER_URL, WEATHER_VARS),
    ]

    success_count = 0
    failure_count = 0

    for loc in locations:
        location_id = loc["location_id"]

        for source, url, hourly in sources:
            try:
                lat = float(loc["latitude"])
                lon = float(loc["longitude"])
                data = fetch_with_retry(url, lat, lon, hourly, args.past_days, attempts=3)
                save_raw(data, source, location_id, fetched_at)
                n_hours = len(data.get("hourly", {}).get("time", []))
                print(f"[OK] {source} | {location_id}: {n_hours} giờ")
                success_count += 1
            except Exception as exc:
                failure_count += 1
                print(f"[FAIL] {source} | {location_id}: {exc}")

    print(f"Done ({fetched_at}): success={success_count}, failed={failure_count}")
    if failure_count:
        raise SystemExit(1)


if __name__ == "__main__":
    main()