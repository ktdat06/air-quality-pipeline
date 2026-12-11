CREATE ROLE airweather_reader LOGIN PASSWORD ' ';
GRANT CONNECT ON DATABASE airweather TO airweather_reader;
GRANT USAGE ON SCHEMA public TO airweather_reader;
GRANT SELECT ON v_dash_daily_pm25, v_dash_hourly, v_dash_freshness, locations
    TO airweather_reader;