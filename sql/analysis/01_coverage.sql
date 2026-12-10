SELECT location_id,
       is_forecast,
       MIN(valid_at_vn)  AS tu,
       MAX(valid_at_vn)  AS den,
       COUNT(*)          AS so_gio,
       COUNT(pm2_5)      AS so_gio_co_pm25,
       ROUND(100.0 * COUNT(pm2_5) / COUNT(*), 1) AS pct_pm25
FROM v_air_weather_hourly
GROUP BY location_id, is_forecast
ORDER BY location_id, is_forecast;