# pandas vs PySpark benchmark

| Size (yr) | Engine | Wall s | Peak MB | Station-days | Episode days | Compute s |
|---|---|---|---|---|---|---|
| 1 | pandas | 0.87 | 226.8 | 23,491 | 157 | 0.78 |
| 1 | spark | 5.87 | 1081.5 | 23,491 | 157 | 5.38 |

## Result agreement
| Size | Engines | Episodes match | Detail |
|---|---|---|---|
| 1 | pandas vs spark | yes | 23,491 shared station-days, 0 episode-label diffs, 0+0 boundary-only days |
