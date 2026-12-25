import argparse
import os

from dotenv import load_dotenv

from collect.open_meteo import collect_forecasts
from collect.openaq import collect_readings
from db.load import load_all


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=7, help="days of sensor readings to fetch")
    args = parser.parse_args()

    load_dotenv()
    key = os.getenv("OPENAQ_API_KEY")
    if not key:
        raise SystemExit("OPENAQ_API_KEY is not set")

    collect_forecasts()
    collect_readings(key, args.days)
    print("Database")
    load_all()


if __name__ == "__main__":
    main()
