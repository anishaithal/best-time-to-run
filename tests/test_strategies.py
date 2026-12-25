from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import pytest

from analysis.charts import comparison_chart
from analysis.strategies import compare_strategies, usual_cleanest_hour

START = date(2026, 1, 1)
LAST = START + timedelta(days=9)


def run(func, *args):
    try:
        return func(*args)
    except NotImplementedError:
        pytest.skip(f"{func.__name__} not written yet")


def make_hours():
    rows = []
    for i in range(10):
        for hour in range(5, 22):
            pm25 = {6: 100.0, 16: 20.0}.get(hour, 50.0)
            rows.append(("Delhi", START + timedelta(days=i), hour, pm25))
    df = pd.DataFrame(rows, columns=["city", "local_date", "local_hour", "pm25"])
    df["local_date"] = pd.to_datetime(df["local_date"])
    # the last day breaks the pattern: 5 pm is cleanest, 4 pm is bad
    set_value(df, LAST, 17, 10.0)
    set_value(df, LAST, 16, 80.0)
    return df


def set_value(df, day, hour, value):
    match = (df["local_date"] == pd.Timestamp(day)) & (df["local_hour"] == hour)
    df.loc[match, "pm25"] = value


def make_forecasts():
    df = make_hours()[["city", "local_date", "local_hour"]].copy()
    df = df[df["local_date"] == pd.Timestamp(LAST)]
    df["forecast_pm25"] = 60.0
    df.loc[df["local_hour"] == 18, "forecast_pm25"] = 5.0
    return df


def pick(results, strategy, day=LAST):
    match = (results["strategy"] == strategy) & (
        pd.to_datetime(results["local_date"]) == pd.Timestamp(day)
    )
    rows = results[match]
    assert len(rows) == 1
    return int(rows["local_hour"].iloc[0]), float(rows["pm25"].iloc[0])


def test_usual_cleanest_hour():
    assert run(usual_cleanest_hour, make_hours()) == 16


def test_habit_is_6am():
    results = run(compare_strategies, make_hours(), make_forecasts())
    assert pick(results, "habit") == (6, 100.0)


def test_city_rule_only_uses_earlier_days():
    results = run(compare_strategies, make_hours(), make_forecasts())
    assert pick(results, "city_rule") == (16, 80.0)


def test_forecast_is_scored_with_the_real_reading():
    results = run(compare_strategies, make_hours(), make_forecasts())
    assert pick(results, "forecast") == (18, 50.0)


def test_best_possible():
    results = run(compare_strategies, make_hours(), make_forecasts())
    assert pick(results, "best_possible") == (17, 10.0)


def test_days_without_enough_history_are_skipped():
    results = run(compare_strategies, make_hours(), make_forecasts())
    first = pd.to_datetime(results["local_date"]).min()
    assert first == pd.Timestamp(START + timedelta(days=7))


def test_works_without_forecasts():
    results = run(compare_strategies, make_hours(), make_forecasts().iloc[0:0])
    assert set(results["strategy"]) == {"habit", "city_rule", "best_possible"}


def test_day_is_skipped_when_6am_is_missing():
    hours = make_hours()
    set_value(hours, LAST, 6, None)
    results = run(compare_strategies, hours, make_forecasts())
    assert pd.Timestamp(LAST) not in set(pd.to_datetime(results["local_date"]))
    assert results["pm25"].notna().all()


def test_day_is_skipped_when_too_few_readings():
    hours = make_hours()
    for hour in range(8, 12):
        set_value(hours, LAST, hour, None)
    results = run(compare_strategies, hours, make_forecasts())
    assert pd.Timestamp(LAST) not in set(pd.to_datetime(results["local_date"]))


def test_comparison_chart():
    results = pd.DataFrame({
        "local_date": [pd.Timestamp(START)] * 3,
        "strategy": ["habit", "city_rule", "best_possible"],
        "local_hour": [6, 16, 17],
        "pm25": [100.0, 40.0, 30.0],
    })
    fig = run(comparison_chart, results)
    assert isinstance(fig, go.Figure)
    assert len(fig.data) > 0
