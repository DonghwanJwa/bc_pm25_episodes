"""Step 1 - Load and filter (maps to Task 3: Filtering to target years and parameters).

Reads one parameter's CSVs for the target years and keeps the needed columns.
Standalone:  python3 step1_load_filter.py PM25
"""
import json
import sys

from config import YEARS
from common import load_raw, save_inter


def run(param):
    df, per_year = load_raw(param)
    result = {
        "step": "1_load_filter",
        "param": param,
        "window": f"{YEARS[0]}-{YEARS[-1]}",
        "rows_loaded": int(len(df)),
        "rows_per_year": {str(k): int(v) for k, v in per_year.items()},
    }
    return df, result


if __name__ == "__main__":
    param = sys.argv[1] if len(sys.argv) > 1 else "PM25"
    df, result = run(param)
    save_inter(df, param, "01_loaded")
    print(json.dumps(result, indent=2))
