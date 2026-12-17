# Step 4 analysis summary (auto-generated)

Generated: 2026-12-17 07:21 | seed 20261216 | bootstrap 5000 | permutations 10000 | variants run: raw, demeaned, dip_handled
Runtime: 61.9 s

## B1. May dip: window detection and diagnostics

Grid search over candidate windows (start 2026-04-25..2026-05-20, length 7..25 d, negative shift only) minimising RSS of y ~ 1 + t + 1[window] on pooled T1/T2 and each backend. Canonical window = pooled T1 result.

| scope | metric | found | window_start | window_end | n_days | shift | rss_gain |
|---|---|---|---|---|---|---|---|
| pooled | T1 | True | 2026-05-15 | 2026-06-03 | 20.0 | -27.601 | 13632.24 |
| ibm_fez | T1 | True | 2026-05-15 | 2026-05-27 | 13.0 | -38.949 | 18292.16 |
| ibm_kingston | T1 | True | 2026-05-15 | 2026-06-03 | 20.0 | -76.84 | 103641.91 |
| ibm_marrakesh | T1 | False | nan | nan | nan | nan | nan |
| pooled | T2 | True | 2026-05-15 | 2026-06-03 | 20.0 | -15.889 | 4517.63 |
| ibm_fez | T2 | True | 2026-05-15 | 2026-05-27 | 13.0 | -25.797 | 8023.94 |
| ibm_kingston | T2 | True | 2026-05-15 | 2026-06-03 | 20.0 | -40.97 | 29463.72 |
| ibm_marrakesh | T2 | False | nan | nan | nan | nan | nan |

Diagnostics in the canonical window (pre28 = 28 days before window; post28 = 28 days after):

| backend_id | t1_pre28_mean | t1_window_mean | t1_window_change_pct | t2_window_change_pct | readout_window_change_pct | n_days_with_data | qubit_count_min | qubit_count_max | calibration_count_min | calibration_count_max | storm_days_in_window | quiet_days_in_window |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ibm_fez | 144.305833 | 117.223721 | -18.767 | -17.93 | 1.189 | 20 | 156 | 156 | 4 | 6 | 2 | 7 |
| ibm_kingston | 266.438752 | 175.569625 | -34.105 | -27.719 | -14.141 | 20 | 156 | 156 | 4 | 5 | 2 | 7 |
| ibm_marrakesh | 200.200421 | 195.199243 | -2.498 | -3.276 | 12.176 | 20 | 156 | 156 | 5 | 5 | 2 | 7 |

### Variant comparison (trends T1 rows + storm/lag/max|r| for all variants)

