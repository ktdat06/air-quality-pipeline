# src/inspect_raw.py
import json
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"


def inspect_file(path: Path) -> None:
    with path.open(encoding="utf-8") as f:
        data = json.load(f)

    print(f"\n=== {path.parent.name}/{path.name} ===")
    print("timezone:", data.get("timezone"))
    print("utc_offset_seconds:", data.get("utc_offset_seconds"))
    print("hourly_units:", data.get("hourly_units"))

    hourly = data["hourly"]
    times = hourly["time"]
    if not times:
        print("CẢNH BÁO: không có mốc giờ nào")
        return

    print(f"số mốc giờ: {len(times)} (trùng: {len(times) - len(set(times))})")
    print(f"từ {times[0]} đến {times[-1]}")

    for name, values in hourly.items():
        if name == "time":
            continue
        null_count = sum(v is None for v in values)
        note = "" if len(values) == len(times) else "  <-- LỆCH ĐỘ DÀI"
        print(f"  {name}: {null_count}/{len(values)} null{note}")


def main() -> None:
    for source in ("air", "weather"):
        files = sorted((RAW_DIR / source).glob("*.json"))
        print(f"\n{source}: {len(files)} file")
        for path in files:
            try:
                inspect_file(path)
            except (json.JSONDecodeError, KeyError) as e:
                print(f"LỖI {path.name}: {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()