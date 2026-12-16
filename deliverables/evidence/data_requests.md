# Quantalytics — Evidence Data Request Pack

**Purpose:** Collect the evidence needed for the business report and IEEE research paper (see `plan.md`, Step 1).
**How this works:** you run these read-only queries in Databricks and capture the Power BI pages; I analyse the results locally and write both documents. No pipeline or PBIP code is changed.

**Snapshot rule:** run everything against the tables **as they are now** — do not refresh/rerun the Gold notebook, Bronze/Silver pipelines, or Power BI first. If you do need to refresh first, tell me before running these so we record the snapshot date consistently.

**Deliver exports to:**
- CSVs → `deliverables/evidence/inbox/`
- Screenshots + `notes.md` → `deliverables/evidence/screenshots/`

**How to run a query in Databricks SQL:** open a SQL editor (catalog `workspace`), paste one block, Run, then use **Download → Download full results (CSV)**. In a notebook you can also do `display(spark.sql("""..."""))` and download from the table toolbar. Save each result with the exact filename listed (downloads default to `result.csv`, so rename).
**If a query errors:** save the error text in `deliverables/evidence/inbox/errors.md` under the query ID, skip it, and continue. If a table/column is missing, also run the matching `q01_columns` / `DESCRIBE TABLE ...` output so I can adjust.
**Never run `SELECT *` on `fact_qubit_calibration`** (≈456k rows) — only the defined aggregates below. Q09 is the only large export and it is optional.

---

## Request summary

| ID | File | Priority | What it gives us |
|---|---|---|---|
| Q00 | `q00_capture.csv` | must-have | Export timestamp / user (snapshot evidence) |
| Q01 | `q01_tables.csv`, `q01_columns.csv`, `q01_row_counts.csv` | must-have | Table inventory, exact column schema, row-count reconciliation |
| Q01b | `q01_bronze_row_counts.csv` | optional | Bronze raw row counts (if tables exist) |
| Q02 | `q02_daily_backend.csv` | must-have | **Core dataset**: backend-day calibration + weather rows |
| Q03 | `q03_backend_summary.csv`, `q03_snapshot_dist.csv`, `q03_snapshot_hist.csv`, `q03_ibm_source_files.csv` | must-have / recommended | Coverage, nulls, operational split, snapshot frequency, provenance |
| Q04 | `q04_daily_coverage.csv` | must-have | Daily calendar: backends reporting, Kp obs, F10.7 obs |
| Q05 | `q05_env_gold_coverage.csv`, `q05_env_silver_coverage.csv`, `q05_env_source_files.csv` | recommended / must-have / recommended | Archive-vs-live NOAA split, date ranges, source files |
| Q06 | `q06_qubit_summary.csv` | recommended | Per backend-qubit distributions (~468 rows) |
| Q07 | `q07_silver_logs.csv`, `q07_gold_runs.csv`, `q07_quarantine.csv` | must-have / must-have / recommended | Pipeline audit trail and quarantine evidence |
| Q08 | `q08_env_daily.csv` | must-have | Daily Kp min/avg/max, F10.7 avg, observation counts |
| Q09 | `q09_daily_qubit_means.csv` | optional (large, ≈104k rows) | Date × backend × qubit averages |
| Q10 | `q10_databricks_usage.csv` | optional (often unavailable on Free Edition) | Billing/DBU usage by day/SKU |
| — | 12 page screenshots | must-have | Power BI pages in order |
| — | 3 defect close-ups + `notes.md` | recommended / must-have | Evidence for documented limitations and capture metadata |
| — | `author_info.md` | must-have | Names/affiliation for title pages |

---

## Q00 — Capture stamp

**Save as:** `q00_capture.csv` — Priority: must-have

```sql
SELECT current_timestamp() AS captured_at_utc,
       current_user() AS captured_by;
```

---

## Q01 — Table inventory, column schema, row counts

**Save as:** `q01_tables.csv` — Priority: must-have