| variant | analysis | metric | series | estimate | ci_low | ci_high | p | unit | note |
|---|---|---|---|---|---|---|---|---|---|
| original | trend_per_30d | T1 | ibm_fez | -2.1346 | -3.0117 | -0.9817 | nan | native units per 30 days | step3 primary |
| original | trend_per_30d | T1 | ibm_kingston | -3.012 | -5.2533 | 0.2291 | nan | native units per 30 days | step3 primary |
| original | trend_per_30d | T1 | ibm_marrakesh | -6.0119 | -7.0251 | -5.2755 | nan | native units per 30 days | step3 primary |
| level_shift_dummy | trend_per_30d | T1 | ibm_fez | -2.534 | -3.2364 | -2.0142 | nan | native units per 30 days | level-shift dummy 2026-05-15..2026-06-03 |
| level_shift_dummy | trend_per_30d | T1 | ibm_kingston | -4.8824 | -6.5121 | -3.4015 | nan | native units per 30 days | level-shift dummy 2026-05-15..2026-06-03 |
| level_shift_dummy | trend_per_30d | T1 | ibm_marrakesh | -5.8532 | -6.8527 | -5.1291 | nan | native units per 30 days | level-shift dummy 2026-05-15..2026-06-03 |
| exclude_window | trend_per_30d | T1 | ibm_fez | -2.5977 | -3.2823 | -2.0697 | nan | native units per 30 days | variant=exclude_window |
| exclude_window | trend_per_30d | T1 | ibm_kingston | -4.8867 | -6.5225 | -3.4082 | nan | native units per 30 days | variant=exclude_window |
| exclude_window | trend_per_30d | T1 | ibm_marrakesh | -5.8524 | -6.8553 | -5.1261 | nan | native units per 30 days | variant=exclude_window |
| detrended | trend_per_30d | T1 | ibm_fez | 0.3687 | -0.3221 | 1.4009 | nan | native units per 30 days | variant=detrended |
| detrended | trend_per_30d | T1 | ibm_kingston | 0.263 | -0.4784 | 0.9928 | nan | native units per 30 days | variant=detrended |
| detrended | trend_per_30d | T1 | ibm_marrakesh | -0.0185 | -0.4554 | 0.375 | nan | native units per 30 days | variant=detrended |
| demeaned | trend_per_30d | T1 | ibm_fez | -2.1346 | -2.9874 | -0.9869 | nan | native units per 30 days | variant=demeaned |
| demeaned | trend_per_30d | T1 | ibm_kingston | -3.012 | -5.1936 | 0.2655 | nan | native units per 30 days | variant=demeaned |
| demeaned | trend_per_30d | T1 | ibm_marrakesh | -6.0119 | -7.0226 | -5.3328 | nan | native units per 30 days | variant=demeaned |
| original | storm_contrast_pooled_T1 | T1 | pooled | 2.0196 | -2.2356 | 6.3603 | 0.3354 | % of raw pooled quiet mean | 26 storm / 84 quiet days |
| exclude_window | storm_contrast_pooled_T1 | T1 | pooled | 1.8629 | -2.2909 | 5.8939 | 0.3544 | % of raw pooled quiet mean | 24 storm / 77 quiet days |
| detrended | storm_contrast_pooled_T1 | T1 | pooled | -1.0466 | -2.8163 | 0.5465 | 0.2249 | % of raw pooled quiet mean | 26 storm / 84 quiet days |
| first_diff | storm_contrast_pooled_T1 | T1 | pooled | -1.7857 | -3.8039 | -0.1974 | 0.0348 | % of raw pooled quiet mean per day | 26 storm / 81 quiet days |
| demeaned | storm_contrast_pooled_T1 | T1 | pooled | 1.8154 | -1.4703 | 4.9391 | 0.3235 | % of raw pooled quiet mean | 26 storm / 84 quiet days |
| original | lag7_pooled_T1 | T1 | pooled | 0.1254 | nan | nan | 0.0791 | Pearson r | variant=original |
| original | max_abs_r_72 | T1 | ibm_marrakesh | 0.1738 | nan | nan | nan | |Pearson r| | strongest cell: T1 ibm_marrakesh lag 1 (r=0.1738) |
| exclude_window | lag7_pooled_T1 | T1 | pooled | 0.1472 | nan | nan | 0.0505 | Pearson r | variant=exclude_window |
| exclude_window | max_abs_r_72 | T1 | ibm_fez | 0.1794 | nan | nan | nan | |Pearson r| | strongest cell: T1 ibm_fez lag 5 (r=0.1794) |
| detrended | lag7_pooled_T1 | T1 | pooled | -0.0669 | nan | nan | 0.3504 | Pearson r | variant=detrended |
| detrended | max_abs_r_72 | Readout | ibm_fez | 0.1612 | nan | nan | nan | |Pearson r| | strongest cell: Readout ibm_fez lag 7 (r=-0.1612) |
| first_diff | lag7_pooled_T1 | T1 | pooled | -0.0599 | nan | nan | 0.4078 | Pearson r | variant=first_diff |
| first_diff | max_abs_r_72 | T1 | ibm_kingston | 0.1804 | nan | nan | nan | |Pearson r| | strongest cell: T1 ibm_kingston lag 0 (r=-0.1804) |
| demeaned | lag7_pooled_T1 | T1 | pooled | 0.1148 | nan | nan | 0.1081 | Pearson r | variant=demeaned |
| demeaned | max_abs_r_72 | T1 | ibm_marrakesh | 0.1738 | nan | nan | nan | |Pearson r| | strongest cell: T1 ibm_marrakesh lag 1 (r=0.1738) |
| zscore | lag7_pooled_T1 | T1 | pooled | 0.0986 | nan | nan | 0.1682 | Pearson r | variant=zscore |
| zscore | max_abs_r_72 | T1 | ibm_marrakesh | 0.1738 | nan | nan | nan | |Pearson r| | strongest cell: T1 ibm_marrakesh lag 1 (r=0.1738) |

## B2. Pooled demeaned / z-score / backend fixed effects

