import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

AIR_COLUMNS = {"pm2_5": "pm2_5", "pm10": "pm10"}  # tên API -> tên cột
WEATHER_COLUMNS = {
    "temperature_2m": "temperature_c",
    "relative_humidity_2m": "humidity_pct",
    "precipitation": "precipitation_mm",
    "wind_speed_10m": "wind_speed_kmh",
}


def parse_filename(path: Path) -> tuple[str, datetime]:
    # 'HN_20261209T011403Z' -> ('HN', 2026-12-09 01:14:03 UTC)
    location_id, ts = path.stem.rsplit("_", 1)
    fetched_at = datetime.strptime(ts, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    return location_id, fetched_at


def build_rows(path: Path, column_map: dict[str, str]) -> list[tuple]:
    location_id, fetched_at = parse_filename(path)
    with path.open(encoding="utf-8") as f:
        data = json.load(f)

    tz = timezone(timedelta(seconds=data["utc_offset_seconds"]))
    hourly = data["hourly"]
    times = hourly["time"]
    api_names = list(column_map)

    for name in api_names:
        if len(hourly[name]) != len(times):
            raise ValueError(f"{path.name}: '{name}' lệch độ dài với 'time'")

    rows = []
    for i, t in enumerate(times):
        values = [hourly[name][i] for name in api_names]
        if all(v is None for v in values):  # bỏ dòng không có số đo nào
            continue
        valid_at = datetime.fromisoformat(t).replace(tzinfo=tz)
        rows.append((location_id, valid_at, fetched_at, *values))
    return rows