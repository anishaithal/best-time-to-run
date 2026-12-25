CREATE OR REPLACE VIEW city_hourly AS
SELECT
    city,
    timestamp_utc,
    CAST(local_time AS DATE) AS local_date,
    hour(local_time) AS local_hour,
    stations_valid,
    CASE WHEN stations_valid >= 2 THEN median_pm25 END AS pm25
FROM (
    SELECT
        city,
        timestamp_utc,
        timestamp_utc AT TIME ZONE 'UTC' AT TIME ZONE 'Asia/Kolkata' AS local_time,
        count(*) FILTER (WHERE quality_flag = 'valid') AS stations_valid,
        median(pm25) FILTER (WHERE quality_flag = 'valid') AS median_pm25
    FROM readings
    GROUP BY city, timestamp_utc
);

-- one-hour runs starting 5 am to 9 pm
CREATE OR REPLACE VIEW running_hours AS
SELECT * FROM city_hourly
WHERE local_hour BETWEEN 5 AND 21;

-- sensor hours are averages, so compare with the forecast at the middle of the hour
CREATE OR REPLACE VIEW forecast_vs_actual AS
SELECT
    f.city,
    f.issued_at_utc,
    f.hour_start_utc,
    CAST(f.local_time AS DATE) AS local_date,
    hour(f.local_time) AS local_hour,
    CAST(f.local_time AS DATE) - CAST(f.issued_local AS DATE) AS days_ahead,
    f.pm25 AS forecast_pm25,
    c.pm25 AS actual_pm25,
    CASE
        WHEN c.pm25 IS NOT NULL THEN 'matched'
        WHEN f.hour_start_utc > (SELECT max(timestamp_utc) FROM readings) THEN 'pending'
        ELSE 'missing'
    END AS match_status
FROM (
    SELECT
        *,
        target_timestamp_utc - INTERVAL 30 MINUTE AS hour_start_utc,
        (target_timestamp_utc - INTERVAL 30 MINUTE) AT TIME ZONE 'UTC' AT TIME ZONE 'Asia/Kolkata' AS local_time,
        issued_at_utc AT TIME ZONE 'UTC' AT TIME ZONE 'Asia/Kolkata' AS issued_local
    FROM forecasts
) f
LEFT JOIN city_hourly c
    ON c.city = f.city AND c.timestamp_utc = f.hour_start_utc;
