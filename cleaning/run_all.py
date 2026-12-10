"""Run the whole cleaning pipeline for every parameter and write the results.

    python3 run_all.py            # clean all params, save cleaned CSVs + results
    python3 run_all.py --no-save  # same, but skip writing the big cleaned CSVs

Results (the only thing meant to leave this folder) go to results/summary.json
and results/summary.md. Cleaned data stays local under output/.
"""
import argparse
import datetime as dt
import json

from config import PARAMS, YEARS, OUT_DIR, RESULTS_DIR
from common import ensure_dirs, save_inter
import step1_load_filter as s1
import step2_parse_types as s2
import step3_missing_report as s3
import step4_dedup as s4
import step5_outliers as s5


def clean_param(param, cfg, save_clean=True, save_steps=False):
    steps = []

    def checkpoint(df, tag):
        if save_steps:
            save_inter(df, param, tag)   # fast pandas pickle under output/

    df, r = s1.run(param); steps.append(r); checkpoint(df, "01_loaded")
    df, r = s2.run(df);    steps.append(r); checkpoint(df, "02_parsed")
    df, r = s3.run(df);    steps.append(r); checkpoint(df, "03_missing")
    df, r = s4.run(df);    steps.append(r); checkpoint(df, "04_dedup")
    df, r = s5.run(df, cfg["allow_negative"]); steps.append(r); checkpoint(df, "05_clean")

    if save_clean:
        ensure_dirs()
        out = OUT_DIR / f"{param}_clean_{YEARS[0]}_{YEARS[-1]}.csv.gz"
        df.to_csv(out, index=False, compression="gzip")

    return {
        "param": param,
        "rows_final": int(len(df)),
        "valid_rows": int(df["valid"].sum()),
        "valid_rate_pct": round(100 * float(df["valid"].mean()), 2),
        "steps": steps,
    }


def to_markdown(summary):
    lines = [
        f"# Cleaning pipeline results ({summary['window']})",
        f"Generated {summary['generated']}. Source: local data/AnnualSummary.",
        "",
        "| Parameter | Loaded rows | Missing rate | Duplicates removed | Negatives flagged | Final rows | Valid rate |",
        "|---|---|---|---|---|---|---|",
    ]
    for p in summary["params"]:
        st = {s["step"]: s for s in p["steps"]}
        lines.append(
            f"| {p['param']} | {st['1_load_filter']['rows_loaded']:,} | "
            f"{st['3_missing_report']['missing_rate_pct']}% | "
            f"{st['4_dedup']['duplicates_removed']:,} ({st['4_dedup']['duplicate_rate_pct']}%) | "
            f"{st['5_outliers']['negatives_flagged']:,} | "
            f"{p['rows_final']:,} | {p['valid_rate_pct']}% |"
        )
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-save", action="store_true", help="skip writing cleaned CSVs")
    ap.add_argument("--save-steps", action="store_true",
                    help="also save each step's output as a pickle checkpoint under output/")
    args = ap.parse_args()

    ensure_dirs()
    params = [
        clean_param(p, cfg, save_clean=not args.no_save, save_steps=args.save_steps)
        for p, cfg in PARAMS.items()
    ]
    summary = {
        "window": f"{YEARS[0]}-{YEARS[-1]}",
        "generated": dt.date.today().isoformat(),
        "params": params,
    }
    (RESULTS_DIR / "summary.json").write_text(json.dumps(summary, indent=2))
    (RESULTS_DIR / "summary.md").write_text(to_markdown(summary))
    print(to_markdown(summary))


if __name__ == "__main__":
    main()