| section | variant | metric | value | value_pct_of_raw_quiet_mean | ci_low | ci_high | p | unit | note |
|---|---|---|---|---|---|---|---|---|---|
| storm_pooled | original | T1 | 3.7392 | 2.0196 | -3.9328 | 11.2481 | 0.3313 | native units | pooled daily series; % of raw pooled quiet mean |
| storm_pooled | demeaned | T1 | 3.3613 | 1.8154 | -2.9397 | 9.2734 | 0.3218 | native units | pooled daily series; % of raw pooled quiet mean |
| storm_pooled | zscore | T1 | 0.2023 | nan | -0.1389 | 0.5175 | 0.2782 | SD units | pooled daily series; % of raw pooled quiet mean |
| storm_pooled | original | T2 | 0.9942 | 0.8226 | -3.2217 | 5.236 | 0.6502 | native units | pooled daily series; % of raw pooled quiet mean |
| storm_pooled | demeaned | T2 | 0.3502 | 0.2898 | -3.1834 | 3.6976 | 0.8546 | native units | pooled daily series; % of raw pooled quiet mean |
| storm_pooled | zscore | T2 | 0.0466 | nan | -0.2603 | 0.3367 | 0.784 | SD units | pooled daily series; % of raw pooled quiet mean |
| storm_pooled | original | Readout | 0.0006 | 2.4053 | -0.0006 | 0.0018 | 0.3295 | native units | pooled daily series; % of raw pooled quiet mean |
| storm_pooled | demeaned | Readout | 0.0008 | 3.13 | -0.0004 | 0.002 | 0.1997 | native units | pooled daily series; % of raw pooled quiet mean |
| storm_pooled | zscore | Readout | 0.0874 | nan | -0.1264 | 0.3058 | 0.4456 | SD units | pooled daily series; % of raw pooled quiet mean |
| storm_pooled | original | T2/T1 | -0.006 | -0.9013 | -0.0136 | 0.0024 | 0.1694 | native units | pooled daily series; % of raw pooled quiet mean |
| storm_pooled | demeaned | T2/T1 | -0.0084 | -1.2674 | -0.0155 | -0.0007 | 0.0379 | native units | pooled daily series; % of raw pooled quiet mean |
| storm_pooled | zscore | T2/T1 | -0.2231 | nan | -0.4522 | 0.0156 | 0.0701 | SD units | pooled daily series; % of raw pooled quiet mean |
| backend_fe | fe | T1 | 3.652 | 1.9721 | -5.2448 | 10.9886 | 0.1685 | native units | OLS y ~ storm + backend FE (fez reference); CI day-level circular block bootstrap (b=7, 2000 reps) |
| backend_fe | fe | T2 | 0.5935 | 0.4911 | -4.1746 | 4.6916 | 0.7178 | native units | OLS y ~ storm + backend FE (fez reference); CI day-level circular block bootstrap (b=7, 2000 reps) |
| backend_fe | fe | Readout | 0.0007 | 2.5088 | -0.0005 | 0.002 | 0.2894 | native units | OLS y ~ storm + backend FE (fez reference); CI day-level circular block bootstrap (b=7, 2000 reps) |
| backend_fe | fe | T2/T1 | -0.0077 | -1.1609 | -0.0151 | 0.0006 | 0.1012 | native units | OLS y ~ storm + backend FE (fez reference); CI day-level circular block bootstrap (b=7, 2000 reps) |

Reporting composition (days by number of backends reporting):

| band | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| all | 9 | 4 | 14 | 211 |
| missing | 5 | 1 | 0 | 30 |
| quiet | 3 | 1 | 7 | 76 |
| storm | 0 | 2 | 1 | 23 |
| unsettled | 1 | 0 | 6 | 82 |

Lag-7 pooled T1 by variant:

| variant | value | p | note |
|---|---|---|---|
| original | 0.1254 | 0.0791 | lag 7 days, Kp levels |
| demeaned | 0.1148 | 0.1081 | lag 7 days, Kp levels |
| zscore | 0.0986 | 0.1682 | lag 7 days, Kp levels |

## B3. Autocorrelation-aware p-values (storm contrasts, 16 tests)

- raw: BH q<0.05 counts: perm 0, circshift 0, block-perm 0; min p_perm=0.0285, min p_circshift=0.0630, min p_blockperm=0.0384.
- demeaned: BH q<0.05 counts: perm 0, circshift 0, block-perm 0; min p_perm=0.0275, min p_circshift=0.0630, min p_blockperm=0.0384.
- dip_handled: BH q<0.05 counts: perm 0, circshift 0, block-perm 0; min p_perm=0.0427, min p_circshift=0.0924, min p_blockperm=0.0396.

Raw-variant full 16-test storm family:

| metric | series | pct_diff | ci_low_pct | ci_high_pct | perm_p | p_circshift | p_blockperm | bh_q_perm | bh_q_circshift | bh_q_blockperm |
|---|---|---|---|---|---|---|---|---|---|---|
| T1 | ibm_fez | 1.264 | -2.886 | 5.35 | 0.582 | 0.6092 | 0.6093 | 0.7164 | 0.7498 | 0.75 |
| T1 | ibm_kingston | 0.98 | -3.689 | 5.358 | 0.7096 | 0.6092 | 0.7353 | 0.7569 | 0.7498 | 0.7843 |
| T1 | ibm_marrakesh | 3.816 | -0.032 | 7.435 | 0.0828 | 0.2857 | 0.0988 | 0.4416 | 0.7498 | 0.6527 |
| T1 | pooled | 2.02 | -2.191 | 6.289 | 0.3356 | 0.374 | 0.349 | 0.5691 | 0.7498 | 0.6901 |
| T2 | ibm_fez | 0.544 | -2.568 | 3.472 | 0.7703 | 0.7605 | 0.7928 | 0.7703 | 0.7605 | 0.7928 |
| T2 | ibm_kingston | -2.376 | -6.177 | 1.116 | 0.2736 | 0.3529 | 0.3309 | 0.5691 | 0.7498 | 0.6901 |
| T2 | ibm_marrakesh | 4.648 | -0.976 | 9.816 | 0.1164 | 0.3824 | 0.1224 | 0.4656 | 0.7498 | 0.6527 |
| T2 | pooled | 0.823 | -2.645 | 4.371 | 0.6563 | 0.7143 | 0.6565 | 0.7501 | 0.7605 | 0.7503 |
| Readout | ibm_fez | 9.002 | -0.426 | 18.1 | 0.0604 | 0.437 | 0.3149 | 0.4416 | 0.7498 | 0.6901 |
| Readout | ibm_kingston | 3.659 | -4.446 | 11.908 | 0.3849 | 0.521 | 0.4235 | 0.5691 | 0.7498 | 0.6901 |
| Readout | ibm_marrakesh | -3.554 | -9.679 | 2.295 | 0.3088 | 0.4916 | 0.3965 | 0.5691 | 0.7498 | 0.6901 |
| Readout | pooled | 2.405 | -1.833 | 6.725 | 0.3114 | 0.5336 | 0.4745 | 0.5691 | 0.7498 | 0.6901 |
| T2/T1 | ibm_fez | -0.696 | -2.087 | 0.772 | 0.3913 | 0.5 | 0.4484 | 0.5691 | 0.7498 | 0.6901 |
| T2/T1 | ibm_kingston | -3.442 | -6.082 | -0.577 | 0.0285 | 0.063 | 0.0384 | 0.4416 | 0.7498 | 0.6143 |
| T2/T1 | ibm_marrakesh | 0.775 | -1.896 | 3.282 | 0.544 | 0.6891 | 0.5597 | 0.7164 | 0.7605 | 0.7463 |
| T2/T1 | pooled | -0.901 | -2.103 | 0.358 | 0.1725 | 0.1933 | 0.2086 | 0.5519 | 0.7498 | 0.6901 |

