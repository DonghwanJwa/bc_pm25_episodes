"""
Step 11: Agreement between the two episode definitions
- Compares the national-threshold episode days with the station-specific
percentile episode days on the same population (only station-days that qualify for
a percentile, the days where both labels exist).
- Classifies each qualifying station-day as national-only, percentile-only, both
or neither, and computes a Jaccard overlap of the two episode-day sets.
- Reviews disagreements: national-only days (above 27 ug/m3 but not unusual for
that station) and percentile-only days (locally unusual but below 27).
"""
import json
import pandas as pd
from config import NATIONAL_THRESHOLD, PERCENTILE, YEARS, OUT_DIR, RESULTS_DIR
from common import ensure_dirs


def run():
    ensure_dirs()
    # The percentile file already carries the daily mean, the station P95,
    # the qualifies flag and the percentile-episode flag.
    pct = pd.read_csv(
        OUT_DIR / f"pm25_pctl_episodes_{YEARS[0]}_{YEARS[-1]}.csv.gz",
        dtype={"EMS_ID": str},
    )

    # A. Both labels exist only on qualifying station-days.
    q = pct[pct["qualifies"]].copy()
    q["national"] = q["pm25_24h_mean"] > NATIONAL_THRESHOLD
    q["pctl"] = q["pctl_episode"].astype(bool)

    both = int((q["national"] & q["pctl"]).sum())
    nat_only = int((q["national"] & ~q["pctl"]).sum())
    pct_only = int((~q["national"] & q["pctl"]).sum())
    neither = int((~q["national"] & ~q["pctl"]).sum())
    union = both + nat_only + pct_only
    n_nat = both + nat_only
    n_pct = both + pct_only

    def cls(r):
        if r["national"] and r["pctl"]:
            return "both"
        if r["national"]:
            return "national_only"
        if r["pctl"]:
            return "percentile_only"
        return "neither"

    q["agree_class"] = q.apply(cls, axis=1)
    out = OUT_DIR / f"episode_agreement_{YEARS[0]}_{YEARS[-1]}.csv.gz"
    keep = ["EMS_ID", "station_name", "region", "date", "pm25_24h_mean",
            "station_p95", "national", "pctl", "agree_class"]
    q[[c for c in keep if c in q.columns]].to_csv(out, index=False, compression="gzip")

    # C. Characterise the disagreements.
    nat_only_rows = q[q["agree_class"] == "national_only"]
    pct_only_rows = q[q["agree_class"] == "percentile_only"]
    stations_p95_above_thr = int((q.groupby("EMS_ID")["station_p95"].first()
                                  > NATIONAL_THRESHOLD).sum())

    summary = {
        "window": f"{YEARS[0]}-{YEARS[-1]}",
        "threshold": NATIONAL_THRESHOLD,
        "percentile": PERCENTILE,
        "qualifying_station_days": int(len(q)),
        "national_episode_days": n_nat,
        "percentile_episode_days": n_pct,
        "both": both,
        "national_only": nat_only,
        "percentile_only": pct_only,
        "union": union,
        "jaccard_pct": round(100 * both / union, 2) if union else 0.0,
        "national_also_pctl_pct": round(100 * both / n_nat, 2) if n_nat else 0.0,
        "pctl_also_national_pct": round(100 * both / n_pct, 2) if n_pct else 0.0,
        "national_only_mean": round(float(nat_only_rows["pm25_24h_mean"].mean()), 1) if len(nat_only_rows) else None,
        "percentile_only_mean": round(float(pct_only_rows["pm25_24h_mean"].mean()), 1) if len(pct_only_rows) else None,
        "stations_p95_above_threshold": stations_p95_above_thr,
        "output": str(out.relative_to(OUT_DIR.parent)),
    }
    (RESULTS_DIR / "agreement_summary.json").write_text(json.dumps(summary, indent=2))
    (RESULTS_DIR / "agreement_summary.md").write_text(to_markdown(summary))
    return summary


def to_markdown(s):
    return (
        f"# Agreement between episode definitions ({s['window']})\n"
        f"National ({s['threshold']} ug/m3) vs station P{s['percentile']}, on "
        f"{s['qualifying_station_days']:,} qualifying station-days.\n\n"
        "| Metric | Value |\n|---|---|\n"
        f"| National episode days | {s['national_episode_days']:,} |\n"
        f"| Percentile episode days | {s['percentile_episode_days']:,} |\n"
        f"| Both (agree) | {s['both']:,} |\n"
        f"| National only | {s['national_only']:,} |\n"
        f"| Percentile only | {s['percentile_only']:,} |\n"
        f"| Jaccard overlap | {s['jaccard_pct']}% |\n"
        f"| National days also percentile | {s['national_also_pctl_pct']}% |\n\n"
        f"National-only days average {s['national_only_mean']} ug/m3 and come from "
        f"the {s['stations_p95_above_threshold']} stations whose own P{s['percentile']} "
        f"is already above {s['threshold']}. Percentile-only days average "
        f"{s['percentile_only_mean']} ug/m3, locally unusual but below the national level.\n"
    )


if __name__ == "__main__":
    print(to_markdown(run()))
