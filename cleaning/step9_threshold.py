"""Step 9 - national-threshold episode detection (Task 11).

Flags elevated-PM2.5 episodes against Canada's 24-hour reference level of
27 ug/m3 (config.NATIONAL_THRESHOLD).

  A. Apply the 27 ug/m3 threshold to the 24-hour mean (Task 9 daily table).
  B. Flag episode days (daily mean above the threshold) and, as a supplement,
     episode hours (single hourly readings above the same level; the 27 level is
     a 24-hour standard, so hourly exceedance is reported only as context).
  C. Count episodes per station: episode days, and distinct multi-day events
     (runs of consecutive episode days).

Run after the daily mean and cleaning steps:
    python3 run_all.py --save-steps
    python3 step7_daily_mean.py
    python3 step9_threshold.py
Writes output/pm25_episodes_<window>.csv.gz,
       output/episodes_by_station_<window>.csv.gz,
       results/episodes_summary.{json,md}.
"""
import json

import numpy as np
import pandas as pd

from config import (TARGET, JOIN_VALUE, NATIONAL_THRESHOLD, YEARS,
                    OUT_DIR, RESULTS_DIR)
from common import ensure_dirs, load_inter


def _episode_events(dates):
    """Number of runs of consecutive calendar days, and the longest run."""
    d = np.sort(pd.to_datetime(pd.Series(dates)).dt.normalize().unique())
    if len(d) == 0:
        return 0, 0
    gaps = np.diff(d).astype("timedelta64[D]").astype(int)
    starts = 1 + int((gaps > 1).sum())          # a run starts at each gap > 1 day
    # longest run length
    longest = run = 1
    for g in gaps:
        run = run + 1 if g == 1 else 1
        longest = max(longest, run)
    return starts, longest


def run():
    ensure_dirs()
    daily_path = OUT_DIR / f"pm25_daily_{YEARS[0]}_{YEARS[-1]}.csv.gz"
    daily = pd.read_csv(daily_path, dtype={"EMS_ID": str})
    daily["date"] = pd.to_datetime(daily["date"])

    # A/B. Flag episode days: 24-hour mean strictly above the national threshold.
    daily["is_episode"] = daily["pm25_24h_mean"] > NATIONAL_THRESHOLD
    out_days = OUT_DIR / f"pm25_episodes_{YEARS[0]}_{YEARS[-1]}.csv.gz"
    daily.to_csv(out_days, index=False, compression="gzip")

    ep = daily[daily["is_episode"]]
    total_days = int(len(daily))
    episode_days = int(len(ep))

    # C. Per-station counts and consecutive-day events.
    rows = []
    for ems, g in daily.groupby("EMS_ID"):
        ged = g[g["is_episode"]]
        events, longest = _episode_events(ged["date"])
        rows.append({
            "EMS_ID": ems,
            "station_name": g["station_name"].iloc[0],
            "region": g["region"].iloc[0],
            "station_days": int(len(g)),
            "episode_days": int(len(ged)),
            "episode_events": events,
            "longest_event_days": longest,
        })
    by_station = pd.DataFrame(rows).sort_values("episode_days", ascending=False)
    out_station = OUT_DIR / f"episodes_by_station_{YEARS[0]}_{YEARS[-1]}.csv.gz"
    by_station.to_csv(out_station, index=False, compression="gzip")

    # Episode days by year (shows the wildfire-smoke years).
    ep_by_year = (ep.assign(year=ep["date"].dt.year)
                    .groupby("year").size().sort_index())
    by_year = {int(y): int(n) for y, n in ep_by_year.items()}
    top_years = sorted(by_year.items(), key=lambda kv: kv[1], reverse=True)[:3]

    # Supplementary: single-hour readings above the same level.
    pm = load_inter(TARGET, "05_clean")
    hv = pm[JOIN_VALUE]
    valid_hours = int(hv.notna().sum())
    exceed_hours = int((hv > NATIONAL_THRESHOLD).sum())

    longest_overall = by_station["longest_event_days"].max() if len(by_station) else 0
    longest_row = (by_station.loc[by_station["longest_event_days"].idxmax()]
                   if len(by_station) else None)

    summary = {
        "window": f"{YEARS[0]}-{YEARS[-1]}",
        "threshold": NATIONAL_THRESHOLD,
        "station_days_evaluated": total_days,
        "episode_days": episode_days,
        "episode_days_pct": round(100 * episode_days / total_days, 2) if total_days else 0.0,
        "stations_total": int(daily["EMS_ID"].nunique()),
        "stations_with_episodes": int((by_station["episode_days"] > 0).sum()),
        "episode_events": int(by_station["episode_events"].sum()),
        "longest_event_days": int(longest_overall),
        "longest_event_station": None if longest_row is None else longest_row["station_name"],
        "valid_hours": valid_hours,
        "exceed_hours": exceed_hours,
        "exceed_hours_pct": round(100 * exceed_hours / valid_hours, 2) if valid_hours else 0.0,
        "episode_days_by_year": by_year,
        "top_years": [{"year": y, "episode_days": n} for y, n in top_years],
        "outputs": [str(out_days.relative_to(OUT_DIR.parent)),
                    str(out_station.relative_to(OUT_DIR.parent))],
    }
    (RESULTS_DIR / "episodes_summary.json").write_text(json.dumps(summary, indent=2))
    (RESULTS_DIR / "episodes_summary.md").write_text(to_markdown(summary))
    return summary


def to_markdown(s):
    yrs = ", ".join(f"{t['year']} ({t['episode_days']})" for t in s["top_years"])
    return (
        f"# National-threshold episode detection ({s['window']})\n"
        f"Episode day = station 24-hour mean above {s['threshold']} ug/m3 "
        "(Canada 24-hour PM2.5 reference).\n\n"
        "| Metric | Value |\n|---|---|\n"
        f"| Threshold (24-hour) | {s['threshold']} ug/m3 |\n"
        f"| Station-days evaluated | {s['station_days_evaluated']:,} |\n"
        f"| Episode days | {s['episode_days']:,} ({s['episode_days_pct']}%) |\n"
        f"| Stations with episodes | {s['stations_with_episodes']} of {s['stations_total']} |\n"
        f"| Distinct episode events | {s['episode_events']:,} |\n"
        f"| Longest event | {s['longest_event_days']} days ({s['longest_event_station']}) |\n"
        f"| Hourly readings above {s['threshold']} | {s['exceed_hours']:,} ({s['exceed_hours_pct']}%) |\n\n"
        f"Most episode days by year: {yrs}.\n"
    )


if __name__ == "__main__":
    print(to_markdown(run()))
