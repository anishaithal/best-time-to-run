import pandas as pd

HABIT_HOUR = 6
HISTORY_DAYS = 30
MIN_HISTORY_DAYS = 7
MIN_READINGS = 14


def usual_cleanest_hour(history: pd.DataFrame) -> int:
    hourly_medians = history.groupby("local_hour")["pm25"].median()
    return int(hourly_medians.idxmin())


def compare_strategies(hours: pd.DataFrame, forecasts: pd.DataFrame) -> pd.DataFrame:
    hours = hours.dropna(subset=["pm25"])
    rows = []

    for day, today in hours.groupby("local_date"):
        start = day - pd.Timedelta(days=HISTORY_DAYS)
        history = hours[(hours["local_date"] >= start) & (hours["local_date"] < day)]
        if len(today) < MIN_READINGS or history["local_date"].nunique() < MIN_HISTORY_DAYS:
            continue

        readings = today.set_index("local_hour")["pm25"]
        picks = {
            "habit": HABIT_HOUR,
            "city_rule": usual_cleanest_hour(history),
            "best_possible": int(readings.idxmin()),
        }
        forecast = forecasts[forecasts["local_date"] == day].dropna(subset=["forecast_pm25"])
        if not forecast.empty:
            picks["forecast"] = int(forecast.loc[forecast["forecast_pm25"].idxmin(), "local_hour"])

        # skip the whole day if any pick has no reading, so every strategy is scored on the same days
        if not all(hour in readings.index for hour in picks.values()):
            continue
        for strategy, hour in picks.items():
            rows.append((day, strategy, hour, readings[hour]))

    return pd.DataFrame(rows, columns=["local_date", "strategy", "local_hour", "pm25"])
