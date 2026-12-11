"""PM2.5 time-series line charts, kept separate from make_charts.py.

These answer one question: does PM2.5 actually spike into peaks, and how do the
peaks sit against the 27 ug/m3 national episode level? Two views:

    1-year  (2024)      x = month, y = PM2.5   -> monthly mean and P95
    10-year (2015-2024) x = year,  y = PM2.5   -> yearly mean and P95

Both draw the 27 ug/m3 episode threshold as a reference line, so a peak that
rises toward or past it is where episode days come from.

Unlike make_charts.py (which reads the committed result summaries), this script
needs the episode detection output from the cleaning pipeline:
    cleaning/output/pm25_episodes_2015_2024.csv.gz
It reuses style.py only for the shared look. Run:

    python3 episode_timeseries.py            # both charts
    python3 episode_timeseries.py month      # month = 1-year | year = 10-year
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

import style

PROJECT_ROOT = Path(__file__).resolve().parent.parent          # PM25_Episodes/
EPISODES_CSV = PROJECT_ROOT / "cleaning" / "output" / "pm25_episodes_2015_2024.csv.gz"
NATIONAL_THRESHOLD = 27                                          # ug/m3, episode level
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def load_daily():
    """Per-station-day 24-hour mean PM2.5 with year and month."""
    if not EPISODES_CSV.exists():
        sys.exit(f"missing {EPISODES_CSV}\nrun the cleaning pipeline first "
                 "(step7_daily_mean.py then step9_threshold.py).")
    df = pd.read_csv(EPISODES_CSV, dtype={"EMS_ID": str}, parse_dates=["date"])
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    return df


def _draw(ax, x, mean, p95, xlabel):
    ax.plot(x, mean, marker="o", markersize=6, linewidth=2,
            color=style.PALETTE["blue"], label="Mean", zorder=3)
    ax.plot(x, p95, marker="o", markersize=6, linewidth=2,
            color=style.PALETTE["vermillion"], label="95th percentile", zorder=3)
    ax.axhline(NATIONAL_THRESHOLD, color=style.MUTED, linewidth=1.3, linestyle="--",
               zorder=2, label=f"Episode level ({NATIONAL_THRESHOLD})")
    ax.set_xlabel(xlabel)
    ax.set_ylabel("PM2.5 (µg/m³)")
    ax.set_ylim(0, max(NATIONAL_THRESHOLD, p95.max()) * 1.12)
    ax.grid(axis="x", visible=False)

    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.02),
        ncol=3,
        frameon=False,
        fontsize=9
    )
    style.despine(ax)


# 1-year monthly view -------------------------------------------------------
def chart_month(year=2024):
    df = load_daily()
    g = df[df["year"] == year].groupby("month")["pm25_24h_mean"]
    stat = g.agg(mean="mean", p95=lambda s: s.quantile(0.95)).reindex(range(1, 13))

    fig, ax = plt.subplots(figsize=(8.0, 4.4))
    _draw(ax, range(1, 13), stat["mean"].round(1), stat["p95"].round(1), "Month")
    ax.set_xticks(range(1, 13))
    ax.set_xticklabels(MONTHS)
    fig.tight_layout(rect=(0, 0, 1, 0.84))
    style.fig_title(fig, f"Monthly PM2.5 in {year} (1-year slice)",
                    "Daily 24-hour mean across stations. Summer peak is the "
                    "wildfire-smoke season.")
    return style.save_fig(fig, f"pm25_monthly_{year}")


# 10-year yearly view -------------------------------------------------------
def chart_year():
    df = load_daily()
    g = df.groupby("year")["pm25_24h_mean"]
    stat = g.agg(mean="mean", p95=lambda s: s.quantile(0.95))
    years = list(stat.index)

    fig, ax = plt.subplots(figsize=(8.0, 4.4))
    _draw(ax, years, stat["mean"].round(1), stat["p95"].round(1), "Year")
    ax.set_xticks(years)
    fig.tight_layout(rect=(0, 0, 1, 0.84))
    style.fig_title(fig, f"Yearly PM2.5, {years[0]} to {years[-1]} (10-year slice)",
                    "Daily 24-hour mean across stations. Wildfire years push the "
                    "peak toward the episode level.")
    return style.save_fig(fig, "pm25_yearly_2015_2024")


BUILDERS = {"month": chart_month, "year": chart_year}


def main(argv):
    style.apply_style()
    for name in (argv or list(BUILDERS)):
        if name not in BUILDERS:
            print(f"unknown chart: {name} (choose from {', '.join(BUILDERS)})")
            continue
        for p in BUILDERS[name]():
            print(f"wrote {p}")


if __name__ == "__main__":
    main(sys.argv[1:])
