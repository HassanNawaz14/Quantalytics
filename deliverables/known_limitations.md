# Quantalytics — Known Limitations & Defect Register

**Status:** Draft compiled 2026-12-16 from code review + the direct Databricks exports (snapshot 2026-12-16) + the Power BI PDF export. **Document-only:** no code has been changed. Both documents must cite this register wherever relevant.

Severity: **H** = must be disclosed in both documents; **M** = disclose in limitations/appendix; **L** = minor/doc hygiene.

## A. Data coverage and quality

| ID | Sev | Finding | Evidence |
|---|---|---|---|
| A1 | H | **NOAA Kp ends 2026-09-25; gap to the end of the snapshot.** Gold canonical Kp covers 202 of 240 report-calendar days (84.2%): 5 days before the archive (24–28 Feb), 7 missing days inside the archive (4 May, 14 Jun, 16 Jul, 12 Aug, 16/17 Aug, 25 Aug), and 24 days after 25 Sep (26 Sep–19 Oct). | `q04_daily_coverage.csv`, `q08_env_daily.csv`, `q05_env_gold_coverage.csv` |
| A2 | H | **Live Kp is excluded from Gold; live F10.7 is included.** Silver has 714 live Kp rows on 2 days (12 and 19 Oct, minute-level integer values) that never reach Gold because `vw_noaa_kp_canonical` filters `source_file LIKE 'noaa_full_%'`. Gold `fact_environment` does include 10 live F10.7 days (9–18 Oct) selected by the daily view's archive-first ranking. Gold Kp and F10.7 cover different periods. | `q05_env_gold_coverage.csv`, `q05_env_silver_coverage.csv`, Gold notebook cells 3–4 |
| A3 | H | **F10.7 gaps too:** 219 of 240 days covered; missing 24–28 Feb, 26 Sep–8 Oct, 19 Oct. | `q04_daily_coverage.csv` |
| A4 | H | **1,095 NOAA Bronze rows are not in Silver/Gold.** Three weekly NOAA files (365 rows each; 26 Oct, 2 Nov, 9 Nov) reached Bronze but Silver NOAA was last run on 21 Oct. Dashboards reflect the 21 Oct cutoff for NOAA (live parts) — not the latest collected data. | `q07_silver_logs.csv`; Bronze 3,641 vs Silver 2,546; `q03`/row counts |
| A5 | H | **Snapshot is stale.** IBM last data = 2026-10-19; IBM files stop after the 19 Oct incremental and later runs found “no files waiting”; collection effectively paused (weekly IBM workflow disabled 2026-11-09); latest NOAA Silver 2026-10-19; latest pipeline log 2026-11-09. The dashboard's Data Freshness card shows 1,344 h (≈56 days) and the report date filter ends 21 Oct. No causal/temporal-extrapolation or "live monitoring" claim is valid. | `q03_ibm_source_files.csv`, `q07_silver_logs.csv`, PDF p1 |
| A6 | H | **`init_error` is NULL in 100% of rows and `operational` is `true` in 100% of rows** (0 false, 0 null) across 480,012 calibration rows and all 468 qubits. The dashboard's Init error visuals, "Readout ÷ Init Error" card (Blank), "Operational Rate" and any init-error-based reliability measure are structurally empty/constant. | `q03_backend_summary.csv`, `q06_qubit_summary.csv`, PDF p4/p10 |
| A7 | M | **No gate-error data exists** in Silver/Gold (IBM calibration fields kept are T1, T2, readout error, init error, operational only). Any header/visual referencing gate errors is unsupported. | `q01_columns.csv`, Silver IBM schema |
| A8 | M | **Sampling is thin and uneven.** Target 5 snapshots/backend/day, but min 1 and max 7; days with <5 snapshots per backend = 41 (fez), 33 (kingston), 44 (marrakesh); 211 of 238 days have all 3 backends, 18 days have 1–2, 9 days have 0. Backend-days = 665 of 720 in the 240-day window (92.4%); backend coverage 93.8% / 90.0% / 93.3%. | `q03_snapshot_dist.csv`, `q03_snapshot_hist.csv`, `q04_daily_coverage.csv` |
| A9 | M | Small non-zero null rates in T1 (0.03–0.64%) and T2 (0.39–0.66%); readout error has none. Dashboard reports 0.4% of rows with T2 > 2×T1 (implausible ratios) — per-row outlier handling is not documented in Silver. | `q03_backend_summary.csv`, PDF p10 |
| A10 | M | Only **3 IBM backends** (156 qubits each) from one vendor; 8-month convenient sample; no gate fidelity/coherence-time context beyond T1/T2/readout. | `q03_backend_summary.csv` |

