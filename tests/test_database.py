import duckdb
import pytest

from db.load import SQL_DIR


def hour(i):
    return f"2026-01-01 {i:02d}:30:00"


def add_readings(con, station, readings):
    con.executemany(
        """
        INSERT INTO readings (city, station_id, timestamp_utc, pm25) VALUES ('Delhi', ?, ?, ?)
        ON CONFLICT DO UPDATE SET pm25 = excluded.pm25
        """,
        [(station, hour(i), value) for i, value in readings],
    )


def refresh(con):
    con.execute((SQL_DIR / "quality.sql").read_text())
    con.execute((SQL_DIR / "views.sql").read_text())


def flags(con, station):
    rows = con.execute(
        "SELECT quality_flag FROM readings WHERE station_id = ? ORDER BY timestamp_utc", [station]
    ).fetchall()
    return [r[0] for r in rows]


@pytest.fixture
def con():
    con = duckdb.connect()
    con.execute((SQL_DIR / "schema.sql").read_text())
    con.execute("INSERT INTO stations VALUES (1, 'Delhi', 'A'), (2, 'Delhi', 'B'), (3, 'Delhi', 'C')")
    yield con
    con.close()


def test_bad_values_are_flagged_not_dropped(con):
    add_readings(con, 1, enumerate([10, -5, 0, 2000, 20]))
    refresh(con)
    assert flags(con, 1) == ["valid", "outlier", "outlier", "outlier", "valid"]


def test_stuck_sensor_needs_six_equal_hours(con):
    add_readings(con, 1, enumerate([30] * 5 + [40, 41]))
    add_readings(con, 2, enumerate([7] * 6 + [40]))
    refresh(con)
    assert flags(con, 1) == ["valid"] * 7
    assert flags(con, 2) == ["outlier"] * 6 + ["valid"]


def test_gap_becomes_missing_and_late_data_fills_it(con):
    add_readings(con, 1, [(0, 10), (2, 12)])
    refresh(con)
    assert flags(con, 1) == ["valid", "missing", "valid"]
    add_readings(con, 1, [(1, 11)])
    refresh(con)
    assert flags(con, 1) == ["valid", "valid", "valid"]


def test_city_value_needs_two_valid_stations(con):
    add_readings(con, 1, [(0, 10), (1, 10)])
    add_readings(con, 2, [(0, 30), (1, -1)])
    add_readings(con, 3, [(0, 80)])
    refresh(con)
    rows = con.execute("SELECT pm25 FROM city_hourly ORDER BY timestamp_utc").fetchall()
    assert rows == [(30.0,), (None,)]


def test_forecast_matches_the_sensor_hour_around_it(con):
    for station in (1, 2):
        add_readings(con, station, [(0, 50), (1, 70)])
    con.execute("""
        INSERT INTO forecasts VALUES
            ('Delhi', '2025-12-31 14:00', '2026-01-01 01:00', 40),
            ('Delhi', '2025-12-31 14:00', '2026-01-01 09:00', 40)
    """)
    refresh(con)
    rows = con.execute(
        "SELECT local_hour, actual_pm25, days_ahead, match_status FROM forecast_vs_actual ORDER BY hour_start_utc"
    ).fetchall()
    assert rows == [(6, 50.0, 1, "matched"), (14, None, 1, "pending")]