```sql
SELECT table_schema,
       table_name,
       table_type
FROM workspace.information_schema.tables
WHERE LOWER(table_schema) IN ('bronze', 'silver', 'gold')
ORDER BY table_schema, table_name;
```

**Save as:** `q01_columns.csv` — Priority: must-have

```sql
SELECT table_schema,
       table_name,
       ordinal_position,
       column_name,
       data_type
FROM workspace.information_schema.columns
WHERE LOWER(table_schema) IN ('bronze', 'silver', 'gold')
ORDER BY table_schema, table_name, ordinal_position;
```

**Save as:** `q01_row_counts.csv` — Priority: must-have

Reconciles the Phase 2 evidence (IBM 456,612 / NOAA 2,194) and shows which Gold tables exist and how big they are.

```sql
SELECT 'silver.ibm_qubit_calibration' AS table_name, COUNT(*) AS row_count FROM workspace.silver.ibm_qubit_calibration
UNION ALL SELECT 'silver.noaa_environment', COUNT(*) FROM workspace.silver.noaa_environment
UNION ALL SELECT 'silver.pipeline_execution_logs', COUNT(*) FROM workspace.silver.pipeline_execution_logs
UNION ALL SELECT 'silver.quarantined_records', COUNT(*) FROM workspace.silver.quarantined_records
UNION ALL SELECT 'gold.fact_qubit_calibration', COUNT(*) FROM workspace.gold.fact_qubit_calibration
UNION ALL SELECT 'gold.fact_environment', COUNT(*) FROM workspace.gold.fact_environment
UNION ALL SELECT 'gold.fact_backend_daily', COUNT(*) FROM workspace.gold.fact_backend_daily
UNION ALL SELECT 'gold.fact_pipeline_run', COUNT(*) FROM workspace.gold.fact_pipeline_run
UNION ALL SELECT 'gold.fact_quarantine', COUNT(*) FROM workspace.gold.fact_quarantine
UNION ALL SELECT 'gold.dim_date', COUNT(*) FROM workspace.gold.dim_date
UNION ALL SELECT 'gold.dim_time', COUNT(*) FROM workspace.gold.dim_time
UNION ALL SELECT 'gold.dim_backend', COUNT(*) FROM workspace.gold.dim_backend
UNION ALL SELECT 'gold.dim_qubit', COUNT(*) FROM workspace.gold.dim_qubit
UNION ALL SELECT 'gold.dim_observation_type', COUNT(*) FROM workspace.gold.dim_observation_type
UNION ALL SELECT 'gold.dim_stage', COUNT(*) FROM workspace.gold.dim_stage
UNION ALL SELECT 'gold.dim_dataset', COUNT(*) FROM workspace.gold.dim_dataset
UNION ALL SELECT 'gold.dim_mode', COUNT(*) FROM workspace.gold.dim_mode
UNION ALL SELECT 'gold.dim_status', COUNT(*) FROM workspace.gold.dim_status
UNION ALL SELECT 'gold.dim_error_reason', COUNT(*) FROM workspace.gold.dim_error_reason
ORDER BY table_name;
```

**Save as:** `q01_bronze_row_counts.csv` — Priority: optional (skip if it errors)

```sql
SELECT 'bronze.ibm_calibration_raw' AS table_name, COUNT(*) AS row_count FROM workspace.bronze.ibm_calibration_raw
UNION ALL SELECT 'bronze.noaa_space_weather_raw', COUNT(*) FROM workspace.bronze.noaa_space_weather_raw;
```

---

## Q02 — Daily backend analysis table (core file)

**Save as:** `q02_daily_backend.csv` — Priority: must-have

One row per backend-day (≈665 expected). `calibration_count` is the number of distinct calibration timestamps in that day; `qubit_count` is distinct qubits. This file drives most of the statistical analysis for the paper.

