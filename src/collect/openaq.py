import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pandas as pd
import requests

from config import RAW_DIR, STATIONS

URL = "https://api.openaq.org/v3"
PAGE_SIZE = 1000
KEYS = ["city", "station_id", "timestamp_utc"]


def openaq_get(path, key, params=None, tries=6):
    for attempt in range(tries):
        last_try = attempt == tries - 1
        try:
            r = requests.get(
                f"{URL}/{path}",
                headers={"X-API-Key": key},
                params=params,
                timeout=30,
            )
        except (requests.ConnectionError, requests.Timeout):
            if last_try:
                raise
            time.sleep(2 ** attempt)
            continue
        if last_try or (r.status_code != 429 and r.status_code < 500):
            break
        if r.status_code == 429:
            time.sleep(int(r.headers.get("x-ratelimit-reset", 15)) + 1)
        else:
            time.sleep(2 ** attempt)
    r.raise_for_status()
    return r.json()["results"]


def fetch_station(station, start, end, key):
    rows = []
    page = 1
    while True:
        params = {
            "datetime_from": start.isoformat(),
            "datetime_to": end.isoformat(),
            "limit": PAGE_SIZE,
            "page": page,
        }
        batch = openaq_get(f"sensors/{station['sensor_id']}/hours", key, params)
        for r in batch:
            rows.append({
                "city": station["city"],
                "station_id": station["station_id"],
                "timestamp_utc": r["period"]["datetimeFrom"]["utc"],
                "pm25": r["value"],
            })
        if len(batch) < PAGE_SIZE:
            break
        page += 1
    print(f"  {station['city']:<10} {station['name']:<20} {len(rows)} rows")
    return rows


def save_readings(df):
    folder = RAW_DIR / "readings"
    folder.mkdir(parents=True, exist_ok=True)
    for month, new in df.groupby(df["timestamp_utc"].dt.strftime("%Y-%m")):
        path = folder / f"{month}.parquet"
        if path.exists():
            new = pd.concat([pd.read_parquet(path), new])
        new = new.drop_duplicates(KEYS, keep="last").sort_values(KEYS)
        tmp = path.with_suffix(".tmp")
        new.to_parquet(tmp, index=False)
        tmp.replace(path)


def collect_readings(key, days):
    end = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    start = end - timedelta(days=days)
    print(f"Sensor readings, last {days} days")
    with ThreadPoolExecutor(3) as pool:
        results = pool.map(lambda s: fetch_station(s, start, end, key), STATIONS)
        rows = [row for station_rows in results for row in station_rows]
    if not rows:
        raise RuntimeError("OpenAQ returned no readings")
    df = pd.DataFrame(rows)
    df["timestamp_utc"] = pd.to_datetime(df["timestamp_utc"], utc=True).dt.tz_localize(None)
    df["pm25"] = df["pm25"].astype("float64")
    save_readings(df)
