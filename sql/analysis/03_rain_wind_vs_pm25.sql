WITH x AS (
    SELECT location_id, pm2_5,
           CASE WHEN precipitation_mm = 0   THEN '1_khong_mua'
                WHEN precipitation_mm < 2.5 THEN '2_mua_nho'
                ELSE '3_mua_vua_tro_len' END       AS nhom_mua,
           CASE WHEN wind_speed_kmh < 5   THEN '1_lang'
                WHEN wind_speed_kmh < 15  THEN '2_vua'
                ELSE '3_manh' END                   AS nhom_gio
    FROM v_air_weather_hourly
    WHERE NOT is_forecast AND pm2_5 IS NOT NULL
)

SELECT location_id,
       ROUND(corr(pm2_5, wind_speed_kmh)::numeric, 2)   AS r_gio,
       ROUND(corr(pm2_5, precipitation_mm)::numeric, 2) AS r_mua,
       COUNT(*) AS n
FROM v_air_weather_hourly
WHERE NOT is_forecast AND pm2_5 IS NOT NULL
GROUP BY location_id;