```sql
SELECT b.backend_id,
       d.full_date,
       f.calibration_count,
       f.qubit_count,
       f.avg_t1_us,
       f.min_t1_us,
       f.max_t1_us,
       f.avg_t2_us,
       f.min_t2_us,
       f.max_t2_us,
       f.avg_readout_error,
       f.avg_init_error,
       f.operational_measurement_pct,
       f.avg_kp,
       f.max_kp,
       f.avg_f107_solar_flux
FROM workspace.gold.fact_backend_daily f
JOIN workspace.gold.dim_backend b ON f.backend_key = b.backend_key
JOIN workspace.gold.dim_date d ON f.date_key = d.date_key
ORDER BY b.backend_id, d.full_date;
```

---

## Q03 — IBM coverage, quality and provenance

**Save as:** `q03_backend_summary.csv` — Priority: must-have

```sql
SELECT b.backend_id,
       MIN(d.full_date) AS first_date,
       MAX(d.full_date) AS last_date,
       COUNT(DISTINCT d.full_date) AS days_observed,
       COUNT(DISTINCT q.qubit_id) AS distinct_qubits,
       COUNT(*) AS calibration_rows,
       ROUND(100.0 * SUM(CASE WHEN f.t1_us IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2) AS t1_null_pct,
       ROUND(100.0 * SUM(CASE WHEN f.t2_us IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2) AS t2_null_pct,
       ROUND(100.0 * SUM(CASE WHEN f.readout_error IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2) AS readout_null_pct,
       ROUND(100.0 * SUM(CASE WHEN f.init_error IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2) AS init_error_null_pct,
       SUM(CASE WHEN f.operational = true THEN 1 ELSE 0 END) AS operational_true,
       SUM(CASE WHEN f.operational = false THEN 1 ELSE 0 END) AS operational_false,
       SUM(CASE WHEN f.operational IS NULL THEN 1 ELSE 0 END) AS operational_null,
       ROUND(MIN(f.t1_us), 4) AS min_t1_us,
       ROUND(AVG(f.t1_us), 4) AS avg_t1_us,
       ROUND(STDDEV_SAMP(f.t1_us), 4) AS sd_t1_us,
       ROUND(MIN(f.t2_us), 4) AS min_t2_us,
       ROUND(AVG(f.t2_us), 4) AS avg_t2_us,
       ROUND(STDDEV_SAMP(f.t2_us), 4) AS sd_t2_us,
       ROUND(MIN(f.readout_error), 6) AS min_readout_error,
       ROUND(AVG(f.readout_error), 6) AS avg_readout_error,
       ROUND(STDDEV_SAMP(f.readout_error), 6) AS sd_readout_error
FROM workspace.gold.fact_qubit_calibration f
JOIN workspace.gold.dim_backend b ON f.backend_key = b.backend_key
JOIN workspace.gold.dim_qubit q ON f.qubit_key = q.qubit_key
JOIN workspace.gold.dim_date d ON f.date_key = d.date_key
GROUP BY b.backend_id
ORDER BY b.backend_id;
```

**Save as:** `q03_snapshot_dist.csv` — Priority: recommended

```sql
SELECT b.backend_id,
       COUNT(*) AS backend_days,
       MIN(f.calibration_count) AS min_snapshots_per_day,
       ROUND(AVG(f.calibration_count), 2) AS avg_snapshots_per_day,
       MAX(f.calibration_count) AS max_snapshots_per_day,
       SUM(CASE WHEN f.calibration_count < 5 THEN 1 ELSE 0 END) AS days_fewer_than_5_snapshots,
       MIN(f.qubit_count) AS min_qubits_per_day,
       MAX(f.qubit_count) AS max_qubits_per_day
FROM workspace.gold.fact_backend_daily f
JOIN workspace.gold.dim_backend b ON f.backend_key = b.backend_key
GROUP BY b.backend_id
ORDER BY b.backend_id;
```

**Save as:** `q03_snapshot_hist.csv` — Priority: recommended

