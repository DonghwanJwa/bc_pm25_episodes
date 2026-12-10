"""Step 10 - station-specific percentile detection (Task 12).

The second, relative episode definition. Instead of one national level, each
station is compared against its own distribution, so a value that is unusual
for a clean coastal site is caught even if it stays below the national level.

  A. Compute per-station P95 of the 24-hour mean PM2.5 (and, as context, of the
     hourly values). A station's 95th percentile is its relative threshold.
  B. Flag exceedances: a station-day whose 24-hour mean is above the station's
     daily P95 is a percentile episode day; hourly readings above the station's
     hourly P95 are counted as context.
  C. Check minimum history: a percentile is computed only for a station with at
     least MIN_HISTORY_DAYS valid station-days (daily) / MIN_HISTORY_HOURS valid
     hours (hourly), so short records do not get an unstable threshold.

This mirrors Task 11 (daily episode + hourly context) so Task 13 can compare the
national and percentile episode-day sets directly.

Run after the daily mean and cleaning steps:
    python3 run_all.py --save-steps
    python3 step7_daily_mean.py
    python3 step10_percentile.py
Writes output/pm25_pctl_episodes_<window>.csv.gz,
       output/station_percentiles_<window>.csv.gz,
       results/percentile_summary.{json,md}.
"""
import json

import numpy as np
import pandas as pd

from config import (TARGET, JOIN_VALUE, PERCENTILE, MIN_HISTORY_DAYS,
                    MIN_HISTORY_HOURS, YEARS, OUT_DIR, RESULTS_DIR)
from common import ensure_dirs, load_inter


def run():
    ensure_dirs()

    # --- Hourly P95 per station (context) -------------------------------------
    pm = load_inter(TARGET, "05_clean")
    hv = pm.loc[pm[JOIN_VALUE].notna(), ["EMS_ID", JOIN_VALUE]].copy()
    hourly_n = hv.groupby("EMS_ID")[JOIN_VALUE].size()
    hourly_p95 = hv.groupby("EMS_ID")[JOIN_VALUE].quantile(PERCENTILE / 100.0)
    hourly_ok = hourly_n[hourly_n >= MIN_HISTORY_HOURS].index

    # Exceedance hours, counted only for stations with enough history.
    ok_mask = hv["EMS_ID"].isin(hourly_ok)
    thr = hv["EMS_ID"].map(hourly_p95)
    exceed_hours = int(((hv[JOIN_VALUE] > thr) & ok_mask).sum())
    valid_hours_q = int(ok_mask.sum())

    # --- Daily P95 per station (episode definition) ---------------------------
    daily_path = OUT_DIR / f"pm25_daily_{YEARS[0]}_{YEARS[-1]}.csv.gz"
    daily = pd.read_csv(daily_path, dtype={"EMS_ID": str})

    n_days = daily.groupby("EMS_ID")["pm25_24h_mean"].size()
    p95_daily = daily.groupby("EMS_ID")["pm25_24h_mean"].quantile(PERCENTILE / 100.0)
    daily_ok = set(n_days[n_days >= MIN_HISTORY_DAYS].index)

    daily["station_p95"] = daily["EMS_ID"].map(p95_daily)
    daily["qualifies"] = daily["EMS_ID"].isin(daily_ok)
    daily["pctl_episode"] = daily["qualifies"] & (daily["pm25_24h_mean"] > daily["station_p95"])

    out_days = OUT_DIR / f"pm25_pctl_episodes_{YEARS[0]}_{YEARS[-1]}.csv.gz"
    daily.to_csv(out_days, index=False, compression="gzip")

    # Per-station percentile table
    st = pd.DataFrame({
        "EMS_ID": p95_daily.index,
        "n_days": n_days.reindex(p95_daily.index).values,
        "p95_daily": p95_daily.round(1).values,
    })
    st["p95_hourly"] = st["EMS_ID"].map(hourly_p95).round(1)
    st["n_hours"] = st["EMS_ID"].map(hourly_n).astype("Int64")
    st["qualifies_daily"] = st["EMS_ID"].isin(daily_ok)
    names = daily.groupby("EMS_ID")["station_name"].first()
    regions = daily.groupby("EMS_ID")["region"].first()
    st["station_name"] = st["EMS_ID"].map(names)
    st["region"] = st["EMS_ID"].map(regions)
    st = st.sort_values("p95_daily", ascending=False)
    out_station = OUT_DIR / f"station_percentiles_{YEARS[0]}_{YEARS[-1]}.csv.gz"
    st.to_csv(out_station, index=False, compression="gzip")

    # --- Summary --------------------------------------------------------------
    q = daily[daily["qualifies"]]
    ep = int(daily["pctl_episode"].sum())
    p95q = st[st["qualifies_daily"]]["p95_daily"].to_numpy()

    summary = {
        "window": f"{YEARS[0]}-{YEARS[-1]}",
        "percentile": PERCENTILE,
        "min_history_days": MIN_HISTORY_DAYS,
        "min_history_hours": MIN_HISTORY_HOURS,
        "stations_total": int(daily["EMS_ID"].nunique()),
        "stations_qualifying": int(len(daily_ok)),
        "qualifying_station_days": int(len(q)),
        "pctl_episode_days": ep,
        "pctl_episode_days_pct": round(100 * ep / len(q), 2) if len(q) else 0.0,
        "station_p95_daily_median": round(float(np.median(p95q)), 1) if len(p95q) else None,
        "station_p95_daily_min": round(float(p95q.min()), 1) if len(p95q) else None,
        "station_p95_daily_max": round(float(p95q.max()), 1) if len(p95q) else None,
        "hourly_stations_qualifying": int(len(hourly_ok)),
        "exceed_hours": exceed_hours,
        "exceed_hours_pct": round(100 * exceed_hours / valid_hours_q, 2) if valid_hours_q else 0.0,
        "outputs": [str(out_days.relative_to(OUT_DIR.parent)),
                    str(out_station.relative_to(OUT_DIR.parent))],
    }
    (RESULTS_DIR / "percentile_summary.json").write_text(json.dumps(summary, indent=2))
    (RESULTS_DIR / "percentile_summary.md").write_text(to_markdown(summary))
    return summary


def to_markdown(s):
    return (
        f"# Station-specific percentile detection ({s['window']})\n"
        f"Percentile episode day = station 24-hour mean above the station's own "
        f"P{s['percentile']}, for stations with at least {s['min_history_days']:,} "
        "valid station-days.\n\n"
        "| Metric | Value |\n|---|---|\n"
        f"| Percentile | P{s['percentile']} (per station) |\n"
        f"| Min history | {s['min_history_days']:,} station-days |\n"
        f"| Stations qualifying | {s['stations_qualifying']} of {s['stations_total']} |\n"
        f"| Qualifying station-days | {s['qualifying_station_days']:,} |\n"
        f"| Percentile episode days | {s['pctl_episode_days']:,} ({s['pctl_episode_days_pct']}%) |\n"
        f"| Station P{s['percentile']} median | {s['station_p95_daily_median']} ug/m3 |\n"
        f"| Station P{s['percentile']} range | {s['station_p95_daily_min']} to {s['station_p95_daily_max']} ug/m3 |\n"
        f"| Exceedance hours | {s['exceed_hours']:,} ({s['exceed_hours_pct']}%) |\n"
    )


if __name__ == "__main__":
    print(to_markdown(run()))
