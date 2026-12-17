# Quantalytics — Fact Sheet (evidence snapshot 2026-12-16)

**Status:** Step 3 complete (2026-12-17) — compiled from the direct Databricks exports (Q00–Q10) and the Power BI PDF export received on 2026-12-16. Independent statistical recomputation, figures and tables are in `deliverables/evidence/figures/` (script `deliverables/analysis/step3_analysis.py`, seed 20261216); all dashboard values previously marked "recomputation pending" are verified in §5 and §7. Every number below has an evidence file in `deliverables/evidence/`.

## Snapshot metadata

| Item | Value | Source |
|---|---|---|
| Captured at (UTC) | `2026-12-16T00:19:41.639Z` | `inbox/q00_capture.csv` |
| Captured by (Databricks user) | `l242610@lhr.nu.edu.pk` | `inbox/q00_capture.csv` |
| Code snapshot | `dd51b48` (`chore/pause-ibm-schedule`) | repo |
| Power BI export | `screenshots/Quantalytics_Report_PDF.pdf` (12 pages) | user export |
| Page PNGs (rendered from the PDF) | `screenshots/p1_overview.png` … `p5_about.png` (1992×1152) | rendered |
| Report date filter shown in PDF | 2/24/2026 – 10/21/2026 | PDF pages 1–11 |
| Data Freshness card in PDF | 1,344 h (≈ 56 days) | PDF page 1 |
| IBM data period (Gold) | 2026-02-24 → 2026-10-19 | `q02`, `q03` |
| NOAA archive period (Gold Kp) | 2026-03-01 → 2026-09-25 | `q05_env_gold_coverage.csv` |
| NOAA live F10.7 in Gold | 2026-10-09 → 2026-10-18 (10 days) | `q05_env_gold_coverage.csv` |
| Latest pipeline log | 2026-11-09 15:00 UTC (Silver-to-Gold, incremental) | `q07_silver_logs.csv` |
| Code changes | None (document-only) | — |

## 1. Table inventory and row counts (`q01_row_counts.csv`, `q01_bronze_row_counts.csv`)

| Layer | Table | Rows |
|---|---|---|
| Bronze | `ibm_calibration_raw` | 480,012 |
| Bronze | `noaa_space_weather_raw` | 3,641 |
| Silver | `ibm_qubit_calibration` | 480,012 |
| Silver | `noaa_environment` | 2,546 |
| Silver | `pipeline_execution_logs` | 26 |
| Silver | `quarantined_records` | 0 |
| Gold fact | `fact_qubit_calibration` | 480,012 |
| Gold fact | `fact_environment` | 1,832 |
| Gold fact | `fact_backend_daily` | 665 |
| Gold fact | `fact_pipeline_run` | 25 |
| Gold fact | `fact_quarantine` | 0 |
| Gold dim | `dim_backend` | 3 |
| Gold dim | `dim_qubit` | 468 |
| Gold dim | `dim_date` | 259 |
| Gold dim | `dim_time` | 86,400 |
| Gold dim | `dim_observation_type` | 2 |
| Gold dim | `dim_stage` / `dim_dataset` / `dim_mode` | 3 / 3 / 3 |
| Gold dim | `dim_status` | 2 |
| Gold dim | `dim_error_reason` | 0 |
| Gold views | `vw_noaa_kp_canonical`, `vw_noaa_f107_daily` | views (not counted) |

Reconciliation and differences vs Phase 2 evidence (which recorded IBM 456,612 / NOAA 2,194 at the time):

- IBM grew from 456,612 → **480,012** rows with later incremental loads; Bronze, Silver and Gold all match exactly (full pass-through).
- NOAA Silver **2,546** = archive Kp 1,613 + archive F10.7 209 + live Kp 714 + live F10.7 10 (`q05_env_silver_coverage.csv`). Gold `fact_environment` **1,832** = archive Kp 1,613 + archive F10.7 209 + live F10.7 10 (live Kp excluded by `vw_noaa_kp_canonical`).
- **1,095 Bronze NOAA rows are not yet in Silver**: 3 weekly Raw-to-Bronze loads of 365 rows each (files `20261026T091311Z`, `20261102T113116Z`, `20261109T115516Z`) were logged on 2026-10-26 and 2026-11-09, but Silver NOAA was last run on 2026-10-21 (`q07_silver_logs.csv`). `3,641 − 2,546 = 1,095 = 3 × 365`.
- `fact_pipeline_run` (25) = Silver logs (26) minus the latest Gold audit row (2026-11-09 15:00), which was written after that run built the fact table.