Pairs with nominal p<0.05 in any family (raw):

| metric | series | pct_diff | perm_p | p_circshift | p_blockperm | bh_q_perm | bh_q_circshift | bh_q_blockperm |
|---|---|---|---|---|---|---|---|---|
| T2/T1 | ibm_kingston | -3.442 | 0.0285 | 0.063 | 0.0384 | 0.4416 | 0.7498 | 0.6143 |

### Lag correlations with circular-shift Kp null (72 cells per variant)

- raw: q_circshift_72<0.05: 0 of 72; q_pearson<0.05: 0; strongest cell T1 ibm_marrakesh lag 1 r=0.174 (p=0.0156, p_circshift=0.0798, q_circshift=0.875); smallest p_circshift T1 ibm_marrakesh lag 1 p=0.0798 (q=0.875).
- demeaned: q_circshift_72<0.05: 0 of 72; q_pearson<0.05: 0; strongest cell T1 ibm_marrakesh lag 1 r=0.174 (p=0.0156, p_circshift=0.0798, q_circshift=0.829); smallest p_circshift T1 ibm_marrakesh lag 1 p=0.0798 (q=0.829).
- dip_handled: q_circshift_72<0.05: 0 of 72; q_pearson<0.05: 0; strongest cell T1 ibm_fez lag 5 r=0.179 (p=0.0179, p_circshift=0.0966, q_circshift=0.662); smallest p_circshift T1 ibm_fez lag 5 p=0.0966 (q=0.662).

Raw variant lag rows with nominal p<0.05 (Pearson or circshift):

| metric | series | lag_days | n_pairs | pearson_r | pearson_ci_low | pearson_ci_high | pearson_p | bh_q_pearson | p_circshift | q_circshift_72 |
|---|---|---|---|---|---|---|---|---|---|---|
| T1 | ibm_marrakesh | 0 | 194 | 0.1677 | -0.0075 | 0.3265 | 0.0195 | 0.1806 | 0.1261 | 0.8746 |
| T2 | ibm_marrakesh | 0 | 194 | 0.1563 | 0.0008 | 0.3081 | 0.0295 | 0.3809 | 0.1639 | 0.8746 |
| T1 | ibm_marrakesh | 1 | 193 | 0.1738 | 0.014 | 0.334 | 0.0156 | 0.1806 | 0.0798 | 0.8746 |
| T2 | ibm_marrakesh | 1 | 193 | 0.1503 | -0.0003 | 0.3038 | 0.0369 | 0.3809 | 0.1723 | 0.8746 |
| T1 | ibm_marrakesh | 2 | 193 | 0.1641 | 0.0092 | 0.3188 | 0.0226 | 0.1806 | 0.1471 | 0.8746 |
| Readout | ibm_marrakesh | 5 | 193 | -0.1517 | -0.2654 | -0.0186 | 0.0352 | 0.349 | 0.1261 | 0.8746 |
| Readout | ibm_marrakesh | 7 | 193 | -0.1662 | -0.3016 | -0.0273 | 0.0209 | 0.349 | 0.0966 | 0.8746 |

## B4. Max-statistic placebo distribution (Kp circular shifts |s|>=14, 211 shifts)

