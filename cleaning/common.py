"""Shared helpers: loading raw CSVs and passing data between steps.

Intermediate step outputs are stored as pandas pickles under output/ so each
step script can be run on its own and pick up where the previous one left off.
"""
import pandas as pd

from config import DATA_DIR, YEARS, KEEP_COLS, OUT_DIR, RESULTS_DIR


def ensure_dirs():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)


def load_raw(param):
    """Read all year files for one parameter, keep the needed columns.

    Everything is read as text with keep_default_na=False so the literal
    string "NA" survives intact and type parsing happens explicitly in step 2.
    Returns (dataframe, rows_per_year dict).
    """
    frames, per_year = [], {}
    for year in YEARS:
        path = DATA_DIR / str(year) / f"{param}.csv"
        if not path.exists():
            per_year[year] = 0
            continue
        df = pd.read_csv(
            path,
            usecols=lambda c: c in KEEP_COLS,
            dtype=str,
            keep_default_na=False,
            encoding="utf-8",
            encoding_errors="replace",
        )
        per_year[year] = len(df)
        frames.append(df)
    if not frames:
        raise SystemExit(f"No {param} files found for {YEARS[0]}-{YEARS[-1]} in {DATA_DIR}")
    out = pd.concat(frames, ignore_index=True)
    out = out[[c for c in KEEP_COLS if c in out.columns]]
    return out, per_year


def inter_path(param, tag):
    return OUT_DIR / f"{param}__{tag}.pkl"


def save_inter(df, param, tag):
    ensure_dirs()
    df.to_pickle(inter_path(param, tag))


def load_inter(param, tag):
    return pd.read_pickle(inter_path(param, tag))
