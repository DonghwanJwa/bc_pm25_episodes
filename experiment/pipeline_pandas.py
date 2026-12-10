"""The PM2.5 episode pipeline in pandas (the comparison baseline, Task 18).

This is written to be READ. Each step is a small, named function with one job,
in the order the data flows. `run_pandas(years)` chains them and returns the
final daily episode table. pipeline_spark.py does the same steps with the same
rules, so the two outputs can be compared row for row.

Steps:
    1. load      - read the raw PM2.5 CSVs for the chosen years
    2. parse     - turn text into timestamps and numbers, "NA" into null
    3. clean     - drop impossible negatives, keep one row per station-hour
    4. daily     - 24-hour mean per station, only days with >= 18 valid hours
    5. episodes  - flag days whose 24-hour mean is above the national level

Run on its own:
    python3 pipeline_pandas.py 10        # 10 years
"""
import sys

import pandas as pd

import pipeline_spec as spec


# 1. LOAD -------------------------------------------------------------------
def load(years):
    """Read every PM2.5 year file as plain text (so the literal 'NA' survives)."""
    frames = []
    for path in spec.input_files(years):
        if path.exists():
            frames.append(pd.read_csv(
                path,
                usecols=lambda c: c in spec.KEEP_COLS,
                dtype=str,
                keep_default_na=False,
                encoding="utf-8",
                encoding_errors="replace",
            ))
    return pd.concat(frames, ignore_index=True)


# 2. PARSE ------------------------------------------------------------------
def parse(df):
    """Timestamps to datetime, values to numbers, missing tokens to null."""
    df = df.copy()
    df["DATE_PST"] = pd.to_datetime(df["DATE_PST"].str.strip(),
                                    format=spec.DATE_FORMAT, errors="coerce")
    miss = {t.upper() for t in spec.MISSING_TOKENS}
    for col in ["RAW_VALUE", "ROUNDED_VALUE"]:
        s = df[col].astype(str).str.strip()
        s = s.mask(s.str.upper().isin(miss))          # "NA" etc. -> NaN
        df[col] = pd.to_numeric(s, errors="coerce")    # anything else bad -> NaN
    return df


# 3. CLEAN ------------------------------------------------------------------
def clean(df):
    """Negatives are impossible for PM2.5 -> null; keep one row per station-hour."""
    df = df.copy()
    neg = df["RAW_VALUE"] < 0
    df.loc[neg, ["RAW_VALUE", spec.VALUE_COL]] = pd.NA

    # One record per (EMS_ID, DATE_PST): prefer a valid reading, then the largest.
    df["_valid"] = df[spec.VALUE_COL].notna()
    df = (df.sort_values(["_valid", spec.VALUE_COL])          # invalid first, small first
            .drop_duplicates(spec.DUP_KEY, keep="last"))      # keep valid + largest
    return df.drop(columns="_valid")


# 4. DAILY ------------------------------------------------------------------
def daily(df):
    """24-hour mean per station; keep the day only if >= 18 hours are valid."""
    df = df.copy()
    df["date"] = df["DATE_PST"].dt.date
    g = df.groupby(["EMS_ID", "date"])
    out = g.agg(
        station_name=("STATION_NAME", "first"),
        region=("REGION", "first"),
        n_valid_hours=(spec.VALUE_COL, "count"),              # NaN hours not counted
        pm25_24h_mean=(spec.VALUE_COL, "mean"),
    ).reset_index()
    out = out[out["n_valid_hours"] >= spec.DAILY_MIN_VALID_HOURS].copy()
    out["pm25_24h_mean"] = out["pm25_24h_mean"].round(1)
    return out


# 5. EPISODES ---------------------------------------------------------------
def episodes(df):
    """Flag episode days: 24-hour mean above the national threshold."""
    df = df.copy()
    df["is_episode"] = df["pm25_24h_mean"] > spec.NATIONAL_THRESHOLD
    return df.sort_values(["EMS_ID", "date"]).reset_index(drop=True)


def run_pandas(years):
    return episodes(daily(clean(parse(load(years)))))


if __name__ == "__main__":
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    result = run_pandas(spec.years_for_size(size))
    print(f"pandas, {size} year(s): {len(result):,} station-days, "
          f"{int(result['is_episode'].sum()):,} episode days")