| variant | T_obs_72 | observed_cell | n_shifts | n_ge | p_max_72 | T_obs_pooled_t1 | n_ge_pooled_t1 | p_max_pooled_t1 | p_max_nonwrap_72 | n_shifts_nonwrap | T_shift30_72 | T_shift60_72 | pooled_t1_lag0_r_shift30 | pooled_t1_lag0_r_shift30_nonwrap | pooled_t1_lag0_r_shift60 | pooled_t1_lag0_r_shift60_nonwrap | pooled_t1_lag7_r_shift30 | pooled_t1_lag7_r_shift30_nonwrap | pooled_t1_lag7_r_shift60 | pooled_t1_lag7_r_shift60_nonwrap | q50_T72 | q90_T72 | q95_T72 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| raw | 0.1738 | T1 ibm_marrakesh lag 1 | 211 | 179 | 0.8491 | 0.1254 | 96 | 0.4575 | 1.0 | 211 | 0.2391 | 0.233 | 0.1033 | 0.1329 | -0.0862 | -0.0762 | 0.1537 | 0.1553 | -0.0006 | 0.0416 | 0.2203 | 0.2912 | 0.3017 |
| demeaned | 0.1738 | T1 ibm_marrakesh lag 1 | 211 | 179 | 0.8491 | 0.1148 | 113 | 0.5377 | 1.0 | 211 | 0.2094 | 0.233 | 0.12 | 0.112 | -0.1441 | -0.1021 | 0.169 | 0.1856 | -0.0388 | 0.0311 | 0.214 | 0.2912 | 0.3017 |
| dip_handled | 0.1794 | T1 ibm_fez lag 5 | 211 | 194 | 0.9198 | 0.1472 | 97 | 0.4623 | 1.0 | 211 | 0.2629 | 0.1621 | 0.13 | 0.1697 | 0.0226 | 0.0584 | 0.1558 | 0.1552 | 0.0887 | 0.1509 | 0.2424 | 0.2928 | 0.2982 |

## B5. Snapshot-level qubit panel (blocked)

- q09_daily_qubit_means.csv is truncated at 1,000 rows; no snapshot-level analysis claimed. Export request written to deliverables/analysis/REQUEST_q09_export.md.

## B6. Effect bounds (MDE, TOST)

Pooled storm contrasts (effect % of quiet mean; 95% and 90% bootstrap CIs; SE from 95% CI; MDE at alpha=0.05/80% power; TOST equivalence vs +/-5% and +/-10%):

| metric | effect | ci95_low | ci95_high | ci90_low | ci90_high | se | mde | equiv_margin1 | equiv_margin2 | n_a | n_b |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T1 | 2.02 | -2.191 | 6.289 | -1.5598 | 5.4539 | 2.1633 | 6.0607 | False | True | 26 | 84.0 |
| T2 | 0.823 | -2.645 | 4.371 | -2.2088 | 3.851 | 1.7898 | 5.0144 | True | True | 26 | 84.0 |
| Readout | 2.405 | -1.833 | 6.725 | -1.3336 | 6.0362 | 2.1832 | 6.1164 | False | True | 26 | 84.0 |
| T2/T1 | -0.901 | -2.103 | 0.358 | -1.9251 | 0.1488 | 0.6278 | 1.7589 | True | True | 26 | 84.0 |

Pooled T1 lag correlations (TOST equivalence vs |r|<0.2):

| lag_days | effect | ci95_low | ci95_high | ci90_low | ci90_high | se | mde | equiv_margin1 | n_a |
|---|---|---|---|---|---|---|---|---|---|
| 0.0 | 0.0442 | -0.1598 | 0.2275 | -0.1177 | 0.1975 | 0.0988 | 0.2768 | True | 198 |
| 1.0 | 0.0464 | -0.1271 | 0.2259 | -0.0968 | 0.1926 | 0.0901 | 0.2523 | True | 197 |
| 2.0 | -0.0118 | -0.2081 | 0.1866 | -0.1667 | 0.155 | 0.1007 | 0.2821 | True | 197 |
| 3.0 | -0.01 | -0.1818 | 0.1644 | -0.1497 | 0.1369 | 0.0883 | 0.2474 | True | 198 |
| 5.0 | 0.0941 | -0.0788 | 0.2477 | -0.0526 | 0.2312 | 0.0833 | 0.2334 | False | 197 |
| 7.0 | 0.1254 | -0.0414 | 0.2845 | -0.016 | 0.2632 | 0.0831 | 0.2329 | False | 197 |

Strongest lag cell (raw): T1 ibm_marrakesh lag 1 r=0.174, 90% CI [0.033, 0.309], MDE=0.229, TOST |r|<0.2: False.
Equivalence at |r|<0.2 among 72 raw lag cells: 33 of 72.

Pooled storm contrasts under demeaned:

| metric | effect | ci90_low | ci90_high | mde | equiv_margin1 | equiv_margin2 | n_a | n_b |
|---|---|---|---|---|---|---|---|---|
| T1 | 1.8154 | -0.9177 | 4.4622 | 4.6127 | True | True | 26 | 84.0 |
| T2 | 0.2898 | -2.0126 | 2.5497 | 3.9177 | True | True | 26 | 84.0 |
| Readout | 3.13 | -0.7953 | 6.8874 | 6.538 | False | True | 26 | 84.0 |
| T2/T1 | -1.2674 | -2.1924 | -0.3052 | 1.5966 | True | True | 26 | 84.0 |

Pooled storm contrasts under dip_handled:

