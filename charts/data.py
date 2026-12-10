"""Load the figures' input from the committed result files.

These JSON summaries live in the repository (cleaning/results and
experiment/results), so the charts rebuild from a fresh clone without the raw
32 GB dataset. Nothing here reads the raw CSVs.
"""
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent   # PM25_Episodes/
DESCRIPTIVE = PROJECT_ROOT / "cleaning" / "results" / "descriptive_summary.json"
BENCHMARK = PROJECT_ROOT / "experiment" / "results" / "benchmark.json"


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def episodes_by_year():
    """List of year rows sorted by year: year, station_days, episode_days, episode_pct."""
    d = _load(DESCRIPTIVE)
    return sorted(d["years"], key=lambda r: r["year"]), d["window"], d["threshold"]


def episodes_by_region():
    """List of region rows sorted by episode rate (descending)."""
    d = _load(DESCRIPTIVE)
    regions = sorted(d["regions"], key=lambda r: r["episode_pct"], reverse=True)
    return regions, d["window"], d["threshold"]


def benchmark():
    """Benchmark runs grouped by engine, plus the sizes that were measured."""
    d = _load(BENCHMARK)
    sizes = sorted(d["sizes"])
    by_engine = {}
    for r in d["runs"]:
        by_engine.setdefault(r["engine"], {})[r["size_years"]] = r
    return by_engine, sizes
