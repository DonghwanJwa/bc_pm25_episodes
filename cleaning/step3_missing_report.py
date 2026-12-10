"""Step 3 - Missing value report, keep gaps (maps to Task 4: Missing value handling).

Measures the missing rate on RAW_VALUE and flags each row as valid or not.
Policy: keep gaps, no imputation. Nothing is dropped or filled here; missing
rows are simply marked so aggregates can skip them later.
Standalone:  python3 step3_missing_report.py PM25
"""
import json
import sys

from common import load_inter, save_inter


def run(df):
    df = df.copy()
    total = len(df)
    missing = int(df["RAW_VALUE"].isna().sum())
    df["valid"] = df["RAW_VALUE"].notna()
    result = {
        "step": "3_missing_report",
        "rows": total,
        "missing_raw_value": missing,
        "missing_rate_pct": round(100 * missing / total, 2) if total else 0.0,
        "policy": "keep gaps, no imputation",
    }
    return df, result


if __name__ == "__main__":
    param = sys.argv[1] if len(sys.argv) > 1 else "PM25"
    df, result = run(load_inter(param, "02_parsed"))
    save_inter(df, param, "03_missing")
    print(json.dumps(result, indent=2))
