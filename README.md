# Air Quality & Weather Pipeline — Vietnam

A daily batch pipeline that collects hourly air quality (PM2.5, PM10) and weather data for four Vietnamese cities from Open-Meteo, stores every raw API response, loads it idempotently into PostgreSQL, runs data quality checks, and supports SQL analysis of pollution patterns.

**Stack:** Python 3 · requests · psycopg 3 · PostgreSQL · SQL (CTEs, window functions) · PowerShell · Windows Task Scheduler · Git

---

## Architecture

```mermaid
flowchart LR
    subgraph SRC["Open-Meteo APIs"]
        A1["Air Quality API<br/>(CAMS model)<br/>pm2_5, pm10"]
        A2["Forecast API<br/>temperature, humidity,<br/>precipitation, wind"]
    end

    SCH["Windows Task Scheduler<br/>daily, catch-up if missed"] --> PS["scripts/run_pipeline.ps1<br/>logging + retention"]
    PS --> ORC["src/run_pipeline.py<br/>stop at first failure"]

    ORC --> EX["src/extract.py<br/>retry + error isolation"]
    A1 --> EX
    A2 --> EX
    EX --> RAW[("data/raw/*.json<br/>every fetch kept")]

    RAW --> LD["src/transform.py + src/load.py<br/>idempotent UPSERT"]
    LD --> DB[("PostgreSQL<br/>locations<br/>air_quality_hourly<br/>weather_hourly")]
    DB --> VW["v_air_weather_hourly<br/>(view)"]

    VW --> QC["src/check_quality.py<br/>hard → exit 1, soft → WARN"]
    VW --> AN["sql/analysis/*.sql"]
    PS --> LOG[("logs/")]
```

**Flow:** extract → load → quality check, orchestrated by `src/run_pipeline.py` and scheduled daily. Each step is a separate process; the pipeline stops at the first failing step and returns a non-zero exit code, which Task Scheduler records.

---

## Data sources

