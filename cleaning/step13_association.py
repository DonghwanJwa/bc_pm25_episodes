"""
Step 13: Association of episodes with weather and time
- Describes the conditions under which national-threshold episode days occur,
using the co-located weather from the join and the season/hour labels.
- Compares episode vs ordinary days (average temperature, wind speed and humidity)
and breaks episodes down by season and hour.
- Only station-days with both a valid daily PM2.5 and co-located weather are used,
so coverage is the ~40 percent same-station subset. This is association, not
causation.
"""
import json
import pandas as pd
from config import NATIONAL_THRESHOLD, YEARS, OUT_DIR, RESULTS_DIR
from common import ensure_dirs

MIN_WX_HOURS = 18  # same completeness rule as the daily PM2.5 mean
SEASON_BY_MONTH = {12: "Winter", 1: "Winter", 2: "Winter", 3: "Spring", 4: "Spring",
                   5: "Spring", 6: "Summer", 7: "Summer", 8: "Summer", 9: "Fall",
                   10: "Fall", 11: "Fall"}
SEASON_ORDER = ["Winter", "Spring", "Summer", "Fall"]


def _daily_mean(df, col):
    """Per-station-day mean of a weather column, kept only when >= MIN_WX_HOURS."""
    g = df.dropna(subset=[col]).groupby(["EMS_ID", "date"])[col]
    n = g.size()
    m = g.mean()
    m = m[n >= MIN_WX_HOURS]
    return m


def run():
    ensure_dirs()
    j = pd.read_csv(OUT_DIR / f"joined_{YEARS[0]}_{YEARS[-1]}.csv.gz",
                    dtype={"EMS_ID": str})
    j["date"] = pd.to_datetime(j["DATE_PST"]).dt.date

    daily = pd.DataFrame({
        "temp_c": _daily_mean(j, "temp_c"),
        "wspd_ms": _daily_mean(j, "wspd_ms"),
        "rh_pct": _daily_mean(j, "rh_pct"),
    }).reset_index()

    # Episode flag and the authoritative daily mean from Task 11.
    ep = pd.read_csv(OUT_DIR / f"pm25_episodes_{YEARS[0]}_{YEARS[-1]}.csv.gz",
                     dtype={"EMS_ID": str})
    ep["date"] = pd.to_datetime(ep["date"]).dt.date
    d = ep.merge(daily, on=["EMS_ID", "date"], how="inner")
    d["season"] = pd.to_datetime(d["date"]).dt.month.map(SEASON_BY_MONTH)

    d.to_csv(OUT_DIR / f"daily_weather_episode_{YEARS[0]}_{YEARS[-1]}.csv.gz",
             index=False, compression="gzip")

    epi = d[d["is_episode"]]
    non = d[~d["is_episode"]]

    def contrast(col):
        e = epi[col].dropna()
        n = non[col].dropna()
        return {
            "episode_mean": round(float(e.mean()), 1) if len(e) else None,
            "nonepisode_mean": round(float(n.mean()), 1) if len(n) else None,
            "episode_n": int(len(e)),
            "nonepisode_n": int(len(n)),
        }

    weather = {c: contrast(c) for c in ["temp_c", "wspd_ms", "rh_pct"]}

    # Season distribution of episodes (over the weather subset).
    by_season = []
    for s in SEASON_ORDER:
        ss = d[d["season"] == s]
        ep_s = int(ss["is_episode"].sum())
        by_season.append({
            "season": s,
            "episode_days": ep_s,
            "episode_rate_pct": round(100 * ep_s / len(ss), 2) if len(ss) else 0.0,
        })
    total_ep = int(d["is_episode"].sum())
    for r in by_season:
        r["share_of_episodes_pct"] = round(100 * r["episode_days"] / total_ep, 1) if total_ep else 0.0

    summary = {
        "window": f"{YEARS[0]}-{YEARS[-1]}",
        "threshold": NATIONAL_THRESHOLD,
        "station_days_with_weather": int(len(d)),
        "episode_days": total_ep,
        "weather": weather,
        "by_season": by_season,
    }
    (RESULTS_DIR / "association_summary.json").write_text(json.dumps(summary, indent=2))
    (RESULTS_DIR / "association_summary.md").write_text(to_markdown(summary))
    return summary


def to_markdown(s):
    w = s["weather"]
    lines = [
        f"# Episode association with weather and time ({s['window']})",
        f"On {s['station_days_with_weather']:,} station-days that have both a daily "
        f"PM2.5 and co-located weather ({s['episode_days']:,} episode days).",
        "",
        "## Weather on episode vs ordinary days",
        "| Variable | Episode day | Ordinary day |",
        "|---|---|---|",
        f"| Temperature (C) | {w['temp_c']['episode_mean']} | {w['temp_c']['nonepisode_mean']} |",
        f"| Wind speed (m/s) | {w['wspd_ms']['episode_mean']} | {w['wspd_ms']['nonepisode_mean']} |",
        f"| Humidity (%) | {w['rh_pct']['episode_mean']} | {w['rh_pct']['nonepisode_mean']} |",
        "",
        "## Episodes by season",
        "| Season | Episode days | Share | Rate |",
        "|---|---|---|---|",
    ]
    for r in s["by_season"]:
        lines.append(f"| {r['season']} | {r['episode_days']:,} | "
                     f"{r['share_of_episodes_pct']}% | {r['episode_rate_pct']}% |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(to_markdown(run()))
