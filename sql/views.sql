DROP VIEW IF EXISTS v_air_weather_hourly;

CREATE VIEW v_air_weather_hourly AS
SELECT
    w.location_id,
    w.valid_at,
    w.valid_at AT TIME ZONE 'Asia/Ho_Chi_Minh' AS valid_at_vn,
    w.temperature_c,
    w.humidity_pct,
    w.precipitation_mm,
    w.wind_speed_kmh,
    a.pm2_5,
    a.pm10,
    (w.valid_at > w.fetched_at) AS is_forecast
FROM weather_hourly w
LEFT JOIN air_quality_hourly a
       ON a.location_id = w.location_id
      AND a.valid_at    = w.valid_at;