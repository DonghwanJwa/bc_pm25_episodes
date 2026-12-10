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

## Steps (run in this order)

Each step is a standalone script that reads the previous step's output from
`output/` and writes the next one, so you can run them one at a time
(`python3 step2_parse_types.py PM25`) or all at once with `run_all.py`.

| Script | Does | Project task |
|---|---|---|
| `step1_load_filter.py` | Load the parameter's 2015-2024 CSVs, keep needed columns | 3 Filtering |
| `step2_parse_types.py` | Parse timestamp, cast numbers, turn `NA` into real null | 7 Type parsing |
| `step3_missing_report.py` | Measure missing rate, flag valid rows, keep gaps | 4 Missing handling |
| `step4_dedup.py` | One record per (EMS_ID, DATE_PST) | 5 Duplicate resolution |
| `step5_outliers.py` | Mark negatives invalid (except temperature), keep real highs | 6 Outlier/negative |

The execution order is the logical one (types are parsed before gaps are
measured). The task numbers above are the documentation labels in the Google Doc.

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