```sql
SELECT b.backend_id,
       f.calibration_count AS snapshots_in_day,
       COUNT(*) AS backend_days
FROM workspace.gold.fact_backend_daily f
JOIN workspace.gold.dim_backend b ON f.backend_key = b.backend_key
GROUP BY b.backend_id, f.calibration_count
ORDER BY b.backend_id, f.calibration_count;
```

**Save as:** `q03_ibm_source_files.csv` — Priority: recommended

```sql
SELECT source_file,
       COUNT(*) AS rows,
       MIN(calibration_timestamp) AS first_ts,
       MAX(calibration_timestamp) AS last_ts
FROM workspace.silver.ibm_qubit_calibration
GROUP BY source_file
ORDER BY first_ts;
```

---

## Q04 — Daily coverage grid

**Save as:** `q04_daily_coverage.csv` — Priority: must-have

One row per calendar day from the first to last IBM Gold date. `backends_reporting` = number of backends with a `fact_backend_daily` row that day; `kp_obs` = number of Gold environment rows with `observation_type = 'planetary_kp'` (8 per complete archive day); `f107_obs` = rows with `observation_type = 'f10_7_flux'`. Missing days/gaps will be visible directly in this file.

```sql
WITH ibm_bounds AS (
    SELECT MIN(d.full_date) AS min_date,
           MAX(d.full_date) AS max_date
    FROM workspace.gold.fact_backend_daily f
    JOIN workspace.gold.dim_date d ON f.date_key = d.date_key
),
calendar AS (
    SELECT EXPLODE(SEQUENCE(min_date, max_date, INTERVAL 1 DAY)) AS full_date
    FROM ibm_bounds
),
env AS (
    SELECT d.full_date,
           SUM(CASE WHEN e.observation_type = 'planetary_kp' THEN 1 ELSE 0 END) AS kp_obs,
           SUM(CASE WHEN e.observation_type = 'f10_7_flux' THEN 1 ELSE 0 END) AS f107_obs
    FROM workspace.gold.fact_environment e
    JOIN workspace.gold.dim_date d ON e.date_key = d.date_key
    GROUP BY d.full_date
),
ibm AS (
    SELECT d.full_date,
           COUNT(DISTINCT b.backend_id) AS backends_reporting
    FROM workspace.gold.fact_backend_daily f
    JOIN workspace.gold.dim_backend b ON f.backend_key = b.backend_key
    JOIN workspace.gold.dim_date d ON f.date_key = d.date_key
    GROUP BY d.full_date
)
SELECT c.full_date,
       COALESCE(i.backends_reporting, 0) AS backends_reporting,
       COALESCE(e.kp_obs, 0) AS kp_obs,
       COALESCE(e.f107_obs, 0) AS f107_obs
FROM calendar c
LEFT JOIN env e ON e.full_date = c.full_date
LEFT JOIN ibm i ON i.full_date = c.full_date
ORDER BY c.full_date;
```

---

## Q05 — NOAA / environment coverage and feed split

**Save as:** `q05_env_gold_coverage.csv` — Priority: recommended

```sql
SELECT e.observation_type,
       CASE WHEN e.source_file LIKE 'noaa_full_%' THEN 'archive' ELSE 'live' END AS feed,
       COUNT(*) AS rows,
       COUNT(DISTINCT d.full_date) AS distinct_days,
       MIN(d.full_date) AS first_date,
       MAX(d.full_date) AS last_date,
       COUNT(DISTINCT e.source_file) AS files
FROM workspace.gold.fact_environment e
JOIN workspace.gold.dim_date d ON e.date_key = d.date_key
GROUP BY 1, 2
ORDER BY 1, 2;
```

**Save as:** `q05_env_silver_coverage.csv` — Priority: must-have

Shows the archive-vs-live split in Silver (live rows exist in Silver but are filtered out of the Gold canonical views).

