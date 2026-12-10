"""Generate the Section XX figures with matplotlib.

Each function builds one figure from the committed result summaries and returns
the saved file paths. `main()` builds all of them into charts/figures/ as PNG
(for documents) and SVG (vector). Run:

    python3 make_charts.py            # build every figure
    python3 make_charts.py year       # build one by name: year | region | benchmark
"""
import sys

import matplotlib.pyplot as plt

import data
import style


def _bar_labels(ax, bars, values, fmt, pad, vertical=True):
    """Write a value at the end of each bar."""
    for bar, v in zip(bars, values):
        if vertical:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + pad,
                    fmt(v), ha="center", va="bottom", fontsize=9, color=style.INK)
        else:
            ax.text(bar.get_width() + pad, bar.get_y() + bar.get_height() / 2,
                    fmt(v), ha="left", va="center", fontsize=9, color=style.INK)


# A. Episode trend: episode days per year ------------------------------------
def chart_year():
    rows, window, thr = data.episodes_by_year()
    years = [r["year"] for r in rows]
    eps = [r["episode_days"] for r in rows]

    fig, ax = plt.subplots(figsize=(7.4, 4.2))
    bars = ax.bar(years, eps, color=style.PRIMARY, width=0.72, zorder=3)
    _bar_labels(ax, bars, eps, lambda v: f"{v:,}", max(eps) * 0.012)

    ax.set_ylabel("Episode days")
    ax.set_xticks(years)
    ax.set_ylim(0, max(eps) * 1.14)
    ax.grid(axis="x", visible=False)
    style.despine(ax)

    fig.tight_layout(rect=(0, 0, 1, 0.82))
    style.fig_title(fig, f"BC PM2.5 episode days by year ({window})",
                    f"Episode day = 24-hour mean above the national {thr} ug/m3 level.")
    return style.save_fig(fig, "episodes_by_year")


# B. Regional comparison: episode rate and total days ------------------------
def chart_region():
    rows, window, thr = data.episodes_by_region()
    names = [r["region"] for r in rows]
    pct = [r["episode_pct"] for r in rows]
    days = [r["episode_days"] for r in rows]
    y = range(len(names))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 5.2), sharey=True)

    b1 = ax1.barh(y, pct, color=style.PRIMARY, height=0.68, zorder=3)
    _bar_labels(ax1, b1, pct, lambda v: f"{v:.2f}%", max(pct) * 0.02, vertical=False)
    ax1.set_xlabel("Episode rate (% of station-days)")
    ax1.set_xlim(0, max(pct) * 1.18)
    ax1.invert_yaxis()
    ax1.set_yticks(list(y))
    ax1.set_yticklabels(names)
    ax1.grid(axis="y", visible=False)
    style.despine(ax1)

    b2 = ax2.barh(y, days, color=style.PALETTE["vermillion"], height=0.68, zorder=3)
    _bar_labels(ax2, b2, days, lambda v: f"{v:,}", max(days) * 0.02, vertical=False)
    ax2.set_xlabel("Total episode days")
    ax2.set_xlim(0, max(days) * 1.16)
    ax2.grid(axis="y", visible=False)
    style.despine(ax2, keep=("bottom",))

    fig.tight_layout(rect=(0, 0, 1, 0.80))
    if style.SHOW_TITLES:
        ax1.set_title("Per-station risk", loc="left", pad=6, fontsize=11.5)
        ax2.set_title("Total burden", loc="left", pad=6, fontsize=11.5)
    style.fig_title(fig, f"PM2.5 episodes by BC region ({window})",
                    "Interior and north rank highest by rate. Lower Mainland has "
                    "the most episode days overall from its many stations.")
    return style.save_fig(fig, "episodes_by_region")


# C. Benchmark: pandas vs PySpark time and memory ----------------------------
def chart_benchmark():
    by_engine, sizes = data.benchmark()
    engines = [e for e in ("pandas", "spark") if e in by_engine]
    label = {"pandas": "pandas", "spark": "PySpark"}
    colour = {"pandas": style.PAIR[0], "spark": style.PAIR[1]}

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.8, 4.9))
    panels = [(ax1, "wall_seconds", "Wall-clock time (s)", lambda v: f"{v:.2f}"),
              (ax2, "peak_memory_mb", "Peak memory (MB)", lambda v: f"{v:,.0f}")]

    single = len(sizes) == 1
    for ax, key, ylab, fmt in panels:
        if single:
            s = sizes[0]
            vals = [by_engine[e][s][key] for e in engines]
            bars = ax.bar([label[e] for e in engines], vals,
                          color=[colour[e] for e in engines], width=0.56, zorder=3)
            _bar_labels(ax, bars, vals, fmt, max(vals) * 0.012)
            ax.set_ylim(0, max(vals) * 1.16)
            ax.grid(axis="x", visible=False)
        else:
            for e in engines:
                vals = [by_engine[e][s][key] for s in sizes]
                ax.plot(sizes, vals, marker="o", markersize=7, linewidth=2,
                        color=colour[e], label=label[e], zorder=3)
            ax.set_xlabel("Input size (years)")
            ax.set_xticks(sizes)
            ax.legend()
        ax.set_ylabel(ylab)
        style.despine(ax)

    size_note = (f"{sizes[0]}-year slice" if single
                 else f"{sizes[0]} to {sizes[-1]}-year slices")
    fig.tight_layout(rect=(0, 0, 1, 0.82))
    style.fig_title(fig, "pandas vs PySpark on the PM2.5 episode pipeline",
                    f"Same workload, one machine in local mode, {size_note}. "
                    "Lower is better on both panels.")
    return style.save_fig(fig, "benchmark_pandas_vs_spark")


BUILDERS = {"year": chart_year, "region": chart_region, "benchmark": chart_benchmark}


def main(argv):
    style.apply_style()
    names = argv or list(BUILDERS)
    for name in names:
        if name not in BUILDERS:
            print(f"unknown chart: {name} (choose from {', '.join(BUILDERS)})")
            continue
        for p in BUILDERS[name]():
            print(f"wrote {p}")


if __name__ == "__main__":
    main(sys.argv[1:])