| metric | effect | ci90_low | ci90_high | mde | equiv_margin1 | equiv_margin2 | n_a | n_b |
|---|---|---|---|---|---|---|---|---|
| T1 | 1.8629 | -1.5566 | 5.2085 | 5.7451 | False | True | 24 | 77.0 |
| T2 | 0.7047 | -2.2529 | 3.6698 | 4.998 | True | True | 24 | 77.0 |
| Readout | 1.5214 | -1.7462 | 4.8655 | 5.5828 | True | True | 24 | 77.0 |
| T2/T1 | -0.8889 | -1.8635 | 0.1395 | 1.6918 | True | True | 24 | 77.0 |

## B7. Independent pre-trend baseline (-21..-8 days)

Valid-cluster counts (raw):

| metric | series | n_onsets_total | n_valid_clusters | n_baseline_overlap_dip | avg_baseline_days |
|---|---|---|---|---|---|
| T1 | ibm_fez | 17 | 16 | 2 | 11.0 |
| T1 | ibm_kingston | 17 | 14 | 2 | 10.93 |
| T1 | ibm_marrakesh | 17 | 16 | 2 | 10.94 |
| T1 | pooled | 17 | 16 | 2 | 11.06 |
| T2 | ibm_fez | 17 | 16 | 2 | 11.0 |
| T2 | ibm_kingston | 17 | 14 | 2 | 10.93 |
| T2 | ibm_marrakesh | 17 | 16 | 2 | 10.94 |
| T2 | pooled | 17 | 16 | 2 | 11.06 |

Independent-baseline event study, pooled series (selected offsets):

| metric | offset_day | n_events | mean_rel_change_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|---|---|
| T1 | -1 | 16 | 3.511 | -0.953 | 8.746 |
| T1 | 0 | 16 | 3.414 | -2.879 | 9.775 |
| T1 | 1 | 16 | 5.385 | -0.756 | 11.607 |
| T1 | 3 | 14 | 4.048 | -2.125 | 10.074 |
| T1 | 7 | 15 | 5.761 | -1.126 | 12.743 |
| T2 | -1 | 16 | 2.455 | -1.346 | 6.559 |
| T2 | 0 | 16 | 2.94 | -2.308 | 8.296 |
| T2 | 1 | 16 | 5.041 | 0.003 | 10.916 |
| T2 | 3 | 14 | 3.534 | -1.337 | 8.161 |
| T2 | 7 | 15 | 5.308 | -1.247 | 11.333 |

- 2 of 16 raw pooled baseline windows overlap the canonical May dip (June onsets); those baselines are contaminated by the dip, which inflates apparent storm-day changes. The dip_handled variant excludes dip days from both baseline and event windows.

Step 3 primary-baseline comparison (pooled):

| metric | offset_day | n_events | mean_rel_change_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|---|---|
| T1 | -1 | 16 | 0.401 | -1.422 | 2.942 |
| T1 | 0 | 16 | 0.376 | -4.607 | 5.634 |
| T1 | 1 | 16 | 2.379 | -2.559 | 7.907 |
| T1 | 3 | 14 | 0.694 | -4.05 | 4.804 |
| T1 | 7 | 15 | 2.64 | -3.4 | 8.834 |
| T2 | -1 | 16 | -0.171 | -2.179 | 2.36 |
| T2 | 0 | 16 | 0.412 | -4.294 | 5.613 |
| T2 | 1 | 16 | 2.567 | -2.503 | 8.321 |
| T2 | 3 | 14 | 0.931 | -3.556 | 4.595 |
| T2 | 7 | 15 | 2.473 | -3.471 | 8.711 |

Independent-baseline event study under dip_handled, pooled series (selected offsets):

| metric | offset_day | n_events | mean_rel_change_pct | ci_low_pct | ci_high_pct |
|---|---|---|---|---|---|
| T1 | -1 | 14 | 0.688 | -2.565 | 4.253 |
| T1 | 0 | 13 | 2.339 | -3.549 | 8.568 |
| T1 | 1 | 13 | 5.123 | -0.039 | 11.089 |
| T1 | 3 | 11 | 3.122 | -0.498 | 6.8 |
| T1 | 7 | 12 | 6.607 | 0.484 | 13.496 |
| T2 | -1 | 14 | 0.26 | -2.741 | 3.443 |
| T2 | 0 | 13 | 2.751 | -2.334 | 8.807 |
| T2 | 1 | 13 | 5.076 | 0.829 | 10.849 |
| T2 | 3 | 11 | 3.194 | -0.057 | 6.31 |
| T2 | 7 | 12 | 6.623 | 1.766 | 12.831 |

## B8. Block-length sensitivity

