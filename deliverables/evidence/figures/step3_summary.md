# Step 3 analysis summary (auto-generated)

Generated: 2026-12-17 04:29 | seed 20261216 | bootstrap 2000 (block 7 d) | permutations 10000
Runtime: 133.6 s

## Headline recomputation

- Storm (n=26 days with data) vs quiet (n=84 days with data) pooled daily T1: 188.89 vs 185.15 µs, +2.02% (95% bootstrap CI -2.19 to +6.29%, day-level permutation p=0.336, Hedges g=0.215). Dashboard backend-day definition gives +2.20% (189.25 vs 185.18 µs).
- Storm days: 26 in 17 clusters; 202 Kp days total (26 storm / 87 quiet / 89 unsettled).
- Strongest pooled T1~Kp lag: 7 d, r=0.125 (95% CI -0.041 to 0.284, BH q=0.343).
- Strongest correlation anywhere: T1 / ibm_marrakesh lag 1 d, r=0.174 (95% CI 0.014 to 0.334, BH q=0.181).
- FDR-significant lag correlations (BH q<0.05): 0 of 72 tests.
- Storm-vs-quiet tests: 16 tests; FDR-significant: 0; nominal p<0.05 only: 1 (T2/T1 ibm_kingston -3.44%, p=0.028, q=0.442).
- Dashboard replication: 33 of 36 rows match within stated estimator/rounding tolerance; 2 not recomputable from exports.

## Per-backend descriptives (row-weighted)

| backend_id | days_observed | backend_days | weighted_avg_t1_us | weighted_avg_t2_us | t2_t1_ratio_weighted |
|---|---|---|---|---|---|
| ibm_fez | 225 | 225 | 135.1953 | 98.6915 | 0.73 |
| ibm_kingston | 216 | 216 | 239.308 | 158.163 | 0.6609 |
| ibm_marrakesh | 224 | 224 | 182.1839 | 107.0315 | 0.5875 |

## Qubit dispersion

| backend_id | n_qubits | t1_qubit_median | t1_qubit_min | t1_qubit_max | t2t1_qubit_median |
|---|---|---|---|---|---|
| ibm_fez | 156 | 135.668 | 14.592 | 266.278 | 0.8088 |
| ibm_kingston | 156 | 247.431 | 49.302 | 338.647 | 0.646 |
| ibm_marrakesh | 156 | 180.894 | 6.762 | 328.878 | 0.5687 |

## Event study (cluster onsets, T1, pooled)

| offset_day | n_events | mean_rel_change_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|---|
| -7.0 | 16.0 | 0.108 | -4.28 | 3.654 |
| -6.0 | 15.0 | -0.087 | -1.47 | 1.247 |
| -5.0 | 16.0 | -0.694 | -1.511 | 0.204 |
| -4.0 | 16.0 | -0.827 | -3.103 | 0.682 |
| -3.0 | 15.0 | -0.285 | -1.32 | 0.817 |
| -2.0 | 15.0 | -0.619 | -1.73 | 0.371 |
| -1.0 | 16.0 | 0.401 | -1.422 | 2.942 |
| 0.0 | 16.0 | 0.376 | -4.607 | 5.634 |
| 1.0 | 16.0 | 2.379 | -2.559 | 7.907 |
| 2.0 | 15.0 | 1.041 | -3.646 | 4.799 |
| 3.0 | 14.0 | 0.694 | -4.05 | 4.804 |
| 4.0 | 16.0 | -0.653 | -5.025 | 3.242 |
| 5.0 | 16.0 | -0.331 | -4.587 | 3.52 |
| 6.0 | 16.0 | 1.266 | -4.773 | 7.213 |
| 7.0 | 15.0 | 2.64 | -3.4 | 8.834 |

## Warnings / interpretation notes

- Observational design; no causal claims. Storm sample is small (26 days in 17 clusters; 16 clusters have a valid >=3-day known non-storm baseline).
- Daily series are serially correlated; CIs use circular moving-block bootstrap (7-day blocks); p-values are uncorrected unless labelled BH.
- Shared weather induces cross-backend dependence; storm/quiet tests permute whole days, not backend-days.
- Kp ends 2026-09-25; all space-weather inference is limited to 2026-03-01..2026-09-25.
- Placebo (Kp shifted +30 d) reaches r=0.13, similar to the strongest real lag; lag-7 estimates are sensitive to estimator (weighted/max-Kp/min-5-snapshots raise it to r~0.17-0.18, nominal p<0.05) and none survives FDR.
- Per-backend T1 trends are negative (fez, marrakesh CIs exclude 0; kingston CI includes 0); observational only, no attribution.
- `rows with T2 > 2x T1` and the row-level std card cannot be recomputed from the aggregate exports.
- q09 qubit-day export is truncated (1,000 rows); no qubit-day trend analysis is claimed.