### IBM provenance (`q03_ibm_source_files.csv`)

| Source file | Rows | First timestamp | Last timestamp |
|---|---|---|---|
| `ibm_full_20261009T114215Z.csv` | 422,916 | 2026-02-24 17:38:26Z | 2026-09-25 09:30:01Z |
| `ibm_incremental_20261009T124928Z.csv` | 33,228 | 2026-09-25 12:44:04Z | 2026-10-09 12:31:54Z |
| `ibm_incremental_20261009T134114Z.csv` | 468 | 2026-10-09 12:47:38Z | 2026-10-09 13:05:26Z |
| `ibm_incremental_20261012T103542Z.csv` | 7,488 | 2026-10-09 13:35:01Z | 2026-10-12 10:20:55Z |
| `ibm_incremental_20261019T084343Z.csv` | 15,912 | 2026-10-12 13:29:05Z | 2026-10-19 08:19:57Z |

### NOAA provenance (`q05_env_source_files.csv`)

| Source file | Type | Rows | First timestamp | Last timestamp |
|---|---|---|---|---|
| `noaa_full_20261009T161409Z.jsonl` | Kp archive | 1,613 | 2026-03-01 00:00Z | 2026-09-25 12:00Z |
| `noaa_full_20261009T161409Z.jsonl` | F10.7 archive | 209 | 2026-03-01 00:00Z | 2026-09-25 00:00Z |
| `noaa_incremental_20261012T111103Z.jsonl` | Kp live | 358 | 2026-10-12 05:11Z | 2026-10-12 11:08Z |
| `noaa_incremental_20261012T111103Z.jsonl` | F10.7 live | 3 | 2026-10-09 20:00Z | 2026-10-11 20:00Z |
| `noaa_incremental_20261019T091028Z.jsonl` | Kp live | 356 | 2026-10-19 03:08Z | 2026-10-19 09:03Z |
| `noaa_incremental_20261019T091028Z.jsonl` | F10.7 live | 7 | 2026-10-12 20:00Z | 2026-10-18 20:00Z |

The 3 later Raw-to-Bronze NOAA files (2026-10-26, 2026-11-02, 2026-11-09; 365 rows each) are in Bronze only (see above).

## 2. IBM calibration data (Gold)

Per-backend summary (`q03_backend_summary.csv`, `q03_snapshot_dist.csv`):

| Backend | First date | Last date | Days | Qubits | Rows | T1 null % | T2 null % | Readout null % | Init error null % | Operational true/false/null | Snapshots/day min/avg/max | Days <5 snapshots | Avg T1 (µs) | Avg T2 (µs) | Avg readout error |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ibm_fez | 2026-03-01 | 2026-10-19 | 225 | 156 | 163,020 | 0.03 | 0.46 | 0.00 | 100.0 | 163,020 / 0 / 0 | 1 / 4.64 / 7 | 41 | 135.20 | 98.69 | 2.52% |
| ibm_kingston | 2026-02-24 | 2026-10-19 | 216 | 156 | 157,560 | 0.64 | 0.66 | 0.00 | 100.0 | 157,560 / 0 / 0 | 1 / 4.68 / 7 | 33 | 239.31 | 158.16 | 2.26% |
| ibm_marrakesh | 2026-03-01 | 2026-10-19 | 224 | 156 | 159,432 | 0.27 | 0.39 | 0.00 | 100.0 | 159,432 / 0 / 0 | 1 / 4.56 / 7 | 44 | 182.18 | 107.03 | 3.19% |
| **All** | 2026-02-24 | 2026-10-19 | — | 468 | **480,012** | — | — | 0.00 | 100.0 | 480,012 / 0 / 0 | — | — | 135–239 | — | — |

