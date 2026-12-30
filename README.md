# Best time to run

**[Live dashboard](https://best-time-to-run.streamlit.app)**

Is 6 am really the best time to run in Bengaluru? Not in winter: the air at the usual cleanest hour, mostly 2-4 pm, had 32% less PM2.5.

To answer that, I built a pipeline that collects hourly readings from 9 monitoring stations and a daily forecast, stores them as Parquet, cleans and matches them with SQL in DuckDB, and backtests different ways of picking an hour. It runs daily on GitHub Actions, with the results in a Streamlit dashboard.

It also tests something weather apps don't tell you: whether checking the forecast is any better than knowing your city's usual pattern. That part is still collecting data.

**Stack:** Python, SQL, DuckDB, pandas, Parquet, Streamlit, Plotly, pytest, GitHub Actions

## Architecture

```
Open-Meteo API (forecasts) --+
                             +--> Python ingestion --> Parquet --> DuckDB (SQL) --> backtest --> Streamlit
OpenAQ API (sensors) --------+
```

| Layer | Code | What it does |
|---|---|---|
| Ingestion | `src/collect/` | Pagination, retries with backoff, rate limit handling |
| Storage | `data/raw/` | Parquet files, enough to rebuild the database from scratch |
| Transformation | `src/db/*.sql` | Quality flags, station medians, forecast matching |
| Analysis | `src/analysis/` | Backtest of each strategy |
| Automation | `.github/workflows/` | Daily ingestion, and tests on every code push |

## Engineering details

- **Idempotent loads:** primary keys and upserts, so reruns don't create duplicates. Saved forecasts are never overwritten.
- **Data quality:** missing hours are added as rows and every reading is flagged `valid`, `missing` or `outlier`. A window function finds stuck sensors, such as one that reported exactly 102 for 21 hours.
- **Time zones:** everything is stored in UTC. Sensor hours in India start at half past in UTC, so each one is matched to the forecast in the middle of that hour.
- **No data leakage:** each day's pick only uses the 30 days before it, and a test checks this.
- **Late data:** the daily job reloads the last 30 days to pick up readings that arrive late.
- **Tests:** 17 pytest tests cover the strategies, SQL logic and ingestion.

## Results

Average PM2.5 (µg/m³) for a one-hour run, December 2025 to December 2026:

| City | 6 am | Usual cleanest hour | Best possible |
|---|---|---|---|
| Bengaluru | 37.2 | 30.3 | 25.3 |
| Delhi | 96.0 | 60.1 | 43.4 |
| Mumbai | 29.8 | 28.4 | 22.3 |

The usual cleanest hour is the one with the lowest median over the previous 30 days. Best possible is only known afterwards.

In Bengaluru the drop was 32% in winter, 28% in October-November, 7% in summer and 5% in the monsoon. In Mumbai it only beat 6 am on 47% of days, so I wouldn't change my routine there.

I also tried 14 and 60 days of history. Overall there was no clear winner, but 60 days did worse in October-November (43.8 against 34.9 in Bengaluru), so I kept 30.

The forecast comparison will be added once there are 14 days with both a forecast and readings.

## Run it

You need Python 3.11+ and a free [OpenAQ](https://openaq.org) API key.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your key
python src/ingest.py --days 365
streamlit run dashboard/app.py
```

Tests: `pytest`

## Limitations

- Three stations per city, and two of Mumbai's are in the northern suburbs.
- Readings have gaps. January 2026 and late December 2026 are the worst.
- One year of data, PM2.5 only, and not health advice.

Data: [OpenAQ](https://openaq.org) (mostly CPCB stations) and [Open-Meteo](https://open-meteo.com) (CAMS).
