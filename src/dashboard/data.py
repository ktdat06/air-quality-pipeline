"""Tầng truy cập dữ liệu cho dashboard. Không phụ thuộc Streamlit."""
import os
from datetime import date, timedelta

import pandas as pd
import psycopg
from dotenv import load_dotenv

load_dotenv()


def _dsn() -> str:
    dsn = os.getenv("DATABASE_URL_READER")
    if not dsn:
        raise RuntimeError("Thiếu biến môi trường DATABASE_URL_READER")
    return dsn


def query_df(sql: str, params: tuple | None = None) -> pd.DataFrame:
    """Chạy SELECT, trả DataFrame. Tự dựng DataFrame để khỏi cần SQLAlchemy."""
    with psycopg.connect(_dsn(), connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            cols = [d.name for d in cur.description]
            rows = cur.fetchall()
    return pd.DataFrame(rows, columns=cols)


def load_locations() -> pd.DataFrame:
    return query_df("SELECT location_id, name FROM locations ORDER BY location_id")


def load_date_bounds() -> tuple[date, date]:
    df = query_df(
        "SELECT MIN(valid_at_vn)::date AS d_min, MAX(valid_at_vn)::date AS d_max "
        "FROM v_dash_hourly"
    )
    return df.loc[0, "d_min"], df.loc[0, "d_max"]


def load_freshness() -> pd.DataFrame:
    return query_df("SELECT location_id, last_observed_vn FROM v_dash_freshness")


def load_daily(location_ids: list, start: date, end: date) -> pd.DataFrame:
    return query_df(
        """
        SELECT location_id, day_vn, pm25_avg::float8 AS pm25_avg, hours_with_data
        FROM v_dash_daily_pm25
        WHERE location_id = ANY(%s) AND day_vn BETWEEN %s AND %s
        ORDER BY location_id, day_vn
        """,
        (list(location_ids), start, end),
    )


def load_hourly(location_ids: list, start: date, end: date) -> pd.DataFrame:
    return query_df(
        """
        SELECT location_id, valid_at_vn, is_forecast, pm2_5::float8 AS pm2_5
        FROM v_dash_hourly
        WHERE location_id = ANY(%s)
          AND valid_at_vn >= %s AND valid_at_vn < %s
        ORDER BY location_id, valid_at_vn
        """,
        (list(location_ids), start, end + timedelta(days=1)),
    )


if __name__ == "__main__":
    # Kiểm tra nhanh tầng dữ liệu mà không cần giao diện
    print(load_locations())
    print(load_freshness())
    print("Khoảng ngày:", load_date_bounds())