| Source | Variables | Notes |
|---|---|---|
| [Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api) | `pm2_5`, `pm10` (µg/m³) | **Model estimates** from CAMS, not ground-station measurements |
| [Open-Meteo Forecast API](https://open-meteo.com/en/docs) | `temperature_2m`, `relative_humidity_2m`, `precipitation`, `wind_speed_10m` | `precipitation` is the total over the preceding hour |

Locations: Hà Nội (HN), Đà Nẵng (DN), TP. Hồ Chí Minh (HCM), Cần Thơ (CT), configured in `config/locations.csv`. All timestamps are requested in Vietnam time (`Asia/Ho_Chi_Minh`) and stored as `TIMESTAMPTZ`.

**Important characteristics of the data**

- The two APIs use different model grids (~11 km apart) and return different time ranges (weather extends further into the future than air quality). Analysis therefore uses a `LEFT JOIN` from weather to air quality.
- Each response contains both past hours and forecasts. A row is a **forecast** when `valid_at > fetched_at`; analysis queries use only non-forecast rows.

---

## Project structure

```
├── config/locations.csv        # locations to fetch
├── data/raw/<air|weather>/     # raw JSON: <location_id>_<fetched_at UTC>.json (git-ignored)
├── docs/findings.md            # analysis notes
├── logs/                       # pipeline logs, 30-day retention (git-ignored)
├── scripts/
│   ├── run_pipeline.ps1        # entry point for the scheduler
│   └── register_task.ps1       # registers the daily Windows task
├── sql/
│   ├── schema.sql              # tables
│   ├── seed_locations.sql
│   ├── views.sql               # v_air_weather_hourly
│   └── analysis/               # coverage, gap check, analysis queries
└── src/
    ├── extract.py              # API → raw JSON (supports --past-days for backfill)
    ├── transform.py            # raw JSON → rows
    ├── load.py                 # rows → PostgreSQL (UPSERT)
    ├── check_quality.py        # data quality checks
    ├── run_pipeline.py         # orchestrates extract → load → quality
    ├── db.py                   # connection (reads .env)
    ├── check_db.py
    └── inspect_raw.py
```

---

## Data model

| Table | Primary key | Columns |
|---|---|---|
| `locations` | `location_id` | location metadata and coordinates |
| `air_quality_hourly` | `(location_id, valid_at)` | `pm2_5`, `pm10`, `fetched_at` |
| `weather_hourly` | `(location_id, valid_at)` | `temperature_c`, `humidity_pct`, `precipitation_mm`, `wind_speed_kmh`, `fetched_at` |

- `valid_at`: the hour the value refers to. `fetched_at`: when the API was called. Both are `TIMESTAMPTZ`.
- View `v_air_weather_hourly`: weather `LEFT JOIN` air quality, plus `valid_at_vn` (local time) and `is_forecast`.

---

## Key design decisions

| Decision | Reason |
|---|---|
| Keep every raw API response | Allows reloading after fixing transform logic without calling the API again; provides an audit trail |
| Composite key `(location_id, valid_at)` + UPSERT with `WHERE EXCLUDED.fetched_at > table.fetched_at` | Re-running the load is **idempotent** (writes nothing), and each hour always holds the most recent fetch, even if files are processed out of order |
| Separate processes per step, stop at first failure | A failed extract never triggers a load of incomplete data; the exit code tells the scheduler what happened |
| Quality checks defined as data (a list), hard vs. soft | Adding a check is one entry; critical problems stop the pipeline, minor ones only warn |
| Staleness check based on `fetched_at` | Detects when the scheduled job has silently stopped running |
| Default `past_days=2` on daily runs | One missed day is recovered automatically; overlapping hours are safely overwritten thanks to idempotent UPSERT |
| Windows Task Scheduler | Database runs locally; supports catch-up when the machine was off at the scheduled time. cron would need WSL or a VPS; GitHub Actions would require moving the database to the cloud and raw files to object storage |
| Daily averages require ≥ 18 of 24 hours | Prevents partial days (first/last day of data) from producing misleading averages |

---

## Setup

**Requirements:** Windows, Python 3, PostgreSQL, Git.

```powershell
# 1. Environment
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Configuration: copy the template and fill in database credentials
Copy-Item .env.example .env

# 3. Database objects (after creating database "airweather" and user "airweather_app")
$env:PGCLIENTENCODING = "UTF8"
psql -U airweather_app -d airweather -f sql/schema.sql
psql -U airweather_app -d airweather -f sql/seed_locations.sql
psql -U airweather_app -d airweather -f sql/views.sql
```

## Running

```powershell
# Full pipeline (extract → load → quality)
python -m src.run_pipeline

# One-off backfill of past data (max 92 days), then load
python -m src.extract --past-days 92
python -m src.load

# Schedule daily runs
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\register_task.ps1
```

## Operations

- **Logs:** `logs/pipeline_<timestamp>.log`, one file per run, deleted after 30 days.
- **Task status:** `Get-ScheduledTaskInfo -TaskName "AirWeatherPipeline"` (`LastTaskResult = 0` means success).
- **Recovering from a long outage:** run `sql/analysis/00_gap_check.sql`; if hours are missing, run `python -m src.extract --past-days <N>` followed by `python -m src.load`.

---

## Data quality checks

| Check | What it catches |
|---|---|
| `humidity_ngoai_0_100` | Relative humidity outside 0–100 % |
| `nhiet_do_phi_ly` | Physically implausible temperatures |
| `mua_gio_am` | Negative precipitation or wind speed |
| `pm_am_hoac_qua_lon` | Negative or extreme PM values |
| `pm10_nho_hon_pm2_5` | PM10 smaller than PM2.5 (PM2.5 is a subset of PM10) |
| `weather_thieu_gio` / `air_thieu_gio` | Missing hours in a time series |
| `weather_co_null` | Null values in weather data |
| `join_air_khong_khop` | Mismatches when joining air quality to weather |
| `du_lieu_cu_hon_24h` | No new data fetched in the last 24 hours |

---

## Analysis

Queries in `sql/analysis/`:

| File | Question |
|---|---|
| `00_gap_check.sql` | Are there missing hours? (`LAG` window function) |
| `01_coverage.sql`, `01b_common_range.sql` | How much data does each source cover? |
| `02_daily_pm25.sql` | Daily PM2.5 per city, compared with the WHO 24-hour guideline (15 µg/m³) |
| `03_rain_wind_vs_pm25.sql` | How does PM2.5 differ across rain and wind conditions? |
| `04_peak_hours.sql` | Which hours of the day have the highest PM2.5? (`RANK() OVER (PARTITION BY ...)`) |

### Findings

- **Wind matters except in Đà Nẵng:** over ~74 days (n = 1,784 hours per city), wind speed is moderately negatively correlated with PM2.5 in Hà Nội (r = −0.49), Cần Thơ (−0.46) and Hồ Chí Minh City (−0.36), but not in Đà Nẵng (r = 0.10).
- **Night-time peaks:** average PM2.5 is highest at 01:00–03:00 in Hà Nội (~45 µg/m³) and in the early morning or late evening in Cần Thơ and HCMC; Đà Nẵng is the exception, with lower levels and a weak midday maximum.
- **Hourly rain shows weak correlation** with PM2.5 (|r| ≤ 0.17), likely because most hours have zero precipitation; a grouped comparison is more informative.

These relationships come from **model data** (CAMS uses the same meteorological fields to simulate dispersion and wet deposition), so they describe the model's behaviour and are not evidence of causation.

---

## Data limitations

- Air quality values are model estimates, not station measurements.
- Backfill on 2026-12-10 with `past_days=92`: air quality covers the full 92 days (from 2026-09-09), but the Forecast API returned weather values only from **2026-09-27 09:00** (Vietnam time). The first 441 hours were empty for all variables and are dropped during transform. Analysis uses the common range from 2026-09-27. The gap was not filled with the Historical Weather API to avoid mixing two different models.
- The pipeline runs on a personal machine; days when the machine is off for longer than the `past_days` buffer must be backfilled manually.

---

## Future work

- Alerting on failure (email/Telegram).
- Incremental load: process only raw files not yet loaded.
- Move the database to managed PostgreSQL and scheduling to GitHub Actions, with raw files in object storage.
- Dashboard on top of the analysis queries.
