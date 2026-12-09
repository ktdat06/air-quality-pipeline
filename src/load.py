from pathlib import Path

from src.db import get_connection
from src.transform import AIR_COLUMNS, WEATHER_COLUMNS, build_rows

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
TABLES = {
    "air": ("air_quality_hourly", AIR_COLUMNS),
    "weather": ("weather_hourly", WEATHER_COLUMNS),
}


def upsert_sql(table: str, measure_cols: list[str]) -> str:
    cols = ["location_id", "valid_at", "fetched_at", *measure_cols]
    placeholders = ", ".join(["%s"] * len(cols))
    updates = ",\n    ".join(f"{c} = EXCLUDED.{c}" for c in cols[2:])
    return f"""
INSERT INTO {table} ({", ".join(cols)})
VALUES ({placeholders})
ON CONFLICT (location_id, valid_at) DO UPDATE SET
    {updates}
WHERE EXCLUDED.fetched_at > {table}.fetched_at
"""


def main() -> None:
    with get_connection() as conn:
        for source, (table, column_map) in TABLES.items():
            sql = upsert_sql(table, list(column_map.values()))
            for path in sorted((RAW_DIR / source).glob("*.json")):
                try:
                    rows = build_rows(path, column_map)
                    with conn.transaction():
                        cur = conn.cursor()
                        cur.executemany(sql, rows)
                    print(f"{table} <- {path.name}: {len(rows)} dòng, {cur.rowcount} được ghi")
                except Exception as e:
                    print(f"LỖI {path.name}: {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()