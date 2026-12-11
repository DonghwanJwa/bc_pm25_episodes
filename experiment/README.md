# Big-data experiment: pandas vs PySpark

Runs the **same PM2.5 episode pipeline** in two engines and compares them on
**result correctness, speed, and memory** across growing input sizes. This is
Tasks 17 (PySpark, main), 18 (pandas, comparison baseline), and 19 (scalability
benchmark).

## The workload (identical in both engines)

```
raw hourly PM2.5  ->  parse + clean  ->  24-hour mean per station  ->  flag episode days
```

The rules live in one place, [`pipeline_spec.py`](pipeline_spec.py), so only the
engine differs:

- [`pipeline_pandas.py`](pipeline_pandas.py) — the baseline, written to be read:
  five small steps (`load → parse → clean → daily → episodes`).
- [`pipeline_spark.py`](pipeline_spark.py) — the same five steps with the Spark
  DataFrame API. Read them side by side to see the identical logic.

## Run

```
cd experiment
python3 pipeline_pandas.py 10      # run one engine on 10 years
python3 benchmark.py               # compare every installed engine, sizes 1/3/5/10
```

`benchmark.py` runs each engine in its own process, samples peak memory of that
process **and its children** (so Spark's JVM is counted), times it, then checks
the engines produced the **same** episode table. Output goes to
`results/benchmark.md` and `results/benchmark.json`.

## Requirements

- pandas side: `pandas`, `numpy`, `psutil` (already used by this project).
- PySpark side: `pip install pyspark` **and a JDK (17 or newer)**. Spark finds
  the JVM through `java` on the `PATH` or the `JAVA_HOME` environment variable;
  if `java -version` does not run, `benchmark.py` skips Spark and benchmarks
  pandas alone (no error).

  Install a JDK with your platform's package manager, then make sure it is
  visible. For example on macOS with Homebrew (its `openjdk` is keg-only, so set
  `JAVA_HOME` rather than relying on `PATH`):

  ```
  brew install openjdk@17
  export JAVA_HOME="$(brew --prefix openjdk@17)/libexec/openjdk.jdk/Contents/Home"
  ```

  On Linux a distro JDK (for example `apt install openjdk-17-jdk`) is usually on
  the `PATH` already; otherwise point `JAVA_HOME` at it the same way.

## What to expect

- **Result:** both engines must produce an identical episode table. The pandas
  pipeline already matches the project's cleaning pipeline (10-year run: 220,965
  station-days, 4,281 episode days).
- **Speed:** pandas is fast on small inputs (no startup cost); Spark pays a fixed
  startup overhead but parallelises, so it closes the gap on larger inputs.
- **Memory:** pandas holds everything in RAM, so peak memory grows with the input
  (≈0.2 GB at 1 year to ≈1.5 GB at 10 years here); Spark streams partitions and
  can spill to disk, so its peak is meant to stay flatter as data grows.

The point of the experiment is to show that trade-off with numbers on this
dataset.

## Files

| File | Role | Output |
|---|---|---|
| `pipeline_spec.py` | Shared config both engines read: paths, columns, rules, thresholds, input sizes | — |
| `pipeline_pandas.py` | pandas pipeline (Task 18), the readable five-step baseline | daily episode table (saved by `run_one.py`) |
| `pipeline_spark.py` | PySpark pipeline (Task 17), same five steps in the DataFrame API | daily episode table (saved by `run_one.py`) |
| `run_one.py` | Run one engine on one size (used by the benchmark) | `output/<engine>_<size>.csv` (git-ignored) |
| `benchmark.py` | Run every engine/size, measure time + memory, compare the episode tables (Task 19) | `results/benchmark.{json,md}` |
