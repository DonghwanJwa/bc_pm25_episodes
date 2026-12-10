"""Step 8 - season and hour-of-day labels (Task 10).

Feature engineering on the cleaned hourly PM2.5. Two labels are derived from the
parsed DATE_PST timestamp:

  A. season  - meteorological season from the calendar month.
  B. hour    - hour of day (0-23), hour-ending Pacific Standard Time.

Labels are added as new columns; no row is dropped and no value is changed, so
later tasks can group PM2.5 by season (RQ2) and look at the diurnal cycle.
Distributions are summarised to confirm the labels are sensible.

Run after cleaning (needs the step-5 PM2.5 checkpoint):
    python3 run_all.py --save-steps
    python3 step8_labels.py
Writes output/pm25_labeled_<window>.csv.gz and results/labels_summary.{json,md}.
"""
import json

from config import TARGET, JOIN_VALUE, YEARS, OUT_DIR, RESULTS_DIR
from common import ensure_dirs, load_inter

# Meteorological seasons (northern hemisphere): each season is three whole
# calendar months, so December goes with the following January and February.
SEASON_BY_MONTH = {
    12: "Winter", 1: "Winter", 2: "Winter",
    3: "Spring", 4: "Spring", 5: "Spring",
    6: "Summer", 7: "Summer", 8: "Summer",
    9: "Fall", 10: "Fall", 11: "Fall",
}
SEASON_ORDER = ["Winter", "Spring", "Summer", "Fall"]


def run():
    ensure_dirs()
    pm = load_inter(TARGET, "05_clean").copy()

    # A. Map month to season.  B. Derive hour of day.  Both come straight from
    # the already-parsed DATE_PST, so they inherit its PST, no-DST convention.
    pm["month"] = pm["DATE_PST"].dt.month
    pm["season"] = pm["month"].map(SEASON_BY_MONTH)
    pm["hour"] = pm["DATE_PST"].dt.hour

    # Persist the labeled hourly table: key columns + labels + value + flag.
    keep = ["EMS_ID", "STATION_NAME", "REGION", "DATE_PST",
            "month", "season", "hour", JOIN_VALUE, "valid"]
    keep = [c for c in keep if c in pm.columns]
    out = OUT_DIR / f"pm25_labeled_{YEARS[0]}_{YEARS[-1]}.csv.gz"
    pm[keep].to_csv(out, index=False, compression="gzip")

    # C. Check label distributions. PM2.5 means use valid hours only
    # (ROUNDED_VALUE is null on invalid hours).
    v = pm[pm[JOIN_VALUE].notna()]
    total_valid = int(len(v))

    by_season = []
    for s in SEASON_ORDER:
        sv = v.loc[v["season"] == s, JOIN_VALUE]
        by_season.append({
            "season": s,
            "valid_hours": int(len(sv)),
            "pct": round(100 * len(sv) / total_valid, 1) if total_valid else 0.0,
            "mean": round(float(sv.mean()), 1) if len(sv) else None,
            "median": round(float(sv.median()), 1) if len(sv) else None,
        })

    hour_means = v.groupby("hour")[JOIN_VALUE].mean().round(2)
    by_hour = [
        {"hour": int(h), "mean": round(float(hour_means[h]), 1)}
        for h in range(24) if h in hour_means.index
    ]

    summary = {
        "window": f"{YEARS[0]}-{YEARS[-1]}",
        "rows_labeled": int(len(pm)),
        "valid_hours": total_valid,
        "by_season": by_season,
        "by_hour": by_hour,
        "peak_hour": int(hour_means.idxmax()),
        "peak_hour_mean": round(float(hour_means.max()), 1),
        "trough_hour": int(hour_means.idxmin()),
        "trough_hour_mean": round(float(hour_means.min()), 1),
        "output": str(out.relative_to(OUT_DIR.parent)),
    }
    (RESULTS_DIR / "labels_summary.json").write_text(json.dumps(summary, indent=2))
    (RESULTS_DIR / "labels_summary.md").write_text(to_markdown(summary))
    return summary


def to_markdown(s):
    lines = [
        f"# Season and hour-of-day labels ({s['window']})",
        f"Labels derived from DATE_PST on the cleaned hourly PM2.5 "
        f"({s['rows_labeled']:,} rows, {s['valid_hours']:,} valid). "
        "Means use valid hours only.",
        "",
        "## PM2.5 by season",
        "| Season | Valid hours | Share | Mean | Median |",
        "|---|---|---|---|---|",
    ]
    for r in s["by_season"]:
        lines.append(
            f"| {r['season']} | {r['valid_hours']:,} | {r['pct']}% | "
            f"{r['mean']} | {r['median']} ug/m3 |"
        )
    lines += [
        "",
        f"Diurnal cycle: PM2.5 peaks at hour {s['peak_hour']:02d}:00 "
        f"({s['peak_hour_mean']} ug/m3) and is lowest at hour {s['trough_hour']:02d}:00 "
        f"({s['trough_hour_mean']} ug/m3).",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(to_markdown(run()))
