"""
Episode definition refinements: persistence and seasonal z-score
- Tests two stricter/complementary episode definitions on the detection output,
to see whether they add information over the fixed 27 ug/m3 national threshold.
- Persistence: group national episode days into runs of consecutive days, so a
single-day spike is separated from a sustained multi-day event.
- Seasonal z-score: standardize each day against its own station-and-season mean
and standard deviation, flagging a day with z >= 2 as locally unusual.
- Reads output/pm25_episodes_2015_2024.csv.gz (run the cleaning pipeline first).
"""
import numpy as np
import pandas as pd
from config import NATIONAL_THRESHOLD
from common import OUT_DIR

Z_THRESHOLD = 2.0
MIN_SEASON_DAYS = 30


def load():
    df = pd.read_csv(OUT_DIR / "pm25_episodes_2015_2024.csv.gz",
                     dtype={"EMS_ID": str}, parse_dates=["date"])
    return df.sort_values(["EMS_ID", "date"]).reset_index(drop=True)


def persistence(df):
    """Runs of consecutive national episode days, per station."""
    ep = df[df["is_episode"]].copy()
    ep["gap"] = ep.groupby("EMS_ID")["date"].diff().dt.days.ne(1)
    ep["run_id"] = ep.groupby("EMS_ID")["gap"].cumsum()
    runs = ep.groupby(["EMS_ID", "run_id"]).size()
    nat = int(df["is_episode"].sum())
    return {
        "episode_days": nat,
        "events": int(len(runs)),
        "single_day_events": int((runs == 1).sum()),
        "days_in_events_ge2": int(runs[runs >= 2].sum()),
        "days_in_events_ge3": int(runs[runs >= 3].sum()),
        "longest_run_days": int(runs.max()),
    }


def seasonal_zscore(df):
    """Flag days that are unusually high for their own station and season."""
    m = df["date"].dt.month
    df = df.assign(season=np.select(
        [m.isin([12, 1, 2]), m.isin([3, 4, 5]), m.isin([6, 7, 8])],
        ["Winter", "Spring", "Summer"], default="Fall"))
    stats = (df.groupby(["EMS_ID", "season"])["pm25_24h_mean"]
             .agg(s_mean="mean", s_std="std", s_n="count"))
    df = df.join(stats, on=["EMS_ID", "season"])
    ok = (df["s_n"] >= MIN_SEASON_DAYS) & (df["s_std"] > 0)
    df["z"] = np.where(ok, (df["pm25_24h_mean"] - df["s_mean"]) / df["s_std"], np.nan)

    anomaly = df["z"] >= Z_THRESHOLD
    both = anomaly & df["is_episode"]
    z_only = anomaly & ~df["is_episode"]
    nat_only = (~anomaly) & df["is_episode"] & ok
    union = int(both.sum() + z_only.sum() + nat_only.sum())
    seas = (df.loc[z_only, "season"].value_counts(normalize=True) * 100).round(1)
    return {
        "z_threshold": Z_THRESHOLD,
        "anomaly_days": int(anomaly.sum()),
        "both_with_national": int(both.sum()),
        "z_only_below_threshold": int(z_only.sum()),
        "jaccard_with_national": round(both.sum() / union, 3) if union else 0.0,
        "z_only_mean_pm25": round(df.loc[z_only, "pm25_24h_mean"].mean(), 1),
        "z_only_season_pct": seas.to_dict(),
    }


def main():
    df = load()
    print(f"national threshold = {NATIONAL_THRESHOLD} ug/m3")
    print("PERSISTENCE:", persistence(df))
    print("SEASONAL Z:", seasonal_zscore(df))


if __name__ == "__main__":
    main()
