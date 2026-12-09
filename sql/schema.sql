CREATE TABLE IF NOT EXISTS locations (
    location_id TEXT PRIMARY KEY,           
    name        TEXT NOT NULL,
    latitude    DOUBLE PRECISION NOT NULL,   
    longitude   DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS air_quality_hourly (
    location_id TEXT NOT NULL REFERENCES locations (location_id),
    valid_at    TIMESTAMPTZ NOT NULL,
    fetched_at  TIMESTAMPTZ NOT NULL,
    pm2_5       DOUBLE PRECISION CHECK (pm2_5 >= 0),   
    pm10        DOUBLE PRECISION CHECK (pm10 >= 0),   
    PRIMARY KEY (location_id, valid_at)
);

CREATE TABLE IF NOT EXISTS weather_hourly (
    location_id      TEXT NOT NULL REFERENCES locations (location_id),
    valid_at         TIMESTAMPTZ NOT NULL,
    fetched_at       TIMESTAMPTZ NOT NULL,
    temperature_c    DOUBLE PRECISION,
    humidity_pct     DOUBLE PRECISION CHECK (humidity_pct BETWEEN 0 AND 100),
    precipitation_mm DOUBLE PRECISION CHECK (precipitation_mm >= 0),  
    wind_speed_kmh   DOUBLE PRECISION CHECK (wind_speed_kmh >= 0)
    ,PRIMARY KEY (location_id, valid_at)
);