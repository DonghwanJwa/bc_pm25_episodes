"""Comparison figure for the two episode-definition refinements.

Separate from make_charts.py. Two panels, one per tested refinement:
    A. Persistence - episode events grouped by how many consecutive days they last.
    B. Seasonal anomaly - season of the days each definition flags, national
       (24-hour mean above 27 ug/m3) against the seasonal z-score-only days
       (locally unusual, z >= 2, but below 27).

Panel B is the comparison that matters: the fixed threshold peaks in summer
(wildfire smoke) while the seasonal anomaly peaks in winter and spring
(inversions), so the two definitions catch opposite regimes.

Reads cleaning/output/pm25_episodes_2015_2024.csv.gz. Reuses style.py. Run:
    python3 episode_refinements.py
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import style

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EPISODES_CSV = PROJECT_ROOT / "cleaning" / "output" / "pm25_episodes_2015_2024.csv.gz"
SEASONS = ["Winter", "Spring", "Summer", "Fall"]
Z_THRESHOLD = 2.0


def _load():
    if not EPISODES_CSV.exists():
        sys.exit(f"missing {EPISODES_CSV} (run the cleaning pipeline first)")
    df = pd.read_csv(EPISODES_CSV, dtype={"EMS_ID": str}, parse_dates=["date"])
    df = df.sort_values(["EMS_ID", "date"]).reset_index(drop=True)
    m = df["date"].dt.month
    df["season"] = np.select(
        [m.isin([12, 1, 2]), m.isin([3, 4, 5]), m.isin([6, 7, 8])],
        ["Winter", "Spring", "Summer"], default="Fall")
    return df


def _duration_buckets(df):
    ep = df[df["is_episode"]].copy()
    ep["gap"] = ep.groupby("EMS_ID")["date"].diff().dt.days.ne(1)
    ep["run_id"] = ep.groupby("EMS_ID")["gap"].cumsum()
    runs = ep.groupby(["EMS_ID", "run_id"]).size()
    return [int((runs == 1).sum()), int((runs == 2).sum()),
            int(((runs >= 3) & (runs <= 6)).sum()), int((runs >= 7).sum())]


def _season_counts(df):
    nat = (df[df["is_episode"]].groupby("season").size()
           .reindex(SEASONS).fillna(0).astype(int))
    stats = df.groupby(["EMS_ID", "season"])["pm25_24h_mean"].agg(
        s_mean="mean", s_std="std", s_n="count")
    j = df.join(stats, on=["EMS_ID", "season"])
    ok = (j["s_n"] >= 30) & (j["s_std"] > 0)
    z = np.where(ok, (j["pm25_24h_mean"] - j["s_mean"]) / j["s_std"], np.nan)
    z_only = (z >= Z_THRESHOLD) & ~j["is_episode"]
    zo = (j[z_only].groupby("season").size()
          .reindex(SEASONS).fillna(0).astype(int))
    return nat.tolist(), zo.tolist()


def chart():
    df = _load()
    buckets = _duration_buckets(df)
    nat, zo = _season_counts(df)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.4, 4.6))

    labels = ["1 day", "2 days", "3-6 days", "7+ days"]
    b = ax1.bar(labels, buckets, color=style.PRIMARY, width=0.66, zorder=3)
    for bar, v in zip(b, buckets):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max(buckets) * 0.012,
                 f"{v}", ha="center", va="bottom", fontsize=9, color=style.INK)
    ax1.set_ylabel("Episode events")
    ax1.set_ylim(0, max(buckets) * 1.15)
    ax1.grid(axis="x", visible=False)
    style.despine(ax1)

    x = np.arange(len(SEASONS))
    w = 0.38
    r1 = ax2.bar(x - w / 2, nat, w, color=style.PAIR[0], zorder=3,
                 label="National (> 27)")
    r2 = ax2.bar(x + w / 2, zo, w, color=style.PAIR[1], zorder=3,
                 label="Seasonal z-only (< 27)")
    for rr in (r1, r2):
        for bar in rr:
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2, h + max(nat + zo) * 0.012,
                     f"{int(h)}", ha="center", va="bottom", fontsize=8, color=style.INK)
    ax2.set_xticks(x)
    ax2.set_xticklabels(SEASONS)
    ax2.set_ylabel("Days flagged")
    ax2.set_ylim(0, max(nat + zo) * 1.4)
    ax2.grid(axis="x", visible=False)
    ax2.legend(
        loc="upper left",
        ncol=1,
        fontsize=9,
        frameon=False
    )
    style.despine(ax2)

    fig.tight_layout(rect=(0, 0, 1, 0.80))
    if style.SHOW_TITLES:
        ax1.set_title("Persistence (event duration)", loc="left", pad=6, fontsize=11.5)
        ax2.set_title("Season of flagged days", loc="left", pad=6, fontsize=11.5)
    style.fig_title(fig, "Episode definition refinements (2015 to 2024)",
                    "Most events are short but most episode days are sustained; the "
                    "fixed threshold and the seasonal anomaly peak in opposite seasons.")
    return style.save_fig(fig, "episode_refinements")


def main():
    style.apply_style()
    for p in chart():
        print(f"wrote {p}")


if __name__ == "__main__":
    main()
