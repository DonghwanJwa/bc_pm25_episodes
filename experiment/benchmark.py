"""Compare pandas and PySpark on the same pipeline: result, speed, memory.

For every input size (1, 3, 5, 10 years) and every engine that is installed, this:
  1. runs the engine in its own process (run_one.py),
  2. measures wall-clock time and peak memory of that process AND its children
     (so Spark's JVM is counted too), by sampling RSS a few times a second,
  3. loads the engine's result file.

Then for each size it checks the engines produced the SAME episode table, and
writes a comparison table to results/benchmark.{md,json}.

    python3 benchmark.py                 # all installed engines, sizes 1/3/5/10
    python3 benchmark.py --engines pandas --sizes 1 3
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import psutil

import pipeline_spec as spec

HERE = Path(__file__).resolve().parent


def engine_available(engine):
    if engine == "pandas":
        return True
    if engine == "spark":
        try:
            import pyspark  # noqa: F401
        except Exception:
            return False
        # Spark needs a real JVM. Some platforms ship a `java` stub that exists
        # even with no JDK (e.g. macOS /usr/bin/java), so shutil.which is not
        # enough: actually run "java -version" and require it to succeed. Honour
        # JAVA_HOME when set, which is the portable way to point at a JDK.
        java = "java"
        jh = os.environ.get("JAVA_HOME")
        if jh:
            java = os.path.join(jh, "bin", "java")
        try:
            r = subprocess.run([java, "-version"],
                               capture_output=True, text=True, timeout=30)
        except Exception:
            return False
        return r.returncode == 0
    return False


def _tree_rss_mb(proc):
    """Resident memory of a process plus its children, in MB."""
    total = 0
    try:
        procs = [proc] + proc.children(recursive=True)
        for p in procs:
            try:
                total += p.memory_info().rss
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass
    return total / (1024 * 1024)


def run_once(engine, size):
    """Launch one engine+size, sampling peak memory; return a stats dict."""
    out_csv = spec.OUT_DIR / f"{engine}_{size}.csv"
    spec.OUT_DIR.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, str(HERE / "run_one.py"), engine, str(size), str(out_csv)]

    t0 = time.perf_counter()
    proc = subprocess.Popen(cmd, cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    ps = psutil.Process(proc.pid)
    peak_mb = 0.0
    while proc.poll() is None:
        peak_mb = max(peak_mb, _tree_rss_mb(ps))
        time.sleep(0.05)
    peak_mb = max(peak_mb, _tree_rss_mb(ps))
    out, err = proc.communicate()
    wall_s = time.perf_counter() - t0

    if proc.returncode != 0:
        raise RuntimeError(f"{engine} size {size} failed:\n{err[-2000:]}")

    stats = {}
    for line in out.splitlines():
        if line.startswith("RESULT_JSON "):
            stats = json.loads(line[len("RESULT_JSON "):])
    stats.update(engine=engine, size_years=size,
                 wall_seconds=round(wall_s, 2), peak_memory_mb=round(peak_mb, 1),
                 result_csv=str(out_csv))
    return stats


def results_match(csv_a, csv_b):
    """Compare two engines' episode tables by station-day key.

    The meaningful result is the episode label per station-day, so we join on
    (EMS_ID, date) rather than comparing row positions. Returns (episodes_agree,
    detail): episodes_agree is True when every shared station-day gets the same
    episode label and neither engine has an extra station-day. A couple of
    boundary-only days can appear right at the 18-valid-hours cutoff when a
    duplicate-hour tie-break keeps a different reading; the detail reports them.
    """
    import pandas as pd
    a = pd.read_csv(csv_a, dtype={"EMS_ID": str})
    b = pd.read_csv(csv_b, dtype={"EMS_ID": str})
    m = a.merge(b, on=["EMS_ID", "date"], how="outer",
                suffixes=("_a", "_b"), indicator=True)
    both = m[m["_merge"] == "both"]
    only_a = int((m["_merge"] == "left_only").sum())
    only_b = int((m["_merge"] == "right_only").sum())
    ep_diff = int((both["is_episode_a"] != both["is_episode_b"]).sum())
    episodes_agree = ep_diff == 0 and only_a == 0 and only_b == 0
    detail = (f"{len(both):,} shared station-days, {ep_diff} episode-label diffs, "
              f"{only_a}+{only_b} boundary-only days")
    return episodes_agree, detail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engines", nargs="+", default=["pandas", "spark"])
    ap.add_argument("--sizes", nargs="+", type=int, default=spec.SIZES)
    args = ap.parse_args()

    engines = [e for e in args.engines if engine_available(e)]
    skipped = [e for e in args.engines if e not in engines]
    print(f"Running engines: {engines}" + (f"  (skipped, not installed: {skipped})" if skipped else ""))

    rows = []
    for size in args.sizes:
        for engine in engines:
            print(f"  {engine:7s} {size:2d}yr ...", flush=True)
            rows.append(run_once(engine, size))

    # Compare engines pairwise per size (only meaningful with >=2 engines).
    matches = {}
    if len(engines) >= 2:
        import itertools
        for size in args.sizes:
            for a, b in itertools.combinations(engines, 2):
                ca = next(r["result_csv"] for r in rows if r["engine"] == a and r["size_years"] == size)
                cb = next(r["result_csv"] for r in rows if r["engine"] == b and r["size_years"] == size)
                eq, detail = results_match(ca, cb)
                matches[(size, a, b)] = {"match": eq, "detail": detail}

    spec.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    report = {"engines": engines, "skipped": skipped, "sizes": args.sizes,
              "runs": rows, "result_match": [
                  {"size": s, "a": a, "b": b, **v} for (s, a, b), v in matches.items()]}
    (spec.RESULTS_DIR / "benchmark.json").write_text(json.dumps(report, indent=2))
    (spec.RESULTS_DIR / "benchmark.md").write_text(to_markdown(report))
    print("\n" + to_markdown(report))


def to_markdown(report):
    lines = ["# pandas vs PySpark benchmark", ""]
    if report["skipped"]:
        lines.append(f"Engines not installed, skipped: {', '.join(report['skipped'])}.")
        lines.append("")
    lines += ["| Size (yr) | Engine | Wall s | Peak MB | Station-days | Episode days | Compute s |",
              "|---|---|---|---|---|---|---|"]
    for r in sorted(report["runs"], key=lambda r: (r["size_years"], r["engine"])):
        lines.append(f"| {r['size_years']} | {r['engine']} | {r['wall_seconds']} | "
                     f"{r['peak_memory_mb']} | {r.get('station_days','?'):,} | "
                     f"{r.get('episode_days','?'):,} | {r.get('compute_seconds','?')} |")
    if report["result_match"]:
        lines += ["", "## Result agreement", "| Size | Engines | Episodes match | Detail |",
                  "|---|---|---|---|"]
        for m in report["result_match"]:
            lines.append(f"| {m['size']} | {m['a']} vs {m['b']} | "
                         f"{'yes' if m['match'] else 'NO'} | {m['detail']} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
