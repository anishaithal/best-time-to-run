from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pandas as pd
import requests

from config import CITIES, RAW_DIR, TIMEZONE

URL = "https://air-quality-api.open-meteo.com/v1/air-quality"


def get_forecast(lat, lon, tz="UTC"):
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "pm2_5",
        "forecast_days": 4,
        "timezone": tz,
    }
    r = requests.get(URL, params=params, timeout=30)
    r.raise_for_status()
    return r.json()["hourly"]


def collect_forecasts():
    now = datetime.now(timezone.utc)
    day = now.astimezone(ZoneInfo(TIMEZONE)).date()
    path = RAW_DIR / "forecasts" / f"{day}.parquet"
    if path.exists():
        print(f"Forecast for {day} already saved, keeping the original")
        return

    issued_at = pd.Timestamp(now).tz_localize(None).floor("s")
    frames = []
    for city, (lat, lon) in CITIES.items():
        hourly = get_forecast(lat, lon)
        df = pd.DataFrame({
            "city": city,
            "issued_at_utc": issued_at,
            "target_timestamp_utc": pd.to_datetime(hourly["time"]),
            "pm25": pd.Series(hourly["pm2_5"], dtype="float64"),
        })
        # hours that already passed aren't a forecast
        df = df[df["target_timestamp_utc"] > issued_at]
        frames.append(df)
        print(f"  {city:<10} {len(df)} forecast hours")

    path.parent.mkdir(parents=True, exist_ok=True)
    pd.concat(frames).to_parquet(path, index=False)
    print(f"Saved forecast for {day}")
