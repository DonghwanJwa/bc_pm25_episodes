"""Step 6 - Air quality and meteorological joining (Task 8).

Left-joins the cleaned PM2.5 table with each cleaned weather parameter on the
station-hour key (EMS_ID, DATE_PST), so every PM2.5 record keeps its row and
gains temperature, wind speed and humidity where a reading exists.

Run cleaning first so the step-5 checkpoints exist:
    python3 run_all.py --save-steps
    python3 step6_join.py
Writes output/joined_<window>.csv.gz and results/join_summary.{json,md}.
"""
import json

from config import (JOIN_KEY, JOIN_VALUE, TARGET, WEATHER_JOIN, YEARS,
                    OUT_DIR, RESULTS_DIR)
from common import ensure_dirs, load_inter


def _load_clean(param):
    """Load a parameter's step-5 cleaned checkpoint."""
    return load_inter(param, "05_clean")


def run():
    ensure_dirs()

    pm = _load_clean(TARGET)[
        ["DATE_PST", "STATION_NAME", "EMS_ID", "REGION", JOIN_VALUE, "valid"]
    ].rename(columns={JOIN_VALUE: "pm25", "valid": "pm25_valid"})
    base_rows = len(pm)
    pm_valid = int(pm["pm25_valid"].sum())

    coverage = {}
    for param, col in WEATHER_JOIN.items():
        w = _load_clean(param)[JOIN_KEY + [JOIN_VALUE]].rename(columns={JOIN_VALUE: col})
        w = w.drop_duplicates(subset=JOIN_KEY)          # safety: one row per station-hour
        pm = pm.merge(w, on=JOIN_KEY, how="left")
        matched = int(pm[col].notna().sum())
        matched_on_valid = int(pm.loc[pm["pm25_valid"], col].notna().sum())
        coverage[col] = {
            "source": f"{param}.csv",
            "rows_with_value": matched,
            "coverage_pct": round(100 * matched / base_rows, 2) if base_rows else 0.0,
            "coverage_on_valid_pm25_pct": round(100 * matched_on_valid / pm_valid, 2) if pm_valid else 0.0,
        }

    weather_cols = list(WEATHER_JOIN.values())
    all_weather = pm[weather_cols].notna().all(axis=1)
    complete_rows = int((pm["pm25_valid"] & all_weather).sum())

    out = OUT_DIR / f"joined_{YEARS[0]}_{YEARS[-1]}.csv.gz"
    pm.to_csv(out, index=False, compression="gzip")

    summary = {
        "window": f"{YEARS[0]}-{YEARS[-1]}",
        "join_key": JOIN_KEY,
        "base": TARGET,
        "base_rows": base_rows,
        "base_valid_rows": pm_valid,
        "coverage": coverage,
        "complete_rows_all_four_valid": complete_rows,
        "complete_rate_pct": round(100 * complete_rows / pm_valid, 2) if pm_valid else 0.0,
        "output": str(out.relative_to(OUT_DIR.parent)),
    }
    (RESULTS_DIR / "join_summary.json").write_text(json.dumps(summary, indent=2))
    (RESULTS_DIR / "join_summary.md").write_text(to_markdown(summary))
    return summary


def to_markdown(s):
    lines = [
        f"# Join results ({s['window']})",
        f"Base: cleaned {s['base']} ({s['base_rows']:,} rows, {s['base_valid_rows']:,} valid). "
        f"Left-join on {' + '.join(s['join_key'])}.",
        "",
        "| Weather column | Source | Rows with value | Coverage | Coverage on valid PM2.5 |",
        "|---|---|---|---|---|",
    ]
    for col, c in s["coverage"].items():
        lines.append(
            f"| {col} | {c['source']} | {c['rows_with_value']:,} | "
            f"{c['coverage_pct']}% | {c['coverage_on_valid_pm25_pct']}% |"
        )
    lines += [
        "",
        f"Rows with valid PM2.5 and all three weather values: "
        f"{s['complete_rows_all_four_valid']:,} ({s['complete_rate_pct']}% of valid PM2.5).",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    print(to_markdown(run()))
