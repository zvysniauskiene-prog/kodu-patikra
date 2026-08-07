from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CACHE_DIR = DATA_DIR / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

STATUS_PRIORITY = {
    "DUAL USE LV": 100,
    "DUAL USE LT": 80,
    "MANUFACTURERS": 60,
    "7KP": 50,
    "TECHNICAL REVIEW": 40,
    "NON DUAL": 0,
}