| statistic | circular_b14 | circular_b3 | circular_b7 | politis_white_auto | primary_step3_block_b7 | primary_step3_stratified_day_bootstrap | stationary_b7 |
|---|---|---|---|---|---|---|---|
| lag7_pooled_T1 | 0.125 [-0.044, 0.287] | 0.125 [-0.047, 0.292] | 0.125 [-0.043, 0.279] | 0.125 [-0.049, 0.298] | 0.125 [-0.041, 0.284] | nan | 0.125 [-0.044, 0.289] |
| storm_contrast_pooled_T1 | 2.02 [-2.287, 5.803] | 2.02 [-2.639, 6.635] | 2.02 [-2.949, 6.478] | 2.02 [-2.507, 5.412] | nan | 2.02 [-2.191, 6.289] | 2.02 [-2.639, 5.962] |
| trend_per_30d_T1_ibm_fez | -2.135 [-3.208, -0.663] | -2.135 [-2.799, -1.379] | -2.135 [-2.971, -1.058] | -2.135 [-3.199, -0.709] | -2.135 [-3.012, -0.982] | nan | -2.135 [-3.08, -0.862] |
| trend_per_30d_T1_ibm_kingston | -3.012 [-5.731, 1.524] | -3.012 [-4.707, -0.943] | -3.012 [-5.256, 0.071] | -3.012 [-6.117, 2.397] | -3.012 [-5.253, 0.229] | nan | -3.012 [-5.527, 0.814] |
| trend_per_30d_T1_ibm_marrakesh | -6.012 [-7.648, -5.132] | -6.012 [-6.707, -5.452] | -6.012 [-7.037, -5.322] | -6.012 [-8.378, -4.846] | -6.012 [-7.025, -5.276] | nan | -6.012 [-7.372, -5.2] |

Block lengths used by method: {'circular_block': array([ 3,  7, 14]), 'politis_white_auto': array([21, 14, 20, 26]), 'primary_step3_block_b7': array([7]), 'primary_step3_stratified_day_bootstrap': array([0]), 'stationary_b7': array([7])}

PW notes:
- storm_contrast_pooled_T1: b=21; Politis-White (2004, corrected 2009) CB auto length on pooled T1: b=21 d (20.70); SB length 18.08, mhat=11, M=21, n=229
- lag7_pooled_T1: b=21; Politis-White (2004, corrected 2009) CB auto length on pooled T1: b=21 d (20.70); SB length 18.08, mhat=11, M=21, n=229
- trend_per_30d_T1_ibm_fez: b=14; Politis-White CB auto on ibm_fez T1: b=14 d (14.44); SB 12.61, mhat=8, M=16, n=225
- trend_per_30d_T1_ibm_kingston: b=20; Politis-White CB auto on ibm_kingston T1: b=20 d (19.97); SB 17.44, mhat=13, M=20, n=216
- trend_per_30d_T1_ibm_marrakesh: b=26; Politis-White CB auto on ibm_marrakesh T1: b=26 d (26.38); SB 23.05, mhat=20, M=20, n=224

Block-length sensitivity under demeaned:

| statistic | circular_b14 | circular_b3 | circular_b7 | politis_white_auto | stationary_b7 |
|---|---|---|---|---|---|
| lag7_pooled_T1 | 0.115 [-0.061, 0.286] | 0.115 [-0.065, 0.286] | 0.115 [-0.064, 0.272] | 0.115 [-0.066, 0.301] | 0.115 [-0.059, 0.285] |
| storm_contrast_pooled_T1 | 1.815 [-2.212, 5.065] | 1.815 [-2.236, 5.717] | 1.815 [-2.626, 5.588] | 1.815 [-2.363, 4.776] | 1.815 [-2.343, 5.262] |
| trend_per_30d_T1_ibm_fez | -2.135 [-3.208, -0.663] | -2.135 [-2.799, -1.379] | -2.135 [-2.971, -1.058] | -2.135 [-3.199, -0.709] | -2.135 [-3.08, -0.862] |
| trend_per_30d_T1_ibm_kingston | -3.012 [-5.731, 1.524] | -3.012 [-4.707, -0.943] | -3.012 [-5.256, 0.071] | -3.012 [-6.117, 2.397] | -3.012 [-5.527, 0.814] |
| trend_per_30d_T1_ibm_marrakesh | -6.012 [-7.648, -5.132] | -6.012 [-6.707, -5.452] | -6.012 [-7.037, -5.322] | -6.012 [-8.378, -4.846] | -6.012 [-7.372, -5.2] |

Block-length sensitivity under dip_handled:

| statistic | circular_b14 | circular_b3 | circular_b7 | politis_white_auto | stationary_b7 |
|---|---|---|---|---|---|
| lag7_pooled_T1 | 0.147 [-0.036, 0.309] | 0.147 [-0.016, 0.304] | 0.147 [-0.022, 0.298] | 0.147 [-0.055, 0.313] | 0.147 [-0.024, 0.306] |
| storm_contrast_pooled_T1 | 1.863 [-2.028, 5.227] | 1.863 [-2.528, 6.101] | 1.863 [-2.566, 5.676] | 1.863 [-2.046, 4.744] | 1.863 [-2.408, 5.32] |
| trend_per_30d_T1_ibm_fez | -2.598 [-3.533, -2.038] | -2.598 [-3.132, -2.136] | -2.598 [-3.271, -2.088] | -2.598 [-3.896, -1.936] | -2.598 [-3.395, -2.04] |
| trend_per_30d_T1_ibm_kingston | -4.887 [-6.973, -2.926] | -4.887 [-6.091, -3.702] | -4.887 [-6.481, -3.392] | -4.887 [-7.541, -2.481] | -4.887 [-6.701, -3.162] |
| trend_per_30d_T1_ibm_marrakesh | -5.852 [-7.385, -4.934] | -5.852 [-6.539, -5.272] | -5.852 [-6.876, -5.134] | -5.852 [-8.018, -4.667] | -5.852 [-7.127, -5.034] |

