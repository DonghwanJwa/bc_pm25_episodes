# Charts

Reusable figures for the PM2.5 episode project, built with matplotlib. The
figures are meant to be dropped into any document (the working log, a report, or
slides), so each is written as both a raster PNG and a vector SVG.

## What it makes

Running the generator writes six files into `figures/`:

| Figure | Files | Shows |
|---|---|---|
| Episode trend | `episodes_by_year.{png,svg}` | National-threshold episode days per year, 2015-2024 |
| Regional comparison | `episodes_by_region.{png,svg}` | Episode rate and total episode days by BC region |
| Scalability benchmark | `benchmark_pandas_vs_spark.{png,svg}` | pandas vs PySpark wall time and peak memory |

## Data source

The charts read the committed result summaries, not the raw data:

- `cleaning/results/descriptive_summary.json` (by-year and by-region episodes)
- `experiment/results/benchmark.json` (pandas vs PySpark runs)

Because those JSON files are in the repository, the figures rebuild from a fresh
clone without the 32 GB raw dataset. The benchmark figure plots whatever sizes
are present: a single measured size draws paired bars, and more than one size
draws a scaling line per engine.

## Run

```
cd charts
pip install -r requirements.txt
python3 make_charts.py            # build every figure
python3 make_charts.py year       # build one: year | region | benchmark
```

## Reuse notes

- PNG is 200 dpi on a white background for documents. SVG is vector for slides
  or print, or for re-colouring in a vector editor.
- Colours come from the Okabe-Ito palette in `style.py`, which is colourblind
  safe and reads in greyscale. Change the palette or fonts in one place there.
- To drop the baked-in titles (for example when the host document adds its own
  caption), set `SHOW_TITLES = False` in `style.py` and regenerate.

## Files

- `style.py` - palette, matplotlib defaults, and the PNG+SVG save helper
- `data.py` - loads the result JSON files
- `make_charts.py` - one function per figure, plus a small CLI
- `figures/` - generated output
