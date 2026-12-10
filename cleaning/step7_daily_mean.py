"""Step 7 - 24-hour mean PM2.5 derivation (Task 9).

Builds the daily (calendar-day) mean PM2.5 per station from the cleaned hourly
data. A station-day is kept only when it has at least DAILY_MIN_VALID_HOURS
valid hours, so sparse days do not produce misleading means.

Run after cleaning (needs the step-5 PM2.5 checkpoint):
    python3 run_all.py --save-steps
    python3 step7_daily_mean.py
Writes output/pm25_daily_<window>.csv.gz and results/daily_summary.{json,md}.
"""
import json

import numpy as np

from config import (TARGET, JOIN_VALUE, DAILY_MIN_VALID_HOURS, NATIONAL_THRESHOLD,
                    YEARS, OUT_DIR, RESULTS_DIR)
from common import ensure_dirs, load_inter


def run():
    ensure_dirs()
    pm = load_inter(TARGET, "05_clean").copy()

    # One calendar day per station. ROUNDED_VALUE is NaN on invalid hours, so
    # count() and mean() below automatically use valid hours only.
    pm["date"] = pm["DATE_PST"].dt.date
    daily = (
        pm.groupby(["EMS_ID", "date"])
          .agg(station_name=("STATION_NAME", "first"),
               region=("REGION", "first"),
               n_valid_hours=(JOIN_VALUE, "count"),
               pm25_24h_mean=(JOIN_VALUE, "mean"))
          .reset_index()
    )

    total_days = len(daily)
    kept = daily[daily["n_valid_hours"] >= DAILY_MIN_VALID_HOURS].copy()
    kept["pm25_24h_mean"] = kept["pm25_24h_mean"].round(1)

    out = OUT_DIR / f"pm25_daily_{YEARS[0]}_{YEARS[-1]}.csv.gz"
    kept.to_csv(out, index=False, compression="gzip")

    vals = kept["pm25_24h_mean"].to_numpy()
    summary = {
        "window": f"{YEARS[0]}-{YEARS[-1]}",
        "min_valid_hours": DAILY_MIN_VALID_HOURS,
        "station_days_total": int(total_days),
        "station_days_kept": int(len(kept)),
        "kept_pct": round(100 * len(kept) / total_days, 2) if total_days else 0.0,
        "stations": int(kept["EMS_ID"].nunique()),
        "daily_mean_median": round(float(np.median(vals)), 1),
        "daily_mean_p95": round(float(np.percentile(vals, 95)), 1),
        "daily_mean_max": round(float(vals.max()), 1),
        "days_above_threshold": int((vals > NATIONAL_THRESHOLD).sum()),
        "pct_above_threshold": round(100 * float((vals > NATIONAL_THRESHOLD).mean()), 2),
        "threshold": NATIONAL_THRESHOLD,
        "output": str(out.relative_to(OUT_DIR.parent)),
    }
    (RESULTS_DIR / "daily_summary.json").write_text(json.dumps(summary, indent=2))
    (RESULTS_DIR / "daily_summary.md").write_text(to_markdown(summary))
    return summary


def to_markdown(s):
    return (
        f"# 24-hour mean PM2.5 ({s['window']})\n"
        f"Calendar-day mean per station, kept when at least {s['min_valid_hours']} "
        f"of 24 hours are valid.\n\n"
        "| Metric | Value |\n|---|---|\n"
        f"| Station-days total | {s['station_days_total']:,} |\n"
        f"| Station-days kept (>= {s['min_valid_hours']}h) | {s['station_days_kept']:,} ({s['kept_pct']}%) |\n"
        f"| Stations | {s['stations']} |\n"
        f"| Daily mean median | {s['daily_mean_median']} ug/m3 |\n"
        f"| Daily mean p95 | {s['daily_mean_p95']} ug/m3 |\n"
        f"| Daily mean max | {s['daily_mean_max']} ug/m3 |\n"
        f"| Days above {s['threshold']} ug/m3 | {s['days_above_threshold']:,} ({s['pct_above_threshold']}%) |\n"
    )


if __name__ == "__main__":
    print(to_markdown(run()))