- Row-weighted overall means: **T1 184.98 µs, T2 120.98 µs, readout error 2.66%** (matches the dashboard cards 184.9 / 121.0 / 2.66% to rounding; the simple mean of the 665 backend-day averages is T1 184.47, T2 120.54 — measure definition to confirm in Step 3).
- Snapshot frequency: 5 snapshots/day dominates (181 / 181 / 178 backend-days for fez / kingston / marrakesh); 6–7 occur rarely; 1–4 occur on 33–44 days per backend (`q03_snapshot_hist.csv`). Max 7 snapshots on a day.
- **`init_error` is NULL in 100% of rows**; `operational` is `true` in 100% of rows (0 false, 0 null). Per-qubit summary (`q06_qubit_summary.csv`): 468 rows, every qubit 100% init-error NULL, 0 operational-false observations.
- Small T1/T2 null rates exist (T1 0.03–0.64%, T2 0.39–0.66%); readout error has no nulls.

## 3. Calendar and space-weather coverage

- IBM coverage grid (`q04_daily_coverage.csv`): 2026-02-24 → 2026-10-19 = **238 calendar days**; 211 days with 3 backends reporting, 18 days with 1–2 backends, 9 days with 0 backends; **665 backend-days** total.
- Dashboard Coverage page uses **240 calendar days** (its filter runs 2/24/2026–10/21/2026, including 2 empty days after the last data), giving 665 / 720 = **92.4%** backend-day coverage and per-backend 93.8% / 90.0% / 93.3% (`93.75%`, `90.0%`, `93.33%`).
- **Kp (Gold canonical, archive only)**: 202 days with data, 2026-03-01 → 2026-09-25, 1,613 rows (201 days × 8 observations + 1 day × 5). Missing 36 of 238 calibration-grid days and **38 of 240 dashboard-window days**:
  - 5 days before the archive starts: 2026-02-24 … 2026-02-28;
  - 7 missing days inside the archive: 2026-05-04, 2026-06-14, 2026-07-16, 2026-08-12, 2026-08-16, 2026-08-17, 2026-08-25;
  - 24 days after the cutoff on the 238-day calibration grid: 2026-09-26 → 2026-10-19;
  - **26 days after 25 September on the 240-day dashboard window: 2026-09-26 → 2026-10-21** (verified: 5 + 7 + 26 = 38 = 240 − 202; the extra 2 days are 20–21 October).
  - Dashboard Kp coverage 202 / 240 = **84.2%**.
- **F10.7 (Gold)**: 219 days with data, 2026-03-01 → 2026-10-18 (archive 209 days 2026-03-01 → 2026-09-25 + live 10 days 2026-10-09 → 2026-10-18). Missing 19 of 238 days: 2026-02-24 → 2026-02-28 (5), 2026-09-26 → 2026-10-08 (13), 2026-10-19 (1). Dashboard F10.7 coverage 219 / 240 = **91.3%**.
- **Live NOAA split in Silver** (`q05_env_silver_coverage.csv`): live Kp = 714 rows on 2 days (2026-10-12, 2026-10-19), minute-level feed, **not in Gold**; live F10.7 = 10 rows on 10 days, **included in Gold** `fact_environment` via the daily view's archive-first ranking.
- **Storm / quiet day definitions (observed, daily max Kp)**: storm day = daily max Kp ≥ 5 → **26 days**; quiet day = daily max Kp < 3 → **87 days**; remaining 89 of the 202 Kp days are unsettled. (Daily mean Kp < 3 would give 165 quiet days — not what the dashboard uses.)
  - Storm days (26): 2026-03-03, 03-13, 03-14, 03-20, 03-21, 03-22, 03-23, 03-25, 04-02, 04-03, 04-18, 04-19, 04-20, 05-05, 05-15, 05-16, 06-05, 06-11, 06-25, 07-04, 07-23, 08-02, 08-08, 08-18, 08-19, 09-08.
- Headline environment stats (`q08_env_daily.csv`, match dashboard cards): avg daily Kp **2.14**, max Kp **7.33**, avg F10.7 **125.41 sfu**, max F10.7 **203 sfu**.
- Backend-day environment columns (`q02_daily_backend.csv`, 665 rows, 229 distinct days, 2026-02-24 → 2026-10-19): `avg_kp` / `max_kp` NULL on 91 backend-days (after 2026-09-25), `avg_f107_solar_flux` NULL on 43 backend-days, `avg_init_error` NULL on all 665. Last non-null Kp = 2026-09-25; last non-null F10.7 = 2026-10-18.

## 4. Pipeline audit (`q07_silver_logs.csv`, `q07_gold_runs.csv`, `q07_quarantine.csv`)

