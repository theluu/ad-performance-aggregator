# Benchmark

Input: `ad_data.csv`, 1,043,304,870 bytes, 26,843,544 data rows, 50 campaigns, 0 malformed rows.
Machine: Intel Core i7-9750H (6 cores / 12 threads), 16 GB RAM, macOS (Darwin 24.6, x86_64), Python 3.15.2.
Command: `scripts/benchmark.sh data/ad_data.csv 1 4 8` (wraps `/usr/bin/time -l`).

| Workers | Wall time | CPU (user) | Peak RSS (largest process) |
|--------:|----------:|-----------:|---------------------------:|
| 1       | 105.8 s   | 93.5 s     | 21.0 MB                    |
| 4       | 36.4 s    | 119.9 s    | 22.1 MB                    |
| 8       | 24.2 s    | 154.5 s    | 22.0 MB                    |

Notes
- Memory is constant: the file is streamed line by line in byte ranges and only 50 running totals are kept.
  `time -l` reports the largest single process, so total usage is roughly `workers x ~22 MB`.
- Scaling is sub-linear past the physical core count (hyper-threads) and bounded by CPython per-row parsing cost
  (~2.2 us/row for a bare `split` loop; validation adds ~1.2 us/row).

## Correctness cross-check
Totals for all 50 campaigns were recomputed independently with `awk` and the two top-10 lists were re-ranked
with exact `fractions.Fraction` arithmetic in a separate script. Campaign ids, order and every column of
`results/top10_ctr.csv` and `results/top10_cpa.csv` matched.
The dataset's campaigns are statistically very close (CTR about 0.0275, CPA about 19.3), so ranking on exact
fractions rather than floats or rounded values matters here.
