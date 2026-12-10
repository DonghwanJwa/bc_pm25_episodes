# Join results (2015-2024)
Base: cleaned PM25 (5,627,462 rows, 5,309,829 valid). Left-join on EMS_ID + DATE_PST.

| Weather column | Source | Rows with value | Coverage | Coverage on valid PM2.5 |
|---|---|---|---|---|
| temp_c | TEMP_MEAN.csv | 2,343,398 | 41.64% | 41.15% |
| wspd_ms | WSPD_SCLR.csv | 2,316,290 | 41.16% | 40.61% |
| rh_pct | HUMIDITY.csv | 2,025,487 | 35.99% | 35.68% |

Rows with valid PM2.5 and all three weather values: 1,800,025 (33.9% of valid PM2.5).