## B. Pipeline audit and evidence

| ID | Sev | Finding | Evidence |
|---|---|---|---|
| B1 | H | **Audit counts are not true MERGE counts.** `rows_updated = 0` on all 26 Silver logs and all 25 `fact_pipeline_run` rows. Gold logs `rows_inserted = sum(candidate fact rows)` — e.g. incremental Gold runs on 26 Oct and 9 Nov log 1,835 / 1,839 rows inserted, which includes 1,832 candidate `fact_environment` rows although `noaa_rows_aggregated = 0` and only 3 / 7 log rows were actually new. | `q07_gold_runs.csv`, `q07_silver_logs.csv` |
| B2 | M | `fact_pipeline_run` (25) lags `silver.pipeline_execution_logs` (26): the latest Gold run's own audit row (2026-11-09 15:00) was written after the run built the fact, so it is not in Gold until the next run. | `q07_gold_runs.csv` vs `q07_silver_logs.csv` |
| B3 | H | **Quarantine is not evidenced in the snapshot.** `silver.quarantined_records` = 0, `gold.fact_quarantine` = 0, `gold.dim_error_reason` = 0, `rows_quarantined = 0` on all logs. Phase 2 docs mention 2 QA test rows that were later removed; no real rejected records remain. “Bad data under control” can only be argued from code paths and tests, not from observed quarantined rows. | `q01_row_counts.csv`, `q07_quarantine.csv`, `q07_silver_logs.csv` |
| B4 | M | **No failed runs exist in the logs** (0 FAILURE in both Silver and Gold logs), so failure handling/alerting/retry behaviour is untested in production evidence. | `q07_silver_logs.csv`, `q07_gold_runs.csv` |
| B5 | M | End-to-end automation is **not evidenced**: job JSON templates have blank `existing_cluster_id`; GitHub workflows do not trigger Databricks jobs; IBM schedule paused (2026-11-09); all observed runs were manual notebook/CLI runs ending 2026-11-09. | repo workflows + job JSON; `q07_*` |
| B6 | M | Gold incremental reads persisted `gold.fact_environment` *before* the same run writes it (first run fails; later runs join stale weather). Incremental mode does not time-window `fact_environment`, and `fact_backend_daily` weather columns rely on that read. Present exports cannot confirm the weather columns are in sync for every day. | Gold notebook cells 6–7; `q02` env nulls |
| B7 | L | `OPTIMIZE ... ZORDER` runs after every incremental Gold run; cost impact is not measured in the available usage export. | Gold notebook cell 7 |
| B8 | M | FinOps evidence is partial: `q10_databricks_usage.csv` has 89 rows (2026-09-06 → 2026-11-15) with `usage_quantity` but the `unit` column is missing (user reported a query error and removed it), so units are unconfirmed. No invoice-level export or usage screenshot. | `q10_databricks_usage.csv` |

Note: idempotent behaviour **is** evidenced — the 2026-10-12 05:01 full Silver re-run inserted 0 rows for both IBM and NOAA, and later incremental Silver runs inserted only new rows (7,488; 361; 15,912; 363). Full Gold load 2026-10-24 took 150 s and inserted 482,527 rows (480,012 + 1,832 + 665 + 18 logs).

## C. Analytical and dashboard-definition caveats

