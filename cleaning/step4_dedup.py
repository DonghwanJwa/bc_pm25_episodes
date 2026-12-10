"""Step 4 - Resolve station-hour duplicates (maps to Task 5: Duplicate record resolution).

Some station-hours appear more than once (multi-instrument records). The
pick-one rule keeps a single row per (EMS_ID, DATE_PST): prefer a row that has
a valid reading, and among those keep the largest RAW_VALUE. The max is a
conservative choice for episode detection so real exceedances are not lost.
Standalone:  python3 step4_dedup.py PM25
"""
import json
import sys

from config import DUP_KEY
from common import load_inter, save_inter


def run(df):
    df = df.copy()
    before = len(df)

    df["_valid_rank"] = df["RAW_VALUE"].notna().astype(int)
    df = df.sort_values(
        DUP_KEY + ["_valid_rank", "RAW_VALUE"],
        ascending=[True, True, False, False],
        na_position="last",
    )
    df = df.drop_duplicates(subset=DUP_KEY, keep="first").drop(columns="_valid_rank")
    df = df.reset_index(drop=True)

    after = len(df)
    removed = before - after
    result = {
        "step": "4_dedup",
        "rows_before": before,
        "rows_after": after,
        "duplicates_removed": removed,
        "duplicate_rate_pct": round(100 * removed / before, 2) if before else 0.0,
        "unique_station_hour": bool(df.duplicated(subset=DUP_KEY).sum() == 0),
        "rule": "one per (EMS_ID, DATE_PST): prefer valid, then max RAW_VALUE",
    }
    return df, result


if __name__ == "__main__":
    param = sys.argv[1] if len(sys.argv) > 1 else "PM25"
    df, result = run(load_inter(param, "03_missing"))
    save_inter(df, param, "04_dedup")
    print(json.dumps(result, indent=2))
