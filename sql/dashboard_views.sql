-- 1) PM2.5 trung bình ngày, chỉ tính ngày đủ >= 18 giờ quan trắc (không lấy forecast)
CREATE OR REPLACE VIEW v_dash_daily_pm25 AS
SELECT
    location_id,
    (valid_at_vn)::date        AS day_vn,
    AVG(pm2_5)                 AS pm25_avg,
    COUNT(pm2_5)               AS hours_with_data
FROM v_air_weather_hourly
WHERE NOT is_forecast
GROUP BY location_id, (valid_at_vn)::date
HAVING COUNT(pm2_5) >= 18;

-- 2) Chuỗi giờ cho biểu đồ chi tiết (gồm cả forecast để vẽ nét đứt)
CREATE OR REPLACE VIEW v_dash_hourly AS
SELECT location_id, valid_at_vn, is_forecast,
       pm2_5, pm10, temperature_c, humidity_pct,
       precipitation_mm, wind_speed_kmh
FROM v_air_weather_hourly;

-- 3) Độ tươi dữ liệu: dashboard hiển thị "cập nhật lần cuối"
CREATE OR REPLACE VIEW v_dash_freshness AS
SELECT location_id,
       MAX(valid_at_vn) FILTER (WHERE NOT is_forecast) AS last_observed_vn
FROM v_air_weather_hourly
GROUP BY location_id;