# BC air-quality cleaning pipeline

Reproducible, step-by-step cleaning for the PM2.5 and weather parameters used in
this project. Anyone who runs it on the same raw data gets the same results.

## Requirements

- Python 3.9+
- pandas, numpy  (`pip install -r requirements.txt`)

No internet access and no credentials are needed. The pipeline reads the raw
`data/AnnualSummary/<year>/<PARAM>.csv` files. The dataset lives at the project
root in `data/` (`PM25_Episodes/data/AnnualSummary`). It is ~32 GB, so it is
git-ignored and is NOT committed; download it from the FTP source in Section I
of the project doc and place it there. `config.py` finds it automatically by
looking in the project and its parent folders; to use a copy elsewhere:

```
export BC_AIR_DATA=/path/to/data/AnnualSummary
```

Generated outputs (`cleaning/output/`), `backups/` and `data/` are git-ignored.

## Run

```
cd cleaning
python3 run_all.py              # clean every parameter, save cleaned CSVs + results
python3 run_all.py --save-steps # also keep each step's output as a checkpoint
python3 run_all.py --no-save    # results only, do not write the large cleaned CSVs
```

`--save-steps` writes a pickle after every step (`output/<PARAM>__01_loaded.pkl` ...
`__05_clean.pkl`) so you can resume or inspect any stage.

Results are written to `results/summary.json` and `results/summary.md` (these are
the numbers meant to be copied into the project Google Doc). Cleaned data stays
local under `output/`.

## Source files

`config.py` and `common.py` are shared settings and IO helpers. `run_all.py`
runs steps 1 to 5 for every parameter; steps 6 to 14 are PM2.5 analysis scripts
run after it, each standalone (`python3 step2_parse_types.py PM25`). Cleaned data
(`*.csv.gz`) and step checkpoints (`*.pkl`) go to `output/` (git-ignored);
summaries (`*_summary.{json,md}`) go to `results/` (committed). The year suffix
`_2015_2024` is shortened to `*` below.

| Script | Role | Writes |
|---|---|---|
| `config.py` | Window, parameters, thresholds, paths, data resolver | — |
| `common.py` | Shared IO helpers (load/save checkpoints, output dirs) | — |
| `run_all.py` | Run steps 1-5 for every parameter | `<PARAM>_clean_*.csv.gz`, `results/summary.{json,md}` |
| `step1_load_filter.py` | Load the 2015-2024 CSVs, keep needed columns (Task 3) | `output/<PARAM>__01_loaded.pkl` |
| `step2_parse_types.py` | Parse timestamp, cast numbers, `NA` → null (Task 7) | `__02_parsed.pkl` |
| `step3_missing_report.py` | Measure missing rate, flag valid rows, keep gaps (Task 4) | `__03_missing.pkl` |
| `step4_dedup.py` | One record per (EMS_ID, DATE_PST) (Task 5) | `__04_dedup.pkl` |
| `step5_outliers.py` | Mark negatives invalid except temperature, keep highs (Task 6) | `__05_clean.pkl` |
| `step6_join.py` | Left-join PM2.5 with weather on station-hour (Task 8) | `joined_*.csv.gz`, `join_summary.*` |
| `step7_daily_mean.py` | 24-hour mean per station, kept at >= 18 valid hours (Task 9) | `pm25_daily_*.csv.gz`, `daily_summary.*` |
| `step8_labels.py` | Add season and hour-of-day labels (Task 10) | `pm25_labeled_*.csv.gz`, `labels_summary.*` |
| `step9_threshold.py` | National 27 ug/m3 episode detection (Task 11) | `pm25_episodes_*`, `episodes_by_station_*`, `episodes_summary.*` |
| `step10_percentile.py` | Station P95 relative episode detection (Task 12) | `pm25_pctl_episodes_*`, `station_percentiles_*`, `percentile_summary.*` |
| `step11_agreement.py` | Compare the two episode definitions (Task 13) | `episode_agreement_*`, `agreement_summary.*` |
| `step12_descriptive.py` | Episodes by region and by year (Task 14) | `region_summary_*`, `year_summary_*`, `descriptive_summary.*` |
| `step13_association.py` | Episodes vs weather, season and hour (Task 15) | `daily_weather_episode_*`, `association_summary.*` |
| `step14_correlation.py` | Correlation and effect size (Task 16) | `correlation_summary.*` |
| `episode_criteria_test.py` | Supplementary test of persistence and seasonal z-score definitions | prints a summary (no file) |

The task numbers are the documentation labels in the Google Doc. The execution
order is the logical one (types are parsed before gaps are measured).

## What gets cleaned

Set in `config.py`:

- Window: 2015-2024 (weather files end at 2024).
- Parameters: PM25, TEMP_MEAN, WSPD_SCLR, HUMIDITY.
- Negatives are marked invalid for PM25, WSPD_SCLR and HUMIDITY, and kept for
  TEMP_MEAN (temperature can be below zero).
- Missing is never imputed. `NA` becomes null and null rows are flagged, not
  filled, so aggregates skip them.

## Decisions worth knowing

- Missing values are stored as the literal string `NA` in the raw files, not as
  blanks. Step 2 converts them so step 3 measures them correctly.
- Duplicate rule keeps the max valid reading per station-hour (conservative for
  episode detection). Change it in `step4_dedup.py` if you prefer mean or first.
