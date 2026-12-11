# BC PM2.5 Episode Detection and Scalability Experiment

A reproducible, step-by-step workflow that detects elevated PM2.5 pollution
episodes in British Columbia from hourly air-quality data, and evaluates how an
identical hourly processing workflow scales across growing input sizes.

The dataset itself is not included in this repository. It is large and public,
so this README explains how to download it and where to put it.

## Research questions

1. How often and where do elevated PM2.5 episodes occur in BC over 2015 to 2024,
   under a fixed national threshold (27 ug/m3) and under a station-relative 95th
   percentile.
2. How do episode days relate to weather (temperature, wind speed, humidity) and
   to season and hour of day.
3. How does the same hourly processing workflow scale as the input grows,
   comparing a single-machine pandas implementation with a PySpark implementation.

## Repository layout

```
bc_pm25_episodes/
├── cleaning/            # data preparation, episode detection, analysis (steps 1-14)
│   ├── config.py            # all parameters: window, thresholds, paths, data resolver
│   ├── common.py
│   ├── run_all.py           # run the whole cleaning pipeline
│   ├── step1_load_filter.py … step14_correlation.py
│   ├── requirements.txt
│   ├── results/             # summary.json / summary.md per step (small, committed)
│   └── output/              # large cleaned data (git-ignored, regenerable)
├── experiment/          # big-data scalability experiment (pandas vs PySpark)
│   ├── pipeline_spec.py     # shared rules both engines read
│   ├── pipeline_pandas.py   # pandas baseline
│   ├── pipeline_spark.py    # PySpark version
│   ├── benchmark.py         # runs both engines, compares result / speed / memory
│   ├── run_one.py
│   ├── results/             # benchmark.json / benchmark.md
│   └── output/              # per-run result CSVs (git-ignored)
├── charts/              # figures for the write-up (matplotlib, PNG + SVG)
│   ├── make_charts.py       # Section XX figures from the result summaries
│   ├── episode_timeseries.py, episode_refinements.py   # trend + refinement charts
│   ├── style.py, data.py    # shared palette/defaults and data loader
│   └── figures/             # generated PNG + SVG
├── data/                # raw dataset (NOT included, git-ignored) — you download it
└── README.md
```

See [`cleaning/README.md`](cleaning/README.md),
[`experiment/README.md`](experiment/README.md) and
[`charts/README.md`](charts/README.md) for the details of each part.

| Directory | Role | Output |
|---|---|---|
| `cleaning/` | Data prep, episode detection and analysis (steps 1-14) | cleaned data in `output/` (git-ignored), summaries in `results/` |
| `experiment/` | Scalability experiment, pandas vs PySpark | `experiment/results/benchmark.{json,md}` |
| `charts/` | Figures for the write-up (matplotlib, PNG + SVG) | images in `charts/figures/` |
| `data/` | Raw dataset you download | — (git-ignored) |

## Data (download it yourself)

The raw data is the British Columbia hourly air-quality archive. It is not
committed here (about 32 GB), so download it from the public source:

- Open Government dataset page:
  https://open.canada.ca/data/en/dataset/77eeadf4-0c19-48bf-a47a-fa9eef01f409
- Direct FTP (anonymous):
  `ftp://ftp.env.gov.bc.ca/pub/outgoing/AIR/AnnualSummary/`

Place the yearly folders so the layout is:

```
data/AnnualSummary/<year>/<PARAM>.csv
# for example
data/AnnualSummary/2015/PM25.csv
data/AnnualSummary/2015/TEMP_MEAN.csv
data/AnnualSummary/2015/WSPD_SCLR.csv
data/AnnualSummary/2015/HUMIDITY.csv
```

For the full workflow you need `PM25` and the three weather files
(`TEMP_MEAN`, `WSPD_SCLR`, `HUMIDITY`) for the years 2015 to 2024. The station
metadata file `bc_air_monitoring_stations.csv` and `AQHI` are optional extras.

`config.py` finds the data automatically if it sits at the project root in
`data/AnnualSummary`, or in any parent folder. To keep the data somewhere else,
point to it with an environment variable:

```
export BC_AIR_DATA=/path/to/data/AnnualSummary
```

The data is released under an open government licence that permits reuse with
attribution, and contains environmental measurements only (no personal data).

## Setup

- Python 3.9 or newer (developed on 3.14).
- Install the libraries:

```
pip install -r cleaning/requirements.txt
```

The cleaning and analysis pipeline uses only pandas and numpy. No internet
access and no credentials are needed once the data is in place.

## Run the cleaning and analysis pipeline

```
cd cleaning
python3 run_all.py              # clean every parameter, write cleaned data + results
python3 run_all.py --no-save    # results only, skip the large cleaned CSVs
python3 run_all.py --save-steps # also keep each step as a checkpoint
```

Steps 6 to 14 (join, daily mean, labels, threshold and percentile detection,
agreement, descriptive statistics, association, correlation) are separate
scripts run after `run_all.py`. The summary numbers land in
`cleaning/results/`, and the large cleaned data stays local under
`cleaning/output/`.

## Scalability experiment

`experiment/` runs the same PM2.5 episode pipeline in two engines and compares
them on result correctness, speed and memory across 1, 3, 5 and 10 year input
slices.

```
cd experiment
python3 benchmark.py            # benchmarks every engine that is installed
```

The pandas baseline runs with the libraries above. The PySpark side is optional
and needs a JDK (17 or newer) and `pip install pyspark`. If no Java runtime is
visible, `benchmark.py` skips Spark and benchmarks pandas alone. See
[`experiment/README.md`](experiment/README.md) for the Java and `JAVA_HOME`
notes.

Both pipelines are in place. The benchmark here was run on a single machine in
local mode, so treat the scalability numbers as a single-machine snapshot rather
than a cluster result.

## What is and is not committed

Committed: all source code, the per-step result summaries under `results/`, and
the documentation.

Not committed (git-ignored): the raw `data/`, the large regenerable outputs
under `cleaning/output/` and `experiment/output/`, `backups/`, Python caches and
OS files. See [`.gitignore`](.gitignore).

## Status

- Data preparation and cleaning: complete.
- Episode detection (national threshold and station percentile), agreement,
  descriptive statistics, weather association and correlation: complete.
- Scalability experiment: both pipelines in place; benchmark run on a single
  machine (full multi-size sweep still to come).
- Visualization and the figures in `charts/`: complete.
- Interpretation and the final report: in progress.

## Authors

Two-person group project for a Big Data Analytics course. See the commit history
for contributors.