```sql
SELECT observation_type,
       source,
       CASE WHEN source_file LIKE 'noaa_full_%' THEN 'archive' ELSE 'live' END AS feed,
       COUNT(*) AS rows,
       COUNT(DISTINCT CAST(observation_timestamp AS DATE)) AS distinct_days,
       MIN(observation_timestamp) AS first_ts,
       MAX(observation_timestamp) AS last_ts,
       COUNT(DISTINCT source_file) AS files
FROM workspace.silver.noaa_environment
GROUP BY observation_type, source,
         CASE WHEN source_file LIKE 'noaa_full_%' THEN 'archive' ELSE 'live' END
ORDER BY 1, 2, 3;
```

**Save as:** `q05_env_source_files.csv` — Priority: recommended

```sql
SELECT source_file,
       source,
       COUNT(*) AS rows,
       MIN(observation_timestamp) AS first_ts,
       MAX(observation_timestamp) AS last_ts
FROM workspace.silver.noaa_environment
GROUP BY source_file, source
ORDER BY first_ts;
```

---

## Q06 — Per-qubit summary

**Save as:** `q06_qubit_summary.csv` — Priority: recommended

One row per backend/qubit (≈468 expected).

```sql
SELECT b.backend_id,
       q.qubit_id,
       COUNT(*) AS observations,
       COUNT(DISTINCT d.full_date) AS days_observed,
       MIN(d.full_date) AS first_date,
       MAX(d.full_date) AS last_date,
       ROUND(AVG(f.t1_us), 4) AS avg_t1_us,
       ROUND(STDDEV_SAMP(f.t1_us), 4) AS sd_t1_us,
       ROUND(MIN(f.t1_us), 4) AS min_t1_us,
       ROUND(MAX(f.t1_us), 4) AS max_t1_us,
       ROUND(AVG(f.t2_us), 4) AS avg_t2_us,
       ROUND(STDDEV_SAMP(f.t2_us), 4) AS sd_t2_us,
       ROUND(MIN(f.t2_us), 4) AS min_t2_us,
       ROUND(MAX(f.t2_us), 4) AS max_t2_us,
       ROUND(AVG(f.readout_error), 6) AS avg_readout_error,
       ROUND(STDDEV_SAMP(f.readout_error), 6) AS sd_readout_error,
       ROUND(100.0 * SUM(CASE WHEN f.init_error IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2) AS init_error_null_pct,
       SUM(CASE WHEN f.operational = false THEN 1 ELSE 0 END) AS operational_false_count
FROM workspace.gold.fact_qubit_calibration f
JOIN workspace.gold.dim_backend b ON f.backend_key = b.backend_key
JOIN workspace.gold.dim_qubit q ON f.qubit_key = q.qubit_key
JOIN workspace.gold.dim_date d ON f.date_key = d.date_key
GROUP BY b.backend_id, q.qubit_id
ORDER BY b.backend_id, q.qubit_id;
```

---

## Q07 — Pipeline audit trail

**Save as:** `q07_silver_logs.csv` — Priority: must-have

```sql
SELECT run_id,
       stage,
       dataset,
       mode,
       parameters,
       started_at,
       finished_at,
       status,
       input_rows,
       rows_inserted,
       rows_updated,
       rows_quarantined,
       error_message,
       load_timestamp
FROM workspace.silver.pipeline_execution_logs
ORDER BY started_at DESC;
```

**Save as:** `q07_gold_runs.csv` — Priority: must-have

```sql
SELECT r.run_id,
       d.full_date AS run_date,
       t.time_label AS start_time,
       s.stage,
       ds.dataset,
       m.mode,
       st.status,
       r.started_at,
       r.finished_at,
       r.duration_seconds,
       r.input_rows,
       r.rows_inserted,
       r.rows_updated,
       r.rows_quarantined,
       r.error_message,
       r.parameters
FROM workspace.gold.fact_pipeline_run r
LEFT JOIN workspace.gold.dim_date d ON r.date_key = d.date_key
LEFT JOIN workspace.gold.dim_time t ON r.time_key = t.time_key
LEFT JOIN workspace.gold.dim_stage s ON r.stage_key = s.stage_key
LEFT JOIN workspace.gold.dim_dataset ds ON r.dataset_key = ds.dataset_key
LEFT JOIN workspace.gold.dim_mode m ON r.mode_key = m.mode_key
LEFT JOIN workspace.gold.dim_status st ON r.status_key = st.status_key
ORDER BY r.started_at DESC;
```