- Silver execution log: **26 rows, all SUCCESS** (0 failures): Raw-to-Bronze 15 (IBM full 3, IBM incremental 5, NOAA full 1, NOAA incremental 6), Bronze-to-Silver 8 (IBM full 4, NOAA full 4), Silver-to-Gold 3 (1 full, 2 incremental). `rows_quarantined = 0` on every row.
- Gold `fact_pipeline_run`: 25 rows, all SUCCESS (0 failures), `rows_updated = 0` on every row.

Key runs:

| When (UTC) | Run | Result evidence |
|---|---|---|
| 2026-10-11 14:50–15:00 | Bronze full loads; Silver full | IBM input 456,612 → inserted 456,612; NOAA input 1,822 → inserted 1,822 |
| 2026-10-12 05:01 | Silver full re-run | IBM 456,612 → inserted 0; NOAA 1,822 → inserted 0 (idempotent replay) |
| 2026-10-12 15:00 | Silver full after new incrementals | IBM 464,100 → inserted 7,488; NOAA 2,183 → inserted 361 |
| 2026-10-21 05:23 | Silver full after new incrementals | IBM 480,012 → inserted 15,912; NOAA 2,546 → inserted 363 |
| 2026-10-24 11:50 | Gold **full** (150 s) | input 482,576; inserted 482,527 = 480,012 + 1,832 + 665 + 18 (audit rows existing at that time) + 0. The 49-row difference is derived rows, not loss: 2,546 NOAA Silver rows project to 1,832 environment rows (−714), while 665 backend-day rows are aggregated from the same 480,012 IBM input rows (+665); net −49 |
| 2026-10-26 15:01 | Gold incremental (window 10-22→10-26, 138 s) | input 3 (logs only); inserted 1,835 = 1,832 env + 3 logs; params say `fact_environment: 1832`, `noaa_rows_aggregated: 0`, `fact_backend_daily: 0` |
| 2026-11-09 15:00 | Gold incremental (window 10-24→11-09, 110 s) | in Silver logs only: input 7; inserted 1,839 = 1,832 env + 7 logs; not yet in Gold `fact_pipeline_run` |

- Idempotency is directly evidenced: the 2026-10-12 05:01 full re-run inserted 0 rows; incremental Silver runs inserted only new rows (7,488; 361; 15,912; 363).
- Audit artifacts confirmed: `rows_updated` is 0 on all 26 logs and 25 Gold fact rows; Gold incremental `rows_inserted` includes 1,832 candidate `fact_environment` rows even though `noaa_rows_aggregated = 0`, and only logs were actually new; the latest Gold audit row (2026-11-09) is missing from `fact_pipeline_run` (25 vs 26).
- **Quarantine has no retained rows**: `silver.quarantined_records` = 0, `gold.fact_quarantine` = 0, `gold.dim_error_reason` = 0, `rows_quarantined` = 0 everywhere. (Phase 2 docs describe 2 QA test rows that were later removed — not verifiable from the current snapshot.)
- Latest Raw-to-Bronze loads (NOAA): 365 rows on 2026-10-26, and two 365-row files on 2026-11-09; IBM had "no files waiting" on those dates. None of those NOAA rows are in Silver yet.
- Databricks usage export (`q10_databricks_usage.csv`, optional): 89 rows, 2026-09-06 → 2026-11-15, columns `usage_date, sku_name, usage_quantity` (no `unit` column — reported error, removed):

| SKU | Rows | Sum of `usage_quantity` |
|---|---|---|
| `GENIE_FREE_USAGE` | 9 | 26.8952 |
| `PREMIUM_ALL_PURPOSE_SERVERLESS_COMPUTE_US_EAST_OHIO` | 10 | 27.8095 |
| `PREMIUM_DATABRICKS_STORAGE_US_EAST_OHIO` | 45 | 4.1459 |
| `PREMIUM_JOBS_SERVERLESS_COMPUTE_US_EAST_OHIO` | 20 | 13.1923 |
| `PREMIUM_SERVERLESS_SQL_COMPUTE_US_EAST_OHIO` | 5 | 15.3103 |

Units are unconfirmed (unit column missing) → treat as FinOps partial evidence only.

## 5. Dashboard PDF cross-check

