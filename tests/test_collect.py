import pandas as pd

from collect import open_meteo, openaq


def readings(values):
    return pd.DataFrame({
        "city": "Delhi",
        "station_id": 17,
        "timestamp_utc": pd.to_datetime(["2026-01-31 22:30", "2026-01-31 23:30", "2026-02-01 00:30"]),
        "pm25": values,
    })


def test_saving_twice_updates_instead_of_duplicating(tmp_path, monkeypatch):
    monkeypatch.setattr(openaq, "RAW_DIR", tmp_path)
    openaq.save_readings(readings([1.0, 2.0, 3.0]))
    openaq.save_readings(readings([1.0, 9.0, 3.0]))
    files = sorted((tmp_path / "readings").iterdir())
    assert [f.name for f in files] == ["2026-01.parquet", "2026-02.parquet"]
    assert pd.read_parquet(files[0])["pm25"].tolist() == [1.0, 9.0]


def test_first_forecast_of_the_day_is_kept(tmp_path, monkeypatch):
    value = 10.0

    def fake_forecast(lat, lon):
        times = pd.date_range(pd.Timestamp.now("UTC").floor("D").tz_localize(None), periods=96, freq="h")
        return {"time": times.strftime("%Y-%m-%dT%H:%M").tolist(), "pm2_5": [value] * 96}

    monkeypatch.setattr(open_meteo, "RAW_DIR", tmp_path)
    monkeypatch.setattr(open_meteo, "get_forecast", fake_forecast)
    open_meteo.collect_forecasts()
    value = 99.0
    open_meteo.collect_forecasts()

    df = pd.concat(pd.read_parquet(f) for f in (tmp_path / "forecasts").iterdir())
    assert df["issued_at_utc"].nunique() == 1
    assert (df["pm25"] == 10.0).all()
    assert (df["target_timestamp_utc"] > df["issued_at_utc"]).all()
