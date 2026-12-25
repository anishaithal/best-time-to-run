import os
from datetime import datetime, timedelta, timezone

import requests
from dotenv import load_dotenv

from collect.open_meteo import get_forecast
from collect.openaq import openaq_get
from config import CITIES

PM25 = 2
DAYS = 30
MAX_STATIONS = 10
MIN_COVERAGE = 0.75


def check_forecasts():
    print("OPEN-METEO FORECASTS")
    for city, (lat, lon) in CITIES.items():
        local = get_forecast(lat, lon, "Asia/Kolkata")
        utc = get_forecast(lat, lon, "UTC")
        values = local["pm2_5"]
        filled = sum(v is not None for v in values)
        print(f"\n{city}: {filled}/{len(values)} hours have a forecast")
        print("  IST:", list(zip(local["time"][5:9], values[5:9])))
        print("  UTC:", list(zip(utc["time"][:4], utc["pm2_5"][:4])))


def find_stations(city, key):
    lat, lon = CITIES[city]
    params = {
        "coordinates": f"{lat},{lon}",
        "radius": 25000,
        "parameters_id": PM25,
        "limit": 1000,
    }
    cutoff = datetime.now(timezone.utc) - timedelta(days=3)
    stations = []
    for loc in openaq_get("locations", key, params):
        last = loc.get("datetimeLast")
        if not last:
            continue
        if datetime.fromisoformat(last["utc"].replace("Z", "+00:00")) < cutoff:
            continue
        for sensor in loc["sensors"]:
            if sensor["parameter"]["id"] == PM25:
                stations.append({
                    "id": loc["id"],
                    "name": loc["name"],
                    "sensor_id": sensor["id"],
                    "provider": loc["provider"]["name"],
                    "official": loc["isMonitor"],
                    "since": loc["datetimeFirst"]["utc"][:10],
                })
    stations.sort(key=lambda s: (not s["official"], s["since"]))
    return stations


def check_station(station, key):
    end = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    start = end - timedelta(days=DAYS)
    params = {
        "datetime_from": start.isoformat(),
        "datetime_to": end.isoformat(),
        "limit": 1000,
    }
    rows = openaq_get(f"sensors/{station['sensor_id']}/hours", key, params)
    good = [r for r in rows if r["value"] is not None and 0 <= r["value"] <= 1500]
    hours = {r["period"]["datetimeFrom"]["utc"] for r in good}
    station["coverage"] = len(hours) / (DAYS * 24)
    station["bad"] = len(rows) - len(good)
    station["minutes"] = sorted({h[14:16] for h in hours})
    station["latest"] = max(hours, default="-")
    station["sample"] = [
        (r["period"]["datetimeFrom"]["local"], r["value"]) for r in rows[-3:]
    ]
    return station


def check_sensors(key):
    print(f"\n\nOPENAQ SENSORS (last {DAYS} days)")
    for city in CITIES:
        stations = find_stations(city, key)
        print(f"\n{city}: {len(stations)} active PM2.5 sensors")
        checked = []
        for s in stations[:MAX_STATIONS]:
            try:
                checked.append(check_station(s, key))
            except requests.RequestException as e:
                print(f"  could not check {s['name']}: {e}")
        checked.sort(key=lambda s: s["coverage"], reverse=True)
        for s in checked:
            print(
                f"  {s['coverage']:>4.0%}  bad={s['bad']:<3} id={s['id']:<8}"
                f" since={s['since']} min={s['minutes']} last={s['latest']}"
                f"  {s['name']} ({s['provider']})"
            )
        if checked:
            print("  sample:", checked[0]["sample"])
        usable = sum(s["coverage"] >= MIN_COVERAGE for s in checked)
        print(f"  {'PASS' if usable else 'FAIL'}: {usable} stations above {MIN_COVERAGE:.0%}")


if __name__ == "__main__":
    load_dotenv()
    check_forecasts()
    api_key = os.getenv("OPENAQ_API_KEY")
    if api_key:
        check_sensors(api_key)
    else:
        print("\nOPENAQ_API_KEY is empty, skipping sensors. Add it to .env")