12 pages, in page order matching the page keys. Values read from the PDF text layer (`Quantalytics_Report_PDF.pdf`) and checked against the exports:

| Card / page | PDF value | Export check |
|---|---|---|
| Calibration Rows (p1) | 480K | 480,012 ✓ |
| Qubits Measured (p1) | 468 | 468 ✓ |
| Avg T1 / Avg T2 / Avg Readout (p1) | 184.9 / 121.0 / 2.66% | 184.98 / 120.98 / 2.66% ✓ (rounding/measure def.) |
| Avg Kp / Max Kp (p3) | 2.14 / 7.33 | 2.14 / 7.33 ✓ |
| Avg F10.7 / Max F10.7 (p3) | 125.4 / 203.0 | 125.41 / 203 ✓ |
| Storm Days (p3, p6) | 26 | 26 (daily max Kp ≥ 5) ✓ |
| Quiet Days (p6) | 87 | 87 (daily max Kp < 3) ✓ |
| Calendar Days / Backend-Days (p11) | 240 / 665 | 240-day filter window (2/24–10/21); 665 rows ✓ |
| Calibration / Kp / F10.7 coverage (p11) | 92.4% / 84.2% / 91.3% | 665/720, 202/240, 219/240 ✓ |
| Pipeline Runs / Success Rate (p4) | 18 / 100.0% | 18 rows with run_date ≤ 2026-10-21 (25 total in fact) ✓; 0 failures ✓ |
| Failed Runs / Quarantined Rows (p4) | (Blank) | 0 / 0 in exports; cards blank in PDF |
| Readout ÷ Init Error (p10) | (Blank) | init_error 100% NULL ✓ |
| Data Freshness (h) (p1) | 1,344 | stale: ≈56 days, consistent with last data 2026-10-19/21 at capture 2026-12-16 |
| T1 storm vs quiet / T1 Storm Impact (p6) | 189.3 vs 185.2 µs; +2.2% | **reproduced** 189.25 vs 185.18 µs; +2.20% (backend-day definition) ✓. Daily-level inference: +2.02% (95% CI −2.19 to +6.29%, p=0.336, g=0.215; not significant) — see §7.3 |
| Correlation · T1 vs Kp; strongest lag; strongest \|r\| (p3, p7) | 0.02; 7 days; 0.13 | **reproduced** 0.0154; lag 7; 0.125 (95% CI −0.041 to 0.284, BH q=0.343) ✓ rounding — see §7.4 |
| Backend Health Index (p5) | kingston 100.0, marrakesh 72.0, fez 68.2 | **reproduced exactly** from the PBIP formula (0.4·T1idx + 0.3·T2idx + 0.3·ROidx) ✓ |
| Rows with T2 > 2×T1 (p10) | 0.4% | **not recomputable** from aggregate exports (needs row-level `fact_qubit_calibration`); treated as dashboard-only |
| T2/T1 ratio (p10) | 0.65 overall; fez 0.73, kingston 0.66, marrakesh 0.59 | **reproduced** (ratio of row-weighted means) ✓ |
| T1 Std Dev / CoV; Readout Error Std Dev (p2) | 83.0 µs / 44.9% / 5.94% | **reproduced** 83.03 µs (pooled population SD), 44.9%, 5.94% ✓ (q03 per-backend n/mean/SD; input STDDEV_SAMP, dashboard STDEV.P) |

PDF render observations: each page carries the "Power BI Desktop" window title; the top navigation labels are truncated ("QPU… Back… Spac…"); the Pipeline page shows "(Blank)" for Failed Runs and Quarantined Rows and truncates "Last Run Finished 2026-10-…". Page headers visible: "Executive Summary" (p06_exec), "Storm Impact & Event Study" (p07_storm), "Lag & Backend Sensitivity" (p08_lag), "Rhythms · Time of Day & Seasonality" (p10_rhythm).

## 6. Evidence file index