| ID | Sev | Finding | Evidence |
|---|---|---|---|
| C1 | H | **Shared-weather pseudo-replication.** Every backend on a given day sees the same Kp/F10.7; backend-day rows are not independent. Pooled Pearson “Correlation T1 vs Kp = 0.02” and several other cards pool 3 backends × days. Paper-grade analysis must be per-backend or mixed-effects with uncertainty. | `q02_daily_backend.csv`, PDF p3/p7 |
| C2 | H | **Exploratory statistics only.** Dashboard correlations, lags (strongest lag 7 days, |r| = 0.13) and storm-vs-quiet (+2.2%) values have no confidence intervals, significance tests, multiple-testing correction (lags × metrics) or autocorrelation handling. Serially correlated daily series inflate apparent significance. Treat as exploratory hypotheses. | PDF p3/p5/p6/p7/p8; measures in PBIP |
| C3 | H | **Observational design, not an experiment.** Time/season confounds (drift, calibration cadence changes, backend maintenance) are uncontrolled; storm days cluster (e.g. 20–23 Mar, 18–20 Apr, 15–16 May). No causal claims. Storm sample is only 26 days; quiet 87 days (daily max Kp < 3); 89 unsettled. Different reasonable definitions change groups (daily mean Kp < 3 would give 165 quiet days). | `q08_env_daily.csv` |
| C4 | M | **Dashboard/report defects observed in the PDF:** top navigation labels truncated (“QPU… Back… Spac…”); Pipeline page shows “(Blank)” for Failed Runs and Quarantined Rows, truncates “Last Run Finished 2026-10-…”, and counts 18 runs because its date filter ends 21 Oct (7 fact rows after that date are excluded); Coherence page “Readout ÷ Init Error” is Blank; lag/event visual labels are truncated (“r T1 vs K…”, “T1 Δ Day -3, …”). | `Quantalytics_Report_PDF.pdf` |
| C5 | M | **Definition/visual defects confirmed earlier in report JSON:** `p11_coherence/visuals/histR` has only the `Calibration Rows` measure (no category); `p08_lag/visuals/cLagT1` and `p07_storm/visuals/colEvent` bind measures only (no category axis); `activePageName: "p5_about"` (opens on About, not Overview); header/README mismatches; dashboard README slicer statement stale. | report JSON + guide §16 |
| C6 | L | Average-definition drift: row-weighted mean T1 = 184.98 µs, unweighted mean of backend-day averages = 184.47 µs, dashboard card = 184.9 µs. Fact sheet records both; the paper will state the estimator explicitly. | `q02`, `q03`, PDF p1 |
| C7 | L | “Data Freshness (h) 1,344” is a staleness indicator at capture (≈56 days from the 21 Oct filter end), not a live-monitoring latency. | PDF p1 |
| C8 | L | Health Index, “Most Storm-Sensitive Backend”, CoV, etc. are composite/relative dashboard metrics (normalised to the best backend / selected period); they are not validated external benchmarks. | Guide §on measures; PDF p2/p5 |

## D. Documentation, evidence and repository hygiene

| ID | Sev | Finding | Evidence |
|---|---|---|---|
| D1 | M | Evidence pack gaps: `screenshots/notes.md` and `inbox/author_info.md` are still blank templates; `q09_daily_qubit_means.csv` is truncated to 1,000 rows (only 24 Feb–3 Mar; optional item); `q10` lacks the `unit` column; no Spark UI DAG capture; no defect close-up PNGs (the 12-page PDF + rendered pages cover the pages); `errors.md` blank. | `inbox/`, `screenshots/` |
| D2 | L | Stale docs: `Phase3/Phase3_Implementation_Guide.md` line 6 still says no Gold notebook/job/dashboard/report exists; root `README.md` still Phase 2 framing; `plan.md` replaced with the current plan (old roadmap preserved in git history); repo `spark/silver/Silver README.md` stale. | repo |
| D3 | L | Repo hygiene: PBIP/PBIX commit (`0262ccd`) and sync merge live on `chore/pause-ibm-schedule`, not merged to `main`; local `main` behind `origin/main`; CI only runs collector unit tests (no Silver/Gold tests); Phase 2 left-over items mostly still open. | git, `.github/workflows/ci.yml` |
| D4 | L | Earlier Phase 2/Phase 3 numbers (IBM 456,612; NOAA 2,194; Gold evidence in the 25 Oct PDF with snapshot 78b8d4d) are superseded by this snapshot (IBM 480,012; NOAA Silver 2,546; Gold 1,832 env / 665 daily / 480,012 calibration). Documents must use this fact sheet’s numbers and note the Phase 3 PDF as a historical technical appendix. | `fact_sheet.md` §1 |

## E. What the documents must not claim

- That the pipeline runs automatically on a schedule (no deployed job/trigger evidence; IBM collector paused).
- That monitoring is current/live (data end dates Oct 2026; freshness card 1,344 h).
- Any Kp/space-weather finding covering dates after 2026-09-25 (Kp stops there; live Kp excluded).
- That init error, operational rate or gate errors are measured/meaningful (init_error 100% NULL; operational 100% true; no gate data).
- That the dashboard correlations are validated inferential results (exploratory only; see C1–C3).
- That quarantined bad data is demonstrated (0 rows retained; QA rows removed).
- That FinOps figures are actual billed cost from the usage file (unit missing; no invoice).
