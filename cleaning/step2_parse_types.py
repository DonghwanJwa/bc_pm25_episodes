"""Step 2 - Parse data types (maps to Task 7: Data type and format parsing).

Parses DATE_PST to a timestamp, casts RAW_VALUE/ROUNDED_VALUE to numbers, and
turns the missing tokens (notably the literal "NA") into real nulls so later
steps can measure and handle gaps correctly.
Standalone:  python3 step2_parse_types.py PM25
"""
import json
import sys

import pandas as pd

from config import MISSING_TOKENS, DATE_FORMAT
from common import load_inter, save_inter

NUM_COLS = ["RAW_VALUE", "ROUNDED_VALUE"]
TEXT_COLS = ["STATION_NAME", "EMS_ID", "REGION"]


def run(df):
    df = df.copy()

    for col in TEXT_COLS:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    parsed_dt = pd.to_datetime(df["DATE_PST"].str.strip(), format=DATE_FORMAT, errors="coerce")
    unparseable_dates = int(parsed_dt.isna().sum())
    df["DATE_PST"] = parsed_dt

    miss_upper = {t.upper() for t in MISSING_TOKENS}
    null_after_parse = {}
    for col in NUM_COLS:
        s = df[col].astype(str).str.strip()
        s = s.mask(s.str.upper().isin(miss_upper))      # missing tokens -> NaN
        numeric = pd.to_numeric(s, errors="coerce")      # anything else non-numeric -> NaN
        null_after_parse[col] = int(numeric.isna().sum())
        df[col] = numeric

    result = {
        "step": "2_parse_types",
        "rows": int(len(df)),
        "unparseable_dates": unparseable_dates,
        "null_after_parse": null_after_parse,
    }
    return df, result


if __name__ == "__main__":
    param = sys.argv[1] if len(sys.argv) > 1 else "PM25"
    df, result = run(load_inter(param, "01_loaded"))
    save_inter(df, param, "02_parsed")
    print(json.dumps(result, indent=2))
