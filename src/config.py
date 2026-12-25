from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "air_quality.duckdb"
TIMEZONE = "Asia/Kolkata"

CITIES = {
    "Bengaluru": (12.9716, 77.5946),
    "Delhi": (28.6139, 77.2090),
    "Mumbai": (19.0760, 72.8777),
}

STATIONS = [
    {"city": "Bengaluru", "station_id": 6973, "sensor_id": 12235267, "name": "Jayanagar 5th Block"},
    {"city": "Bengaluru", "station_id": 6984, "sensor_id": 12235249, "name": "Hebbal"},
    {"city": "Bengaluru", "station_id": 6975, "sensor_id": 12235285, "name": "Silk Board"},
    {"city": "Delhi", "station_id": 17, "sensor_id": 12234787, "name": "R K Puram"},
    {"city": "Delhi", "station_id": 50, "sensor_id": 12234796, "name": "Punjabi Bagh"},
    {"city": "Delhi", "station_id": 5610, "sensor_id": 12234690, "name": "North Campus"},
    {"city": "Mumbai", "station_id": 11606, "sensor_id": 12236418, "name": "Borivali East"},
    {"city": "Mumbai", "station_id": 11611, "sensor_id": 12236426, "name": "Malad West"},
    {"city": "Mumbai", "station_id": 6959, "sensor_id": 12236435, "name": "Worli"},
]
