# Best time to run

Is 6 am really the best time to run in Bengaluru? I compared a year of PM2.5 sensor data to find out, with Delhi and Mumbai for comparison.

Short answer: not in winter. Running at the usual cleanest hour (mostly 2-4 pm) had 32% less PM2.5 than 6 am. In the monsoon it made almost no difference.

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

Still open: does checking the forecast beat the usual cleanest hour? I'm saving a forecast every day and will compare once there are 14 days with readings.

## How it works

1. `src/ingest.py` gets forecasts from Open-Meteo and sensor readings from OpenAQ, and saves them as Parquet files.
2. DuckDB loads the files, flags bad readings and matches forecasts to readings.
3. `src/analysis/strategies.py` compares the different ways of picking an hour.
4. Streamlit shows the results.

GitHub Actions runs step 1 every day.

A few things that needed care:

- India is 5:30 ahead of UTC, so sensor hours start at half past in UTC. Each one is matched to the forecast in the middle of that hour.
- Some sensors get stuck. One in Delhi reported exactly 102 for 21 hours. Any value repeated for 6 hours or more is flagged and left out.
- Missing hours are kept and shown on the dashboard.
- Each day's pick only uses data from earlier days.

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
