"""Run ONE engine on ONE input size and save its result.

Kept as a separate process so the benchmark can measure each run's time and peak
memory cleanly, with no leftover state from a previous engine. Not usually run by
hand - benchmark.py launches it.

    python3 run_one.py pandas 10 output/pandas_10.csv
"""
import json
import sys
import time

import pipeline_spec as spec


def main():
    engine, size, out_path = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    years = spec.years_for_size(size)

    t0 = time.perf_counter()
    if engine == "pandas":
        from pipeline_pandas import run_pandas
        result = run_pandas(years)
    elif engine == "spark":
        from pipeline_spark import run_spark
        result = run_spark(years)
    else:
        raise SystemExit(f"unknown engine: {engine}")
    compute_s = time.perf_counter() - t0

    # Canonical columns and order, so two engines' files are byte-comparable.
    cols = ["EMS_ID", "date", "n_valid_hours", "pm25_24h_mean", "is_episode"]
    result = result[cols].sort_values(["EMS_ID", "date"]).reset_index(drop=True)
    spec.OUT_DIR.mkdir(parents=True, exist_ok=True)
    result.to_csv(out_path, index=False)

    stats = {
        "engine": engine,
        "size_years": size,
        "station_days": int(len(result)),
        "episode_days": int(result["is_episode"].sum()),
        "compute_seconds": round(compute_s, 2),
    }
    print("RESULT_JSON " + json.dumps(stats))


if __name__ == "__main__":
    main()