| File | Status | Notes |
|---|---|---|
| `inbox/q00_capture.csv` | ✓ | 1 row |
| `inbox/q01_tables.csv`, `q01_columns.csv`, `q01_row_counts.csv` | ✓ | 23 tables/views; 181 column rows; 19 counts |
| `inbox/q01_bronze_row_counts.csv` | ✓ | 2 rows |
| `inbox/q02_daily_backend.csv` | ✓ | 665 rows × 16 cols |
| `inbox/q03_backend_summary.csv`, `q03_snapshot_dist.csv`, `q03_snapshot_hist.csv`, `q03_ibm_source_files.csv` | ✓ | all present |
| `inbox/q04_daily_coverage.csv` | ✓ | 238 rows |
| `inbox/q05_env_gold_coverage.csv`, `q05_env_silver_coverage.csv`, `q05_env_source_files.csv` | ✓ | all present |
| `inbox/q06_qubit_summary.csv` | ✓ | 468 rows |
| `inbox/q07_silver_logs.csv`, `q07_gold_runs.csv`, `q07_quarantine.csv` | ✓ | 26 / 25 / 0 rows |
| `inbox/q08_env_daily.csv` | ✓ | 219 rows |
| `inbox/q09_daily_qubit_means.csv` | ⚠ incomplete | truncated at 1,000 rows (covers 2026-02-24 → 2026-03-03 only); optional item — re-export with full results if qubit-day analysis is wanted |
| `inbox/q10_databricks_usage.csv` | ✓ partial | 89 rows; `usage_quantity` present, `unit` column missing |
| `inbox/errors.md` | blank template | no query errors recorded |
| `screenshots/Quantalytics_Report_PDF.pdf` | ✓ | 12 pages; used in place of 12 PNG captures |
| `screenshots/p*.png` | ✓ | 12 pages rendered at 1992×1152 from the PDF |
| `screenshots/notes.md` | ⚠ partially pre-filled | capture details and defects noted; Power BI capture time/last refresh still "to confirm" (non-blocking) |
| `inbox/author_info.md` | ✓ filled 2026-12-16 | authors, affiliation, emails, course/instructor; page targets confirmed; Phase 3 FinOps scenario reuse approved |
| `analysis/step3_analysis.py` | ✓ | Step 3 script (deterministic, seed 20261216); rerun produces all figures/tables in ~2 min |
| `analysis/make_crops.py` | ✓ | deterministic crop boxes for six dashboard defect close-ups (report Appendix C) |
| `figures/crop_*.png` | ✓ | six defect crops: nav truncation, blank KPI, lag chart, empty scatter, pipeline cards, pipeline visuals |
| `figures/fig1_coverage_timeline.{pdf,png}` … `fig6_qubit_distributions.{pdf,png}` | ✓ | 6 figures, vector PDF + 300 dpi PNG |
| `figures/table_*.csv` | ✓ | 10 result tables (descriptives, monthly, qubits, storm-vs-quiet, lags, event study, robustness, pipeline audit, pipeline evidence, dashboard replication) |
| `figures/step3_summary.md`, `figures/run_log.txt` | ✓ | auto-generated headline summary, seed/reps/runtime log |

## 7. Step 3 independent analysis results (2026-12-17)

**Method.** `deliverables/analysis/step3_analysis.py`: circular moving-block bootstrap (2,000 reps, 7-day blocks), 10,000 day-level permutation tests (whole days permuted so shared weather is respected), BH-FDR within metric families; OLS trends with block-bootstrap CIs; event study with local non-storm baseline. Outputs in `deliverables/evidence/figures/` (`run_log.txt`, `step3_summary.md`, `table_*.csv`, `fig1`–`fig6`).

**7.1 Dashboard replication (`table_dashboard_replication.csv`).** 33 of 36 rows match exactly or within displayed rounding; 2 not recomputable from exports (row-level "T2 > 2×T1" share; Data Freshness); 1 confirmed empty (init-error visuals). All §5 headline cards reproduced (see §5 table).

**7.2 RQ1 — calibration evolution (`table_descriptives.csv`, `table_monthly_means.csv`, `table_qubit_summary.csv`, `fig2`, `fig6`).**
- Per-backend row-weighted means as in §2. Per-qubit median T1: fez 135.7 µs, kingston 247.4 µs, marrakesh 180.9 µs; per-qubit median T2/T1: 0.81 / 0.65 / 0.57.
- T1 linear trend (µs per 30 d, 95% block-bootstrap CI): fez **−2.13** (−3.01 to −0.98), kingston **−3.01** (−5.25 to +0.23), marrakesh **−6.01** (−7.03 to −5.28). T2 trend: fez −0.99, kingston +1.28, marrakesh −4.82 µs/30 d. Readout trend: marrakesh +0.0012/30 d, kingston −0.0006/30 d. Descriptive only (no attribution).
- Qubit spread (per-qubit mean T1, min–max): fez 14.6–266.3 µs, kingston 49.3–338.6 µs, marrakesh 6.8–328.9 µs. Two fez qubits have per-qubit mean T2/T1 > 1.5 (max 6.8); this is a qubit-level quantity and is not comparable to the dashboard's row-level share of T2 > 2×T1 (0.4%), which cannot be recomputed from the exports.

