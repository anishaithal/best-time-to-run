# Best time to run

When is the air cleanest for a one-hour run in Bengaluru, and is checking the forecast worth it? Delhi and Mumbai are included for comparison.

**In a Bengaluru winter, running at the usual cleanest hour (2-4 pm) instead of 6 am cut average PM2.5 by 32%.** Over the whole year the cut was 19%, compared with 37% in Delhi and 5% in Mumbai.

## Results

Average PM2.5 (µg/m³) during a one-hour run, using sensor readings from December 2025 to December 2026:

| City | Days | Always 6 am | Usual cleanest hour | Best possible | Change from 6 am |
|---|---|---|---|---|---|
| Bengaluru | 279 | 37.2 | 30.3 | 25.3 | -19% |
| Delhi | 296 | 96.0 | 60.1 | 43.4 | -37% |
| Mumbai | 298 | 29.8 | 28.4 | 22.3 | -5% |

- **Season matters in Bengaluru.** See the table below. From March to September, 5 am is usually cleanest and 6 am is nearly as good.
- **Delhi changes more.** There the cut was 37% in winter and about 50% in summer and post-monsoon. In the monsoon the rule was 5% worse than 6 am.
- **It doesn't win every day.** The usual cleanest hour beat 6 am on 70% of days in Bengaluru, 68% in Delhi and 47% in Mumbai.
- **Cleanest doesn't mean clean.** On 45 of 72 Delhi winter days, every hour from 5 am to 9 pm was above 60 µg/m³, India's 24-hour limit.

Bengaluru by season:

| Season | Days | Always 6 am | Usual cleanest hour | Change from 6 am |
|---|---|---|---|---|
| Winter (Dec-Feb) | 61 | 52.5 | 35.7 | -32% |
| Summer (Mar-May) | 75 | 44.0 | 41.1 | -7% |
| Monsoon (Jun-Sep) | 96 | 16.9 | 16.1 | -5% |
| Post-monsoon (Oct-Nov) | 47 | 48.3 | 34.9 | -28% |

### Does the history length matter?

The usual cleanest hour uses the previous 30 days. Here is its average PM2.5 with other lengths, on the same days for each city:

| City | Days | 14 days | 30 days | 60 days |
|---|---|---|---|---|
| Bengaluru | 267 | 30.9 | 30.3 | 31.6 |
| Delhi | 284 | 60.3 | 60.5 | 60.6 |
| Mumbai | 288 | 27.6 | 27.5 | 27.8 |

The differences are too small to pick a clear winner, so it stays at 30. In the post-monsoon months, 60 days did worse than 30 in all three cities (43.8 against 34.9 in Bengaluru), probably because it reacts too slowly when the season changes.

The forecast test is still collecting data. Results appear on the dashboard after 14 days.

## How it works

```
Open-Meteo forecasts --+
                       +--> daily job --> Parquet files --> DuckDB --> Streamlit dashboard
OpenAQ sensor data ----+
```

Each strategy picks one hour between 5 am and 9 pm, and is scored with the real sensor reading for that hour:

| Strategy | How it picks |
|---|---|
| Always 6 am | Fixed |
| Usual cleanest hour | Lowest median PM2.5 over the previous 30 days |
| Forecast's pick | Lowest hour in the forecast saved the day before |
| Best possible | Lowest reading that day, known only afterwards |

### Design choices

- **No duplicates on reruns.** Tables have primary keys. Sensor readings are updated when late data arrives, but a saved forecast is never changed.
- **No future data.** The usual cleanest hour only uses days before the one being scored.
- **Bad data stays visible.** Each reading is flagged `valid`, `missing` or `outlier`. Outliers are values of 0 or less, above 1500, or unchanged for 6+ hours.
- **City values** are the median of three stations, and need at least two valid ones.
- **Half-hour offset.** India is UTC+5:30, so sensor hours start at :30 UTC. Each is matched with the forecast at its midpoint.

## Run it

Needs Python 3.11+ and a free [OpenAQ](https://openaq.org) API key.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your key
python src/ingest.py --days 365
streamlit run dashboard/app.py
```

Run the tests with `pytest`.

A GitHub Actions job runs `src/ingest.py` every evening and commits the new Parquet files. It needs the key as a repository secret named `OPENAQ_API_KEY`.

## Limitations

- Three stations can't represent a whole city. Two of Mumbai's three are in the northern suburbs.
- Stations have readings for 76-89% of hours. January 2026 has the largest gap.
- The results cover one year, so seasonal differences could change in other years.
- This compares pollution levels and isn't health advice.

## Data

Sensor readings come from [OpenAQ](https://openaq.org), originally published by CPCB and state pollution control boards. Forecasts come from [Open-Meteo](https://open-meteo.com), based on CAMS data.
