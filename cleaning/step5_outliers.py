"""Step 5 - Negative and outlier treatment (maps to Task 6: Outlier and negative value treatment).

For parameters where a negative value is physically impossible (PM2.5, wind
speed, humidity) negatives are marked invalid (set to null). Temperature keeps
its negatives. Real high values are kept, no upper cap, so genuine pollution
episodes survive. This is the final cleaned table.
Standalone:  python3 step5_outliers.py PM25
"""
import json
import sys

import numpy as np

from config import PARAMS
from common import load_inter, save_inter

VALUE_COLS = ["RAW_VALUE", "ROUNDED_VALUE"]


def run(df, allow_negative):
    df = df.copy()
    negatives = int((df["RAW_VALUE"] < 0).sum())

    if not allow_negative:
        for col in VALUE_COLS:
            df.loc[df[col] < 0, col] = np.nan
        df["valid"] = df["RAW_VALUE"].notna()

    has_value = df["RAW_VALUE"].notna().any()
    result = {
        "step": "5_outliers",
        "rows": int(len(df)),
        "allow_negative": allow_negative,
        "negatives_flagged": 0 if allow_negative else negatives,
        "negatives_present": negatives,
        "value_min": float(np.nanmin(df["RAW_VALUE"].to_numpy())) if has_value else None,
        "value_max": float(np.nanmax(df["RAW_VALUE"].to_numpy())) if has_value else None,
        "policy": "mark negatives invalid (unless allowed), keep real high values",
    }
    return df, result


if __name__ == "__main__":
    param = sys.argv[1] if len(sys.argv) > 1 else "PM25"
    df, result = run(load_inter(param, "04_dedup"), PARAMS[param]["allow_negative"])
    save_inter(df, param, "05_clean")
    print(json.dumps(result, indent=2))
