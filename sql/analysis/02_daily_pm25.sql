SELECT location_id,
       valid_at_vn::date               AS ngay,
       COUNT(pm2_5)                    AS so_gio,
       ROUND(AVG(pm2_5)::numeric, 1)   AS pm25_tb,
       ROUND(MAX(pm2_5)::numeric, 1)   AS pm25_max,
       AVG(pm2_5) > 15                 AS vuot_quy_chuan_24h
FROM v_air_weather_hourly
WHERE NOT is_forecast
  AND valid_at_vn >= TIMESTAMP '2026-12-01 00:00:00'
  AND valid_at_vn <  TIMESTAMP '2026-12-02 00:00:00'
GROUP BY location_id, valid_at_vn::date
HAVING COUNT(pm2_5) >= 18
ORDER BY location_id, ngay;