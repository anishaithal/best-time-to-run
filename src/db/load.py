from pathlib import Path

import duckdb

from config import DB_PATH, RAW_DIR, STATIONS

SQL_DIR = Path(__file__).parent


def data_version():
    return max((p.stat().st_mtime for p in RAW_DIR.glob("*/*.parquet")), default=0)


def needs_reload():
    return not DB_PATH.exists() or DB_PATH.stat().st_mtime < data_version()


def load_all():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(DB_PATH)) as con:
        con.execute((SQL_DIR / "schema.sql").read_text())
        con.executemany(
            "INSERT OR REPLACE INTO stations VALUES (?, ?, ?)",
            [(s["station_id"], s["city"], s["name"]) for s in STATIONS],
        )
        if any(RAW_DIR.glob("readings/*.parquet")):
            con.execute(
                """
                INSERT INTO readings (city, station_id, timestamp_utc, pm25)
                SELECT city, station_id, timestamp_utc, pm25
                FROM read_parquet(?)
                ON CONFLICT DO UPDATE SET pm25 = excluded.pm25
                """,
                [str(RAW_DIR / "readings" / "*.parquet")],
            )
        if any(RAW_DIR.glob("forecasts/*.parquet")):
            con.execute(
                """
                INSERT OR IGNORE INTO forecasts
                SELECT city, issued_at_utc, target_timestamp_utc, pm25
                FROM read_parquet(?)
                """,
                [str(RAW_DIR / "forecasts" / "*.parquet")],
            )
        con.execute((SQL_DIR / "quality.sql").read_text())
        con.execute((SQL_DIR / "views.sql").read_text())

        for table in ("stations", "readings", "forecasts"):
            count = con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
            print(f"  {table:<10} {count} rows")
        flags = con.execute(
            "SELECT quality_flag, count(*) FROM readings GROUP BY 1 ORDER BY 2 DESC"
        ).fetchall()
        print("  flags     ", ", ".join(f"{flag} {n}" for flag, n in flags))
