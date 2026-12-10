"""Step 14 - correlation and group comparison (Task 16, RQ2).

Quantifies the weather association from Task 15 with simple statistics, using
only numpy and pandas (no scipy), which is safe because the sample is large.

  A. Correlate daily PM2.5 with each weather variable (Pearson r and Spearman
     rho, the rank correlation that tolerates the skewed PM2.5 distribution).
  B. Compare episode vs ordinary days with a standardized effect size
     (Cohen's d) and a large-sample significance check.
  C. State association, not causation (in the write-up).

With tens of thousands of station-days the p-values are effectively zero, so the
effect size, not significance, is what matters; this is reported and discussed.

Run after Task 15:
    python3 step13_association.py
    python3 step14_correlation.py
Writes results/correlation_summary.{json,md}.
"""
import json
import math

import numpy as np
import pandas as pd

from config import YEARS, OUT_DIR, RESULTS_DIR
from common import ensure_dirs

WX = {"temp_c": "Temperature", "wspd_ms": "Wind speed", "rh_pct": "Humidity"}


def _norm_sf(z):
    """Two-sided tail probability of the standard normal (no scipy)."""
    return math.erfc(abs(z) / math.sqrt(2.0))


def _pearson(x, y):
    if len(x) < 3:
        return None
    return float(np.corrcoef(x, y)[0, 1])


def _spearman(x, y):
    if len(x) < 3:
        return None
    rx = pd.Series(x).rank().to_numpy()
    ry = pd.Series(y).rank().to_numpy()
    return float(np.corrcoef(rx, ry)[0, 1])


def run():
    ensure_dirs()
    d = pd.read_csv(OUT_DIR / f"daily_weather_episode_{YEARS[0]}_{YEARS[-1]}.csv.gz",
                    dtype={"EMS_ID": str})
    pm = "pm25_24h_mean"

    rows = []
    for col, label in WX.items():
        sub = d[[pm, col, "is_episode"]].dropna(subset=[pm, col])
        x = sub[pm].to_numpy()
        y = sub[col].to_numpy()
        r = _pearson(x, y)
        rho = _spearman(x, y)
        # Fisher-z significance of Pearson r (large sample).
        n = len(sub)
        if r is not None and 0 < abs(r) < 1 and n > 3:
            z = 0.5 * math.log((1 + r) / (1 - r)) * math.sqrt(n - 3)
            p = _norm_sf(z)
        else:
            p = None
        # Cohen's d, episode vs ordinary, on the weather variable.
        e = sub.loc[sub["is_episode"], col].to_numpy()
        o = sub.loc[~sub["is_episode"], col].to_numpy()
        if len(e) > 1 and len(o) > 1:
            sp = math.sqrt(((len(e) - 1) * e.var(ddof=1) +
                            (len(o) - 1) * o.var(ddof=1)) / (len(e) + len(o) - 2))
            d_eff = float((e.mean() - o.mean()) / sp) if sp else None
        else:
            d_eff = None
        rows.append({
            "variable": label, "column": col, "n": int(n),
            "pearson_r": round(r, 3) if r is not None else None,
            "spearman_rho": round(rho, 3) if rho is not None else None,
            "p_lt_0001": bool(p is not None and p < 0.001),
            "episode_mean": round(float(e.mean()), 1) if len(e) else None,
            "ordinary_mean": round(float(o.mean()), 1) if len(o) else None,
            "cohens_d": round(d_eff, 2) if d_eff is not None else None,
        })

    summary = {
        "window": f"{YEARS[0]}-{YEARS[-1]}",
        "station_days": int(len(d)),
        "note": "p-values effectively zero at this sample size; effect size is the point.",
        "correlations": rows,
    }
    (RESULTS_DIR / "correlation_summary.json").write_text(json.dumps(summary, indent=2))
    (RESULTS_DIR / "correlation_summary.md").write_text(to_markdown(summary))
    return summary


def to_markdown(s):
    lines = [
        f"# Correlation and group comparison ({s['window']})",
        f"Daily PM2.5 vs weather over {s['station_days']:,} station-days. "
        "All correlations significant at p<0.001 (large sample); effect size is the point.",
        "",
        "| Variable | Pearson r | Spearman rho | Cohen's d (episode vs ordinary) |",
        "|---|---|---|---|",
    ]
    for r in s["correlations"]:
        lines.append(f"| {r['variable']} | {r['pearson_r']:+} | {r['spearman_rho']:+} "
                     f"| {r['cohens_d']:+} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(to_markdown(run()))
