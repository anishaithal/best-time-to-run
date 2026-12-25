INSERT INTO readings (city, station_id, timestamp_utc, pm25)
SELECT s.city, s.station_id, h.timestamp_utc, NULL
FROM stations s
CROSS JOIN (
    SELECT unnest(generate_series(min(timestamp_utc), max(timestamp_utc), INTERVAL 1 HOUR)) AS timestamp_utc
    FROM readings
) h
ON CONFLICT DO NOTHING;

UPDATE readings
SET quality_flag = CASE
    WHEN pm25 IS NULL THEN 'missing'
    WHEN pm25 <= 0 OR pm25 > 1500 THEN 'outlier'
    ELSE 'valid'
END;

-- same value for 6+ hours in a row means a stuck sensor
UPDATE readings
SET quality_flag = 'outlier'
FROM (
    SELECT station_id, timestamp_utc, count(*) OVER (PARTITION BY station_id, pm25, run_start) AS run_length
    FROM (
        SELECT
            station_id,
            timestamp_utc,
            pm25,
            timestamp_utc - INTERVAL 1 HOUR * row_number() OVER (
                PARTITION BY station_id, pm25 ORDER BY timestamp_utc
            ) AS run_start
        FROM readings
        WHERE pm25 IS NOT NULL
    )
) runs
WHERE readings.station_id = runs.station_id
  AND readings.timestamp_utc = runs.timestamp_utc
  AND runs.run_length >= 6;