**Save as:** `q07_quarantine.csv` — Priority: recommended

```sql
SELECT dataset,
       error_reason,
       COUNT(*) AS rows
FROM workspace.silver.quarantined_records
GROUP BY dataset, error_reason
ORDER BY dataset, rows DESC;
```

(The QA test row `QA_TEST_ONLY.json` may still appear here; note whether it does.)

---

## Q08 — Daily Kp / F10.7 series

**Save as:** `q08_env_daily.csv` — Priority: must-have

One row per day present in `fact_environment` (≈209 expected). Kp fields come from 3-hourly archive values; F10.7 from the daily value.

```sql
SELECT d.full_date,
       SUM(CASE WHEN e.observation_type = 'planetary_kp' AND e.kp_index IS NOT NULL THEN 1 ELSE 0 END) AS kp_obs,
       ROUND(MIN(CASE WHEN e.observation_type = 'planetary_kp' THEN e.kp_index END), 3) AS kp_min,
       ROUND(AVG(CASE WHEN e.observation_type = 'planetary_kp' THEN e.kp_index END), 3) AS kp_avg,
       ROUND(MAX(CASE WHEN e.observation_type = 'planetary_kp' THEN e.kp_index END), 3) AS kp_max,
       SUM(CASE WHEN e.observation_type = 'f10_7_flux' AND e.solar_flux IS NOT NULL THEN 1 ELSE 0 END) AS f107_obs,
       ROUND(AVG(CASE WHEN e.observation_type = 'f10_7_flux' THEN e.solar_flux END), 2) AS f107_avg
FROM workspace.gold.fact_environment e
JOIN workspace.gold.dim_date d ON e.date_key = d.date_key
GROUP BY d.full_date
ORDER BY d.full_date;
```

---

## Q09 — Daily qubit means (optional, large)

**Save as:** `q09_daily_qubit_means.csv` — Priority: optional (≈104k rows, a few MB)

```sql
SELECT d.full_date,
       b.backend_id,
       q.qubit_id,
       COUNT(*) AS observations,
       ROUND(AVG(f.t1_us), 4) AS avg_t1_us,
       ROUND(AVG(f.t2_us), 4) AS avg_t2_us,
       ROUND(AVG(f.readout_error), 6) AS avg_readout_error
FROM workspace.gold.fact_qubit_calibration f
JOIN workspace.gold.dim_backend b ON f.backend_key = b.backend_key
JOIN workspace.gold.dim_qubit q ON f.qubit_key = q.qubit_key
JOIN workspace.gold.dim_date d ON f.date_key = d.date_key
GROUP BY d.full_date, b.backend_id, q.qubit_id
ORDER BY d.full_date, b.backend_id, q.qubit_id;
```

---

## Q10 — Databricks usage / billing (optional)

**Save as:** `q10_databricks_usage.csv` — Priority: optional

If you can open the account usage/billing view (or `system.billing.usage` is accessible), export daily usage; otherwise skip and write "not available" in `screenshots/notes.md`. Databricks Free Edition typically does not expose billable usage → we will use labelled scenario estimates from the Phase 3 PDF.

```sql
SELECT usage_date,
       sku_name,
       unit,
       SUM(usage_quantity) AS usage_quantity
FROM system.billing.usage
WHERE usage_date >= '2026-09-01'
GROUP BY usage_date, sku_name, unit
ORDER BY usage_date, sku_name;
```

---

## Power BI screenshot checklist

Open `dashboard/Quantalytics_pbip_v2/Quantalytics.pbix` in Power BI Desktop (the PBIP in the same folder can be used if that is what you normally open). **Do not modify the model or refresh**; keep local data as-is. If a visual shows a credential prompt or error, cancel/keep local and capture as-is.