## C5. Health Index sensitivity

| scheme | normalisation | backend_id | health_index | rank | composite_raw |
|---|---|---|---|---|---|
| baseline_0.4_0.3_0.3 | ratio_index | ibm_fez | 68.195 | 3 | 0.682 |
| baseline_0.4_0.3_0.3 | ratio_index | ibm_kingston | 100.0 | 1 | 1.0 |
| baseline_0.4_0.3_0.3 | ratio_index | ibm_marrakesh | 72.032 | 2 | 0.72 |
| equal_0.333_0.333_0.333 | ratio_index | ibm_fez | 69.495 | 3 | 0.695 |
| equal_0.333_0.333_0.333 | ratio_index | ibm_kingston | 100.0 | 1 | 1.0 |
| equal_0.333_0.333_0.333 | ratio_index | ibm_marrakesh | 71.577 | 2 | 0.716 |
| t1_heavy_0.6_0.2_0.2 | ratio_index | ibm_fez | 64.295 | 3 | 0.643 |
| t1_heavy_0.6_0.2_0.2 | ratio_index | ibm_kingston | 100.0 | 1 | 1.0 |
| t1_heavy_0.6_0.2_0.2 | ratio_index | ibm_marrakesh | 73.398 | 2 | 0.734 |
| readout_heavy_0.2_0.2_0.6 | ratio_index | ibm_fez | 77.534 | 2 | 0.775 |
| readout_heavy_0.2_0.2_0.6 | ratio_index | ibm_kingston | 100.0 | 1 | 1.0 |
| readout_heavy_0.2_0.2_0.6 | ratio_index | ibm_marrakesh | 71.318 | 3 | 0.713 |
| zscore_baseline_0.4_0.3_0.3 | zscore_rescaled | ibm_fez | 0.0 | 3 | -0.628 |
| zscore_baseline_0.4_0.3_0.3 | zscore_rescaled | ibm_kingston | 100.0 | 1 | 1.231 |
| zscore_baseline_0.4_0.3_0.3 | zscore_rescaled | ibm_marrakesh | 1.39 | 2 | -0.602 |
| zscore_equal_0.333_0.333_0.333 | zscore_rescaled | ibm_fez | 4.976 | 2 | -0.567 |
| zscore_equal_0.333_0.333_0.333 | zscore_rescaled | ibm_kingston | 100.0 | 1 | 1.227 |
| zscore_equal_0.333_0.333_0.333 | zscore_rescaled | ibm_marrakesh | 0.0 | 3 | -0.661 |

Baseline check:

- baseline (0.4/0.3/0.3, ratio index) = {'ibm_fez': 68.2, 'ibm_kingston': 100.0, 'ibm_marrakesh': 72.0} (expected fez 68.2, kingston 100.0, marrakesh 72.0)

## Notes

- Percentages for non-raw variants express native-unit differences relative to the raw-series pooled quiet mean (raw sample); for raw they equal step3's % of quiet mean.
- B1 handling variants: level-shift dummy (trends only), window exclusion, 30-day centred rolling-median detrending, first differences; canonical dip window 2026-05-15..2026-06-03 from pooled T1 grid search.
- B2 demeaned removes each backend's mean over covered days (z-score divides by backend SD); backend FE model y ~ storm + backend FE on storm/quiet backend-days; CI by day-level circular block bootstrap (b=7).
- B3 circshift p: storm/quiet labels rolled through all 237 non-zero circular calendar shifts; block permutation: 10,000 permutations of 34 seven-day calendar blocks; q values over 16-test storm family; lag q_circshift over 72-cell family.
- B4 shifts s in 14..224 (211 circular shifts, |s|>=14); non-wrapping sensitivity shifts the series without calendar wrap (overlap shrinks with s, so its max-statistic null is inflated and is reported only as a diagnostic, not for inference); observed T_obs = max |r| over 72 cells.
- B6 MDE = (1.959964+0.841621)*SE with SE = (CI95_high-CI95_low)/(2*1.959964); TOST uses 90% bootstrap CI vs margins.
- B7 baseline days must be known quiet/unsettled days in -21..-8 with data, excluding storm days; at least 3 baseline days per cluster. For raw, two June baseline windows overlap the May dip; see n_baseline_overlap_dip and the dip_handled variant.
- B8 storm-contrast CI sensitivity uses paired day bootstrap (value + band resampled together); step3 primary storm CI is a stratified day bootstrap, shown as a separate reference row. PW automatic length = translation of reference R b.star() (flat-top kernel, corrected per Patton et al. 2009).
- See CSV outputs for full tables; B5 data re-export is BLOCKED pending q09 snapshot-level export.
