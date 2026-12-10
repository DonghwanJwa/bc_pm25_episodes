"""Shared specification for the pandas vs PySpark experiment.

Both engines read this file, so they run EXACTLY the same workload: same raw
files, same columns, same cleaning rules, same thresholds. That is what makes
the result comparison fair - only the engine changes.

The workload (one PM2.5 episode pipeline):
    raw hourly PM2.5  ->  parse + clean  ->  24-hour mean per station  ->
    flag episode days (24h mean above the national level)

The benchmark runs this on growing input sizes (1, 3, 5, 10 years) to see how
each engine scales in time and memory.
"""
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent   # PM25_Episodes/


def data_dir():
    """Locate data/AnnualSummary (same logic as the cleaning pipeline)."""
    env = os.environ.get("BC_AIR_DATA")
    if env:
        return Path(env).expanduser().resolve()
    for base in [PROJECT_ROOT, *HERE.parents]:
        c = base / "data" / "AnnualSummary"
        if c.exists():
            return c.resolve()
    return PROJECT_ROOT / "data" / "AnnualSummary"


# The 10-year window both weather and PM2.5 share. Larger input sizes simply add
# earlier years, so size 1 = 2024, size 10 = 2015..2024.
FULL_WINDOW = list(range(2015, 2025))          # 2015..2024
SIZES = [1, 3, 5, 10]                          # years of input for the benchmark

PARAM = "PM25"
KEEP_COLS = ["DATE_PST", "STATION_NAME", "EMS_ID", "RAW_VALUE", "ROUNDED_VALUE", "REGION"]
MISSING_TOKENS = {"", "NA", "NAN", "NULL", "N/A"}
DATE_FORMAT = "%Y-%m-%d %H:%M"

DUP_KEY = ["EMS_ID", "DATE_PST"]               # one reading per station-hour
VALUE_COL = "ROUNDED_VALUE"                    # the reported value used downstream
DAILY_MIN_VALID_HOURS = 18                     # 75% of 24
NATIONAL_THRESHOLD = 27                        # ug/m3, Canada 24-hour PM2.5 reference

OUT_DIR = HERE / "output"                      # engine results (git-ignored)
RESULTS_DIR = HERE / "results"                 # benchmark reports (kept)


def years_for_size(size):
    """The most recent `size` years from the shared window."""
    return FULL_WINDOW[-size:]


def input_files(years):
    d = data_dir()
    return [d / str(y) / f"{PARAM}.csv" for y in years]