**Capture tips:**
- Use the same window size for every page (1920×1080 or 1600×900), full-screen report view, selection/filter panes closed, all slicers reset to default.
- Wait until every visual finishes loading before capturing. Save as PNG.
- Use `Win + Shift + S` (window snip) or `Alt + Print Screen`, then paste/save into `deliverables/evidence/screenshots/` with the exact filenames below.

**Save all 12 pages** (filenames = PBIP page keys; order = page order):

| File | Page key | Display name |
|---|---|---|
| `p1_overview.png` | `p1_overview` | QPU Health Overview |
| `p2_reliability.png` | `p2_reliability` | Backend & Qubit Reliability |
| `p3_space_weather.png` | `p3_space_weather` | Space Weather vs QPUs |
| `p4_pipeline.png` | `p4_pipeline` | Pipeline & Data Quality |
| `p06_exec.png` | `p06_exec` | Exec Insights |
| `p07_storm.png` | `p07_storm` | Storm Impact |
| `p08_lag.png` | `p08_lag` | Lag & Sensitivity |
| `p09_solar.png` | `p09_solar` | Solar Regimes |
| `p10_rhythm.png` | `p10_rhythm` | Rhythms |
| `p11_coherence.png` | `p11_coherence` | Coherence Physics |
| `p12_coverage.png` | `p12_coverage` | Coverage & Trust |
| `p5_about.png` | `p5_about` | About & Data Notes |

**Defect close-ups (recommended — evidence for the limitations section):**

| File | What to capture |
|---|---|
| `defect_histR_p11_coherence.png` | The "histR" calibration histogram visual on **Coherence Physics** (it is known to render with no category axis) |
| `defect_cLagT1_p08_lag.png` | The T1 lag chart on **Lag & Sensitivity** |
| `defect_colEvent_p07_storm.png` | The multi-measure column chart on **Storm Impact** |
| `defect_<page>_<short>.png` | Any other visual that looks blank/broken/cropped; list it in `notes.md` |

**Optional evidence:**
- `refresh_timestamp.png` — anything showing the data-as-of date (e.g., max date on **Coverage & Trust**), or the Power BI refresh/last-updated screen if visible.
- `databricks_usage.png` — usage/billing page screenshot (if Q10 is unavailable, skip).
- `catalog_tables.png` — Databricks Catalog showing the Gold tables (optional, nice for the report appendix).

**Save as:** `notes.md` in `screenshots/` — Priority: must-have

```markdown
# Evidence capture notes
- Captured at (local time):
- Captured by:
- Power BI file used (pbix/pbip):
- Power BI last refresh (if visible):
- Any slicers/filters not at default:
- Pages/visuals that failed, were blank, or looked broken:
- Billing/usage data available? (yes/no; file name if yes):
- Anything unusual (errors, credential prompts, etc.):
```

---

## Other info needed

**Save as:** `author_info.md` in `deliverables/evidence/inbox/` — Priority: must-have

```markdown
# Author & title info
- Project title (or confirm "Quantalytics"):
- Authors (full names, in order):
- Affiliation / department / institution:
- Emails (optional):
- Course code & instructor (if it should print on the business report cover):
- Date to print on cover:
- Confirm page targets: business report ~10–15 pp, IEEE paper ~6–8 pp two-column (yes/adjust):
- OK to reuse the Phase 3 PDF FinOps figures as labelled "scenario estimate" numbers if Q10 is unavailable? (yes/no):
```

---

## Done checklist

- [ ] All must-have CSVs saved under `deliverables/evidence/inbox/`
- [ ] All 12 page screenshots saved under `deliverables/evidence/screenshots/`
- [ ] `notes.md` filled in
- [ ] `author_info.md` filled in
- [ ] Anything that failed recorded in `errors.md` (optional)
- [ ] Tell me when done so I can start Step 2 (fact sheet) and Step 3 (analysis)
