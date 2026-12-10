"""The PM2.5 episode pipeline in PySpark (the main pipeline, Task 17).

Same five steps and the SAME rules as pipeline_pandas.py, expressed with the
Spark DataFrame API so the work can be distributed. Reading pipeline_pandas.py
and this side by side shows the identical logic in the two engines.

Requires a working Spark install (pip install pyspark) and a Java runtime
(JDK 17 recommended). Run on its own:
    python3 pipeline_spark.py 10
"""
import sys

import pipeline_spec as spec


def spark_session():
    from pyspark.sql import SparkSession
    return (SparkSession.builder
            .appName("pm25-episodes")
            .master("local[*]")                 # all local cores; the benchmark controls this
            .config("spark.sql.shuffle.partitions", "8")
            .config("spark.ui.showConsoleProgress", "false")
            .getOrCreate())


def run_spark(years, spark=None):
    """Return the daily episode table as a pandas DataFrame (for comparison)."""
    from pyspark.sql import functions as F, Window

    own = spark is None
    if own:
        spark = spark_session()

    paths = [str(p) for p in spec.input_files(years) if p.exists()]

    # 1. LOAD - every column as string, nothing auto-nulled, so the literal "NA"
    # survives exactly like it does in the pandas reader.
    df = (spark.read
          .option("header", True)
          .option("nullValue", "\u0000")        # a value that never occurs
          .csv(paths))
    df = df.select(*[c for c in spec.KEEP_COLS if c in df.columns])

    # 2. PARSE - timestamps, numbers, missing tokens -> null.
    df = df.withColumn("DATE_PST", F.to_timestamp(F.trim("DATE_PST"), "yyyy-MM-dd HH:mm"))
    miss = [t.upper() for t in spec.MISSING_TOKENS]
    for col in ["RAW_VALUE", "ROUNDED_VALUE"]:
        clean_tok = F.when(F.upper(F.trim(F.col(col))).isin(miss), None).otherwise(F.col(col))
        df = df.withColumn(col, clean_tok.cast("double"))

    # 3. CLEAN - negatives impossible -> null; one row per station-hour
    # (prefer a valid reading, then the largest value), matching pandas.
    neg = F.col("RAW_VALUE") < 0
    df = (df.withColumn("RAW_VALUE", F.when(neg, None).otherwise(F.col("RAW_VALUE")))
            .withColumn(spec.VALUE_COL, F.when(neg, None).otherwise(F.col(spec.VALUE_COL))))
    valid = F.col(spec.VALUE_COL).isNotNull()
    w = (Window.partitionBy("EMS_ID", "DATE_PST")
         .orderBy(valid.cast("int").desc(),
                  F.col(spec.VALUE_COL).desc_nulls_last()))
    df = (df.withColumn("_rn", F.row_number().over(w))
            .filter(F.col("_rn") == 1).drop("_rn"))

    # 4. DAILY - 24-hour mean per station, kept only with >= 18 valid hours.
    df = df.withColumn("date", F.to_date("DATE_PST"))
    daily = (df.groupBy("EMS_ID", "date")
             .agg(F.first("STATION_NAME").alias("station_name"),
                  F.first("REGION").alias("region"),
                  F.count(spec.VALUE_COL).alias("n_valid_hours"),
                  F.bround(F.mean(spec.VALUE_COL), 1).alias("pm25_24h_mean"))
             .filter(F.col("n_valid_hours") >= spec.DAILY_MIN_VALID_HOURS))

    # 5. EPISODES - flag days above the national threshold.
    daily = daily.withColumn("is_episode", F.col("pm25_24h_mean") > spec.NATIONAL_THRESHOLD)

    pdf = daily.toPandas().sort_values(["EMS_ID", "date"]).reset_index(drop=True)
    if own:
        spark.stop()
    return pdf


if __name__ == "__main__":
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    result = run_spark(spec.years_for_size(size))
    print(f"spark, {size} year(s): {len(result):,} station-days, "
          f"{int(result['is_episode'].sum()):,} episode days")