**7.3 RQ3 — storm (daily max Kp ≥ 5) vs quiet (< 3), daily-level estimator (`table_storm_vs_quiet.csv`, `fig3`).** 26 storm vs 84 quiet days with backend data (87 quiet calendar days). Pooled daily T1 **+2.02%** (95% CI −2.19 to +6.29%, permutation p=0.336, Hedges g=0.215); T2 +0.82% (p=0.656); readout +2.41% (p=0.311); T2/T1 −0.90% (p=0.172). Per-backend T1: fez +1.26% (p=0.582), kingston +0.98% (p=0.710), marrakesh +3.82% (p=0.083). **No test survives BH-FDR (0/16)**; only nominal: kingston T2/T1 −3.44% (p=0.028, q=0.44). Dashboard backend-day definition: +2.20% (189.25 vs 185.18 µs).

**7.4 RQ2 — lag associations (`table_lag_correlations.csv`, `fig4`).** 72 tests (T1/T2/readout × 3 backends + pooled × lags 0/1/2/3/5/7), complete-case daily pairs (n = 185–198; min 185 at lag 0/1, max 198 at lag 0/3). **0/72 correlations are FDR-significant.** Strongest pooled T1: lag 7 **r=0.125** (95% CI −0.041 to 0.284, p=0.079, q=0.343; Spearman 0.147). Strongest cell anywhere: marrakesh T1 lag 1 r=0.174 (CI 0.014–0.334, p=0.016, q=0.181). F10.7 exposure lag 7 r=0.119 (p=0.088).

**7.5 Event study (`table_event_study.csv`, `fig5`).** 26 storm days in 17 clusters; 16 clusters have a valid baseline (≥3 known non-storm days in −7…−1; the 03-03 cluster precedes the Kp archive). Pooled T1 vs local baseline: day 0 **+0.38%** (95% CI −4.61 to +5.63), day +1 **+2.38%** (CI −2.56 to +7.91), day +7 +2.64%; offsets in days −7…−1 are zero-centred by construction because they define the baseline. T2 day +1 +2.57% (CI −2.50 to +8.32). All-storm-days sensitivity: T1 day 0 −0.23%, day +1 +0.92%. Dashboard-style (overall-mean) normalisation: T1 +2.34% day 0, +3.53% day +1.

**7.6 Robustness (`table_robustness.csv`).** Alternate storm definition (daily mean Kp ≥ 4 vs < 2; 9 vs 100 days): T1 +3.16% (p=0.292). Contiguous gap-free window 03-01→05-03: lag 0 r=−0.027, lag 7 r=+0.142 (n=56). Lag-7 estimates are sensitive to estimator: excluding days with <5 snapshots r=0.168 (p=0.022); snapshot-weighted T1 r=0.181 (p=0.011); daily max Kp exposure r=0.169 (p=0.018). **Placebo (Kp shifted +30 d) reaches r=0.133 (p=0.066), comparable to the strongest real lag (0.125).** No placebo/sensitivity result survives FDR.

**7.7 RQ4 — pipeline audit (`table_pipeline_audit.csv`, `table_pipeline_evidence.csv`).** Silver logs: 26 runs, 100% SUCCESS, 0 failures, 0 quarantined, `rows_updated=0` everywhere — Raw-to-Bronze 15, Bronze-to-Silver 8 (4 IBM + 4 NOAA full re-runs), Silver-to-Gold 3. Idempotency: IBM 456,612→456,612 (10-11), 0 (10-12 05:01 replay), 7,488 (10-12 15:01), 15,912 (10-21) = 480,012; NOAA 1,822→1,822, 0, 361, 363 = 2,546. Gold `fact_pipeline_run` (25) mirrors the logs minus the latest 2026-11-09 15:00 Silver-to-Gold run: full Gold 482,576→482,527 in 150 s; incremental 10-26 input 3→1,835 (artifact: 1,832 candidate `fact_environment` rows despite `noaa_rows_aggregated=0`); latest 11-09 input 7→1,839 in Silver logs only. Quarantine tables 0 rows.

