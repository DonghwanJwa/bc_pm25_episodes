"""Shared configuration for the BC air-quality cleaning pipeline.

Everything that decides "what gets cleaned and how" lives here, so a run is
fully reproducible from this file plus the raw data.
"""
import os
from pathlib import Path

# Folder layout. cleaning/ lives inside the VS Code project root (PM25_Episodes).
CLEANING_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CLEANING_DIR.parent

def _resolve_data_dir():
    """Find the raw dataset (data/AnnualSummary), which lives OUTSIDE the repo.

    Order: the BC_AIR_DATA environment variable, then data/AnnualSummary inside
    the project, then in any ancestor folder (handles the data sitting next to
    the project). Set BC_AIR_DATA to override on another machine.
    """
    env = os.environ.get("BC_AIR_DATA")
    if env:
        return Path(env).expanduser().resolve()
    candidates = [PROJECT_ROOT / "data" / "AnnualSummary"]
    candidates += [anc / "data" / "AnnualSummary" for anc in CLEANING_DIR.parents]
    for c in candidates:
        if c.exists():
            return c.resolve()
    return candidates[0]  # not found; keeps a clear path in the error message

DATA_DIR = _resolve_data_dir()

# Core analysis window. Weather files end at 2024, so 2015-2024 is the window
# where PM2.5 and all weather parameters are available together.
YEARS = list(range(2015, 2025))  # 2015..2024 inclusive

# Columns kept from the 14-column station-hour schema.
KEEP_COLS = ["DATE_PST", "STATION_NAME", "EMS_ID", "RAW_VALUE", "ROUNDED_VALUE", "REGION"]

# Parameters to clean. allow_negative=False means a negative reading is
# physically impossible and is marked invalid; temperature can be negative.
PARAMS = {
    "PM25":      {"allow_negative": False},
    "TEMP_MEAN": {"allow_negative": True},
    "WSPD_SCLR": {"allow_negative": False},
    "HUMIDITY":  {"allow_negative": False},
}

# Strings that mean "no measurement" in the raw files.
MISSING_TOKENS = {"", "NA", "NAN", "NULL", "N/A"}

# Timestamp format used in DATE_PST (Pacific Standard Time, no daylight saving).
DATE_FORMAT = "%Y-%m-%d %H:%M"

# Duplicate key: one record per station-hour.
DUP_KEY = ["EMS_ID", "DATE_PST"]

# Join (Task 8): attach weather to PM2.5 on the station-hour key.
JOIN_KEY = ["EMS_ID", "DATE_PST"]
JOIN_VALUE = "ROUNDED_VALUE"           # the reported value used for analysis
TARGET = "PM25"                        # left side of the join
WEATHER_JOIN = {                       # weather parameter -> output column name
    "TEMP_MEAN": "temp_c",
    "WSPD_SCLR": "wspd_ms",
    "HUMIDITY":  "rh_pct",
}

# 24-hour mean (Task 9). A day is the calendar date of DATE_PST (hour-ending PST).
# A daily mean is kept only when enough hours in that station-day are valid.
DAILY_MIN_VALID_HOURS = 18     # 75% of 24, the usual PM2.5 completeness rule
NATIONAL_THRESHOLD = 27        # ug/m3, Canada 24-hour PM2.5 reference (used in Task 11)

# Station-specific percentile detection (Task 12). A station's own 95th
# percentile is the relative episode threshold. A percentile is only computed
# for a station with enough history, so the estimate is stable.
PERCENTILE = 95                # relative threshold, per station
MIN_HISTORY_DAYS = 365         # min valid station-days to compute a daily P95
MIN_HISTORY_HOURS = 8760       # min valid hours (1 year) to compute an hourly P95

# Output locations (created at run time).
OUT_DIR = CLEANING_DIR / "output"
RESULTS_DIR = CLEANING_DIR / "results"
