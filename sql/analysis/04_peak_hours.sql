WITH theo_gio AS (
    SELECT location_id,
           EXTRACT(HOUR FROM valid_at_vn)::int AS gio,
           ROUND(AVG(pm2_5)::numeric, 1)       AS pm25_tb,
           COUNT(pm2_5)                        AS so_mau
    FROM v_air_weather_hourly
    WHERE NOT is_forecast AND pm2_5 IS NOT NULL
    GROUP BY location_id, EXTRACT(HOUR FROM valid_at_vn)
),
xep_hang AS (
    SELECT *, RANK() OVER (PARTITION BY location_id
                           ORDER BY pm25_tb DESC) AS hang
    FROM theo_gio
)
SELECT * FROM xep_hang WHERE hang <= 3
ORDER BY location_id, hang;