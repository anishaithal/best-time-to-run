CREATE TABLE IF NOT EXISTS stations (
    station_id INTEGER PRIMARY KEY,
    city VARCHAR NOT NULL,
    name VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS readings (
    city VARCHAR,
    station_id INTEGER,
    timestamp_utc TIMESTAMP,
    pm25 DOUBLE,
    quality_flag VARCHAR,
    PRIMARY KEY (city, station_id, timestamp_utc)
);

ALTER TABLE readings ADD COLUMN IF NOT EXISTS quality_flag VARCHAR;

CREATE TABLE IF NOT EXISTS forecasts (
    city VARCHAR,
    issued_at_utc TIMESTAMP,
    target_timestamp_utc TIMESTAMP,
    pm25 DOUBLE,
    PRIMARY KEY (city, issued_at_utc, target_timestamp_utc)
);
