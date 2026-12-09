import sys
from src.db import get_connection

# (tên check, mức độ, SQL trả về 1 số = số vi phạm)
CHECKS = [
    # --- hard: dữ liệu sai chắc chắn ---
    ("humidity_ngoai_0_100", "hard",
     "SELECT count(*) FROM weather_hourly "
     "WHERE humidity_pct < 0 OR humidity_pct > 100"),
    ("nhiet_do_phi_ly", "hard",
     "SELECT count(*) FROM weather_hourly "
     "WHERE temperature_c < -10 OR temperature_c > 50"),
    ("mua_gio_am", "hard",
     "SELECT count(*) FROM weather_hourly "
     "WHERE precipitation_mm < 0 OR wind_speed_kmh < 0 OR wind_speed_kmh > 250"),
    ("pm_am_hoac_qua_lon", "hard",
     "SELECT count(*) FROM air_quality_hourly "
     "WHERE pm2_5 < 0 OR pm10 < 0 OR pm2_5 > 1000 OR pm10 > 1000"),
    ("weather_thieu_gio", "hard",
     """SELECT coalesce(sum(expected - actual), 0) FROM (
          SELECT (extract(epoch FROM max(valid_at) - min(valid_at)) / 3600)::int + 1 AS expected,
                 count(*) AS actual
          FROM weather_hourly GROUP BY location_id) t"""),
    # --- soft: đáng ngờ, chỉ cảnh báo ---
    ("pm10_nho_hon_pm2_5", "soft",
     "SELECT count(*) FROM air_quality_hourly WHERE pm10 < pm2_5"),
    ("air_thieu_gio", "soft",
     """SELECT coalesce(sum(expected - actual), 0) FROM (
          SELECT (extract(epoch FROM max(valid_at) - min(valid_at)) / 3600)::int + 1 AS expected,
                 count(*) AS actual
          FROM air_quality_hourly GROUP BY location_id) t"""),
    ("weather_co_null", "soft",
     "SELECT count(*) FROM weather_hourly WHERE temperature_c IS NULL "
     "OR humidity_pct IS NULL OR precipitation_mm IS NULL OR wind_speed_kmh IS NULL"),
    ("join_air_khong_khop", "soft",
     """SELECT count(*) FROM v_air_weather_hourly v
        WHERE v.pm2_5 IS NULL
          AND v.valid_at BETWEEN
              (SELECT min(valid_at) FROM air_quality_hourly)
              AND (SELECT max(valid_at) FROM air_quality_hourly)"""),
    ("du_lieu_cu_hon_24h", "soft",
     """SELECT count(*) FROM (
          SELECT location_id FROM weather_hourly
          GROUP BY location_id HAVING max(fetched_at) < now() - interval '24 hours') t"""),
]


def main() -> int:
    hard_fail = False
    with get_connection() as conn, conn.cursor() as cur:
        for name, level, sql in CHECKS:
            cur.execute(sql)
            bad = cur.fetchone()[0]
            if bad == 0:
                status = "PASS"
            elif level == "hard":
                status, hard_fail = "FAIL", True
            else:
                status = "WARN"
            print(f"[{status}] {name:<24} vi_pham={bad}")
    print("KET QUA:", "THAT BAI" if hard_fail else "DAT")
    return 1 if hard_fail else 0


if __name__ == "__main__":
    sys.exit(main())