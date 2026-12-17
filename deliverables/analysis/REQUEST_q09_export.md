# Data request: Q09 full qubit-level export (for the snapshot-level panel)

**Status:** BLOCKED — the existing `deliverables/evidence/inbox/q09_daily_qubit_means.csv` is
truncated at 1,000 rows (it covers only 2026-02-24 → 2026-03-03). The agent cannot query
Databricks, so this file specifies exactly what to export. Until the export arrives, no
qubit-level or snapshot-level result is claimed in the paper or report (see paper §VII/§IX,
report §8 P2). This request implements task B5 of `REVISIONS.md`.

## What to export (preferred: option B — snapshot-level rows)

The full Gold calibration fact, one row per qubit calibration observation (480,012 rows),
with a reconstructed UTC snapshot timestamp. The fact table has no timestamp column; the
timestamp is recovered from `dim_date.full_date` + `dim_time.hour_24/minute/second` (all
Gold writes use the Spark session time zone set to UTC).

Run in Databricks SQL (catalog `workspace`, schema `gold`):

```sql
SELECT
  f.calibration_key,
  b.backend_id,
  q.qubit_id,
  CAST(d.full_date AS TIMESTAMP)
    + make_interval(0, 0, 0, 0, t.hour_24, t.minute, t.second) AS snapshot_ts_utc,
  f.t1_us,
  f.t2_us,
  f.readout_error,
  f.init_error,
  f.operational,
  f.source_file
FROM workspace.gold.fact_qubit_calibration AS f
JOIN workspace.gold.dim_backend AS b ON b.backend_key = f.backend_key
JOIN workspace.gold.dim_qubit   AS q ON q.qubit_key = f.qubit_key
JOIN workspace.gold.dim_date    AS d ON d.date_key = f.date_key
JOIN workspace.gold.dim_time    AS t ON t.time_key = f.time_key
ORDER BY snapshot_ts_utc, backend_id, qubit_id
```

- Expected rows: **480,012**; expected columns: 10.
- Use **Download full results** (do not download only the first 1,000 rows). If the CSV is
  too large for the browser, export to a Unity Catalog volume or a workspace file as Parquet
  instead and tell us the path.
- Save as: `deliverables/evidence/inbox/q09_full_snapshots.csv` (or `.parquet`).
- `silver_load_timestamp` is the ingestion time, **not** the measurement time — do not use it
  as the snapshot timestamp.
- Quick checks to record in the accompanying message: row count, min/max `snapshot_ts_utc`,
  null counts for `t1_us`/`t2_us`/`readout_error`, and distinct `backend_id` values.

## Fallback (option A — qubit-day table)

If snapshot-level rows cannot be exported, run the existing Q09 query **with full results**:

```sql
SELECT
  d.full_date,
  b.backend_id,
  q.qubit_id,
  COUNT(*) AS observations,
  AVG(f.t1_us) AS avg_t1_us,
  AVG(f.t2_us) AS avg_t2_us,
  AVG(f.readout_error) AS avg_readout_error
FROM workspace.gold.fact_qubit_calibration AS f
JOIN workspace.gold.dim_backend AS b ON b.backend_key = f.backend_key
JOIN workspace.gold.dim_qubit   AS q ON q.qubit_key = f.qubit_key
JOIN workspace.gold.dim_date    AS d ON d.date_key = f.date_key
GROUP BY d.full_date, b.backend_id, q.qubit_id
ORDER BY d.full_date, b.backend_id, q.qubit_id
```

- Expected rows: 468 qubits × ~225 backend-days (about 90,000 rows); columns: 7.
- Save as: `deliverables/evidence/inbox/q09_full_daily_qubit_means.csv`.

## Planned analysis once the data arrive

- Model: `log(T1)` (repeat for `T2`; `logit` or linear for readout error) ~ Kp exposure +
  qubit fixed effects + backend × week fixed effects, using numpy OLS on within-qubit
  transformed data (no new dependencies).
- Exposure: mean and maximum Kp over the 24 h preceding the UTC snapshot timestamp, using the
  3-hourly archive values (00, 03, …, 21 UTC), plus daily lags 1, 2, 3, 5 and 7 days.
- Temporal mapping: a snapshot on day *d* uses Kp from the same UTC calendar day for the
  "same-day" exposure and from earlier UTC days for lags; the canonical Gold Kp archive ends
  2026-09-25, so snapshots after that date have no same-day/lagged Kp and are excluded from
  the regression.
- Inference: 7-day circular block bootstrap over UTC days (2,000 replicates, seed stream from
  `step4_analysis.py`); BH-FDR across lags; report effect as % change per Kp unit with 95% CI
  and MDE.
- Outputs: `step4_`-style CSVs and a summary section appended to
  `deliverables/evidence/figures/step4_summary.md`, then propagated to both documents.

## Constraints

- Do not change the pipeline, the Gold tables or the existing exports; this is an export-only
  request.
- If IBM platform terms restrict redistribution, keep the export local to the evidence pack;
  the public Zenodo package will contain derived aggregates only (see
  `deliverables/zenodo/ZENODO_README.md`).
