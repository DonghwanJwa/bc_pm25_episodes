"""Step 12 - descriptive statistics by station and region (Task 14).

Summarises the cleaned daily PM2.5 and the national-threshold episode days
across space and time, so later sections can describe where and when episodes
happen.

  A. Aggregate by BC's 7 air-quality regions.
  B. Summarise by year (shows the wildfire-smoke years).
  C. Build the summary tables that feed the report.

Run after Task 9 and Task 11:
    python3 step7_daily_mean.py
    python3 step9_threshold.py
    python3 step12_descriptive.py
Writes output/region_summary_<window>.csv.gz, output/year_summary_<window>.csv.gz
and results/descriptive_summary.{json,md}.
"""
import json

import pandas as pd

from config import NATIONAL_THRESHOLD, YEARS, OUT_DIR, RESULTS_DIR
from common import ensure_dirs


def _agg(df, key):
    g = df.groupby(key)
    out = pd.DataFrame({
        "stations": g["EMS_ID"].nunique(),
        "station_days": g.size(),
        "mean": g["pm25_24h_mean"].mean().round(1),
        "median": g["pm25_24h_mean"].median().round(1),
        "episode_days": g["is_episode"].sum().astype(int),
    })
    out["episode_pct"] = (100 * out["episode_days"] / out["station_days"]).round(2)
    return out.reset_index()


def run():
    ensure_dirs()
    d = pd.read_csv(OUT_DIR / f"pm25_episodes_{YEARS[0]}_{YEARS[-1]}.csv.gz",
                    dtype={"EMS_ID": str})
    d["year"] = pd.to_datetime(d["date"]).dt.year

    by_region = _agg(d, "region").sort_values("episode_pct", ascending=False)
    by_region.to_csv(OUT_DIR / f"region_summary_{YEARS[0]}_{YEARS[-1]}.csv.gz",
                     index=False, compression="gzip")

    by_year = _agg(d, "year").sort_values("year")
    by_year.to_csv(OUT_DIR / f"year_summary_{YEARS[0]}_{YEARS[-1]}.csv.gz",
                   index=False, compression="gzip")

    summary = {
        "window": f"{YEARS[0]}-{YEARS[-1]}",
        "threshold": NATIONAL_THRESHOLD,
        "regions": by_region.to_dict("records"),
        "years": by_year.to_dict("records"),
    }
    (RESULTS_DIR / "descriptive_summary.json").write_text(json.dumps(summary, indent=2, default=str))
    (RESULTS_DIR / "descriptive_summary.md").write_text(to_markdown(by_region, by_year))
    return by_region, by_year


def to_markdown(by_region, by_year):
    lines = [
        "# Descriptive statistics by region and year",
        "",
        "## By region (episode day = 24-hour mean above 27 ug/m3)",
        "| Region | Stations | Mean | Episode days | Episode % |",
        "|---|---|---|---|---|",
    ]
    for r in by_region.itertuples():
        lines.append(f"| {r.region} | {r.stations} | {r.mean} | "
                     f"{r.episode_days:,} | {r.episode_pct}% |")
    lines += ["", "## By year", "| Year | Station-days | Mean | Episode days | Episode % |",
              "|---|---|---|---|---|"]
    for r in by_year.itertuples():
        lines.append(f"| {r.year} | {r.station_days:,} | {r.mean} | "
                     f"{r.episode_days:,} | {r.episode_pct}% |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    reg, yr = run()
    print(to_markdown(reg, yr))