**7.8 Bottom line for both documents.** Coverage, counts, averages, storm/quiet day counts, Health Index, T2/T1 and standard deviations replicate from the exports. The analytical dashboard visuals (correlations, lags, storm impact, event study) are exploratory and do **not** survive uncertainty intervals, multiple-testing correction or placebo checks; there is no credible evidence in this sample of a space-weather association with IBM calibration metrics. Both documents must present the recomputed results and must not present dashboard correlations as validated findings.

## 8. Step 4 robustness analysis results (2026-12-17)

**Method.** `deliverables/analysis/step4_analysis.py`: variants `raw`, `demeaned` (backend covered-day mean removed), `dip_handled` (canonical May dip window `2026-05-15`..`2026-06-03` set to NaN). Bootstrap 5,000 reps; 10,000 permutations; circular-shift and block-permutation p-values; max-statistic placebo distribution ($|s| \ge 14$, 211 shifts); MDE and TOST equivalence ($\pm 5\%, \pm 10\%$, $|r| < 0.2$); independent pre-trend baseline ($-\text{21}\dots-\text{8}$); block-length sensitivity ($b = 3, 7, 14$, stationary, Politis--White auto). Outputs in `deliverables/evidence/figures/` (`step4_*.csv`, `step4_summary.md`, `step4_run_log.txt`).

- **B1 May dip:** Simultaneous drop across fez and kingston (`2026-05-15`..`2026-06-03`, 20 d; T1 change fez −18.8%, kingston −34.1%; marrakesh largely unaffected, −2.5%). Handled via window exclusion, level-shift dummy, detrending, and first differencing; lag-7 pooled T1 sign flips under detrending/differencing (not robust).
- **B2 Pooled demeaning / backend FE:** Demeaned pooled T1 storm contrast +1.82% (CI [−1.59, +5.01]%, p=0.322); T2/T1 storm contrast −1.27% (CI [−2.35, −0.10]%, nominal p=0.038, unadjusted); backend FE storm T1 +1.97% (p=0.169).
- **B3 Autocorrelation-aware $p$-values:** 0/16 storm contrasts and 0/72 lag correlations survive BH-FDR under circular-shift ($p_{\text{circ}}$) or block-permutation ($p_{\text{block}}$) nulls. Raw min $p_{\text{perm}} = 0.0285$ (kingston T2/T1, $p_{\text{circ}} = 0.0630, q = 0.75$).
- **B4 Max-statistic placebo:** Observed max $|r|$ over 72 cells $T_{\text{obs}} = 0.1738$ (marrakesh T1 lag 1); placebo distribution over 211 circular shifts gives $p_{\text{max}} = 0.8491$ (not unusual). Paper's +30/+60 placebos are non-wrapping lag-0 shifts ($r = 0.133$ and −0.076).
- **B6 Effect bounds (MDE & TOST):** Pooled T1 storm contrast MDE = 6.06% (bootstrap SE = 2.16%); $\pm 10\%$ equivalence established, $\pm 5\%$ not established. For lag r, $|r| < 0.2$ established in 33/72 cells; strongest lag cell ($r = 0.174$) does not establish equivalence.
- **B7 Independent baseline:** Pre-trend baseline ($-\text{21}\dots-\text{8}$) on 12–14 valid clusters (excluding 2 June baselines overlapping the May dip) shows nominal positive offsets (e.g., T1 day +1 +5.12%, day +7 +6.61% under dip_handled), but CIs span 0 or barely exclude 0 and are unadjusted; does not overturn primary null.
- **B8 Block-length sensitivity:** CIs for pooled T1 storm contrast and lag-7 correlation cross zero across all block lengths ($b = 3, 7, 14$, stationary, Politis–White auto lengths 21–24).
- **C5 Health Index sensitivity:** Baseline weights 0.4/0.3/0.3 keep Kingston #1 (100.0), Marrakesh #2 (72.0), Fez #3 (68.2). Equal weights and T1-heavy preserve order; readout-heavy and z-score normalisation swap Fez and Marrakesh (#2 / #3 rank unstable).
