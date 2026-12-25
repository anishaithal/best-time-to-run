import duckdb

from config import DB_PATH

SEASONS = {
    "Winter (Dec-Feb)": [12, 1, 2],
    "Summer (Mar-May)": [3, 4, 5],
    "Monsoon (Jun-Sep)": [6, 7, 8, 9],
    "Post-monsoon (Oct-Nov)": [10, 11],
}


def query(sql, params=None):
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        return con.execute(sql, params or []).df()


def running_hours(city):
    return query(
        """
        SELECT city, local_date, local_hour, pm25
        FROM running_hours
        WHERE city = ?
        ORDER BY local_date, local_hour
        """,
        [city],
    )


def day_ahead_forecasts(city):
    return query(
        """
        SELECT city, local_date, local_hour, forecast_pm25
        FROM forecast_vs_actual
        WHERE city = ? AND days_ahead = 1 AND local_hour BETWEEN 5 AND 21
        ORDER BY local_date, local_hour
        """,
        [city],
    )


def next_day_outlook(city):
    df = day_ahead_forecasts(city)
    return df[df["local_date"] == df["local_date"].max()]


def typical_day(city, season):
    return query(
        """
        SELECT local_hour, median(pm25) AS pm25, count(pm25) AS days
        FROM running_hours
        WHERE city = ? AND list_contains(?, month(local_date))
        GROUP BY local_hour
        ORDER BY local_hour
        """,
        [city, SEASONS[season]],
    )


def forecast_status(city):
    df = query(
        """
        SELECT match_status, count(*) AS hours
        FROM forecast_vs_actual
        WHERE city = ?
        GROUP BY match_status
        """,
        [city],
    )
    return dict(zip(df["match_status"], df["hours"]))


def monthly_quality(city):
    return query(
        """
        SELECT
            date_trunc('month', timestamp_utc AT TIME ZONE 'UTC' AT TIME ZONE 'Asia/Kolkata') AS month,
            quality_flag,
            count(*) AS hours
        FROM readings
        WHERE city = ?
        GROUP BY ALL
        ORDER BY month
        """,
        [city],
    )


def station_quality(city):
    return query(
        """
        SELECT
            s.name AS station,
            count(*) FILTER (WHERE quality_flag = 'valid') AS valid,
            count(*) FILTER (WHERE quality_flag = 'missing') AS missing,
            count(*) FILTER (WHERE quality_flag = 'outlier') AS outlier,
            round(100.0 * count(*) FILTER (WHERE quality_flag = 'valid') / count(*), 1) AS valid_pct
        FROM readings r
        JOIN stations s USING (station_id)
        WHERE r.city = ?
        GROUP BY s.name
        ORDER BY s.name
        """,
        [city],
    )


def last_reading():
    return query(
        """
        SELECT max(timestamp_utc) AT TIME ZONE 'UTC' AT TIME ZONE 'Asia/Kolkata' AS t
        FROM readings
        WHERE quality_flag = 'valid'
        """
    )["t"].iloc[0]
