# Quantalytics — Plan: Business Report + IEEE Research Paper

**Status:** Active (saved 2026-12-16). The previous Phase 3 remediation roadmap is preserved in git history (commit `dd51b48`).
**Deliverables:** (1) stakeholder-facing business report (PDF); (2) IEEE two-column research paper (PDF). The existing 13-page Phase 3 architecture/FinOps PDF remains as the technical appendix.
**Approach:** Document-only, evidence-backed. No changes to Gold/PBIP/ingestion/existing docs; all confirmed defects are disclosed in `deliverables/known_limitations.md` and in both documents.

## Decisions locked in

- Two new documents: a **new** stakeholder-facing business report and an **IEEE-style research paper** built from a frozen evidence snapshot.
- **No code fixes.** Known defects are documented as limitations, with evidence.
- **Evidence is collected by the user** from Databricks and Power BI; analysis and writing are done here from the exported CSVs/screenshots.
- **Frozen snapshot:** code at `dd51b48` (`chore/pause-ibm-schedule`); data as-of date recorded from the exports and screenshots.
- **Page targets (confirm if different):** business report ~10–15 pages; IEEE paper ~6–8 pages, two-column.
- No invented market, cost, or citation numbers. Missing FinOps actuals are shown as clearly labelled scenario estimates (referencing the Phase 3 PDF).

## Toolchain verified locally

- MiKTeX: `pdflatex`, `xelatex`, `lualatex`, `latexmk`; `IEEEtran.cls`, `booktabs.sty`, `algorithm2e.sty` present.
- Python 3.11: `pandas`, `numpy`, `scipy`, `matplotlib`, `PIL`, `pypdf`, `fitz` present.
- Missing: `pandoc`, `statsmodels`, `weasyprint` → both PDFs compiled directly from LaTeX; block bootstrap and Benjamini–Hochberg FDR implemented with NumPy/SciPy.

## New files only — `deliverables/`

```
deliverables/
  README.md                     # index, snapshot date, commit pinned (dd51b48), how to reproduce
  fact_sheet.md                 # single source of truth: every number + its evidence source (Step 2)
  known_limitations.md          # consolidated defect/data-quality register used by both documents (Step 2)
  analysis/
    step3_analysis.py           # deterministic Step 3 script (seed 20261216) — regenerates figures/tables (~2 min)
  evidence/
    data_requests.md            # SQL pack + screenshot checklist (Step 1)
    inbox/                      # user CSV exports (q00_*.csv ...)
    screenshots/                # user PNGs (p1_overview.png ...)
    figures/                    # generated figures/tables (Step 3) + step3_summary.md + run_log.txt
  business_report/              # LaTeX source + compiled Quantalytics_Business_Report.pdf (Step 4)
  paper/                        # IEEEtran LaTeX + refs.bib + compiled Quantalytics_Research_Paper.pdf (Step 5)
```

## Step 1 — Data & evidence request pack (me → you)

Create `deliverables/evidence/data_requests.md` with copy-paste Databricks SQL (schema confirmed from the Gold/Silver notebooks and DBML) and a Power BI screenshot checklist. Exports are saved by the user into `deliverables/evidence/inbox/` via *Download full results*.

- `q00_capture`: capture timestamp/user.
- `q01_tables`, `q01_columns`, `q01_row_counts`: inventory, column metadata, row counts for Silver/Gold (plus optional Bronze) tables; reconciles 456,612 IBM / 2,194 NOAA / Gold counts.
- `q02_daily_backend`: all rows of `fact_backend_daily` joined to `dim_backend`/`dim_date` (~665 rows) — **core analysis file**.
- `q03_backend_summary`, `q03_snapshot_dist`, `q03_snapshot_hist`, `q03_ibm_source_files`: coverage, null rates, operational distribution, snapshot distribution, IBM provenance.
- `q04_daily_coverage`: daily calendar grid (backend count, Kp obs, F10.7 obs) → gaps/missing days and coverage figure.
- `q05_env_gold_coverage`, `q05_env_silver_coverage`, `q05_env_source_files`: NOAA archive-vs-live split, date ranges, source files; documents the 2026-09-25 gap and Gold full-only filter.
- `q06_qubit_summary`: per backend/qubit (~468 rows) stats for T1/T2/readout and init_error nulls.
- `q07_silver_logs`, `q07_gold_runs`, `q07_quarantine`: pipeline audit evidence (incl. `rows_updated=0` artifact).
- `q08_env_daily`: daily Kp min/avg/max and F10.7 avg, counts; storm/quiet day derivation.
- `q09_daily_qubit_means` (optional, ~104k rows): date × backend × qubit averages.
- `q10_databricks_usage` (optional): billing/DBU export if available.
- **Screenshots** (full page, panes closed, default filters, 1920×1080): all 12 pages in order + close-ups of the three defective visuals (`histR`, `cLagT1`, `colEvent`) + refresh timestamp + optional usage page. Names use PBIP page keys (`p1_overview.png` … `p5_about.png`).
- **Info from you:** author names/affiliation for title blocks, confirm page targets, whether Phase 3 PDF FinOps figures can be reused as labelled scenario estimates.

## Step 2 — Fact sheet + limitations register (me, after exports)

Cross-check exports against repo/Phase 3 PDF numbers; flag discrepancies before writing. Produce `fact_sheet.md` (verified counts, coverage, key stats, evidence index, "do not claim" list) and `known_limitations.md` (Gold env read-order/audit, undeployed job placeholders + paused IBM schedule, NOAA gap + live-feed exclusion, sampling/200 MB cap, init_error empty, correlation pseudo-replication, PBIP visual faults, stale docs). Every number in both documents traces to these files.

## Step 3 — Analysis for the IEEE paper (local, from exported CSVs)

- **RQs:** RQ1 calibration evolution across backends/qubits (BQ1); RQ2 space-weather association at same-day and lags 1/2/3/5/7 (BQ3); RQ3 storm (Kp≥5) vs quiet (Kp<3) differences and event windows; RQ4 pipeline reliability/quarantine/reproducibility descriptives (BQ4 + BQ2 variability).
- **Methods:** coverage/descriptives; storm-vs-quiet with effect sizes and permutation/bootstrap CIs per backend; lag associations via Spearman/Pearson with moving-block bootstrap CIs and Benjamini–Hochberg FDR across lag/metric families; event study around storm days (−7…+7 days, baseline −7…−1); robustness checks (max vs avg Kp, calendar-shift lag pairing, gap boundary, per-backend). Report small-sample/power limits; no causal claims. Dashboard pooled Pearson values are presented as exploratory and compared against this analysis.
- **Figures/tables** in `deliverables/evidence/figures/`: coverage timeline, T1/T2 daily series with storm markers, effect-size forest plot, lag correlation plot with CIs, event-window plot, dataset/pipeline tables.

## Step 4 — New business report (PDF)

Stakeholder-facing, ~10–15 pp:
cover + document control (snapshot date, commit `dd51b48`, caveat box); executive summary; business context & objectives (BQ1–BQ4); solution overview (architecture diagram, Medallion, sources, dashboard); data foundation & governance (coverage, sampling, gaps, validation/quarantine/lineage); dashboard walkthrough by theme with real screenshots (pages that render correctly; defective visuals only in the limitations appendix); evidence-based findings with "what the data does/doesn't show"; FinOps & operations (actuals if provided, else labelled scenario estimates; automation status stated honestly); recommendations & roadmap (close NOAA gap, deploy/manage jobs, add init_error/gate metrics, fix Gold env logic, PBIP visual fixes); risks & limitations register; appendices (artefacts, evidence index, reproduction, glossary).

## Step 5 — IEEE research paper (PDF)

IEEEtran two-column, ~6–8 pp:
abstract; I. Introduction (motivation, contributions); II. Background & related work (real, verified citations only; web-searched during execution); III. Data & pipeline (sources, sampling, Silver validation/quarantine, Gold star/snowflake, coverage table); IV. Methodology (RQs/hypotheses, metric definitions, statistical tests, reproducibility, dashboard mapping); V. Results (coverage/descriptives, backend reliability, storm vs quiet, lag associations with CIs, event windows, pipeline audit); VI. Discussion & practical implications; VII. Threats to validity (observational design, 3 backends, sampled snapshots, 200 MB cap, NOAA gap, init_error empty, no gate metrics, exploratory dashboard measures); VIII. Reproducibility & data availability (commit, evidence pack, what is/isn't public); IX. Conclusion & future work; references; appendix (SQL/measure definitions). Every table/figure generated from the fact sheet.

## Step 6 — Review & package

Cross-document consistency check (same snapshot, same numbers), compile PDFs with MiKTeX, inspect rendered pages, fix overfull figures/pagination, final evidence index. No existing repo files modified; only `deliverables/` added (optional single-line pointer to README only if requested).

## Order of work

Step 1 (request pack → you run queries/capture screenshots) → Steps 2–3 (fact sheet, analysis, figures) → Steps 4–5 (both drafts) → Step 6. No blocker if billing data is unavailable; FinOps uses labelled estimates.

## Progress

- [x] Plan approved and saved to `plan.md` (2026-12-16)
- [x] Step 1 — Data & evidence request pack complete (2026-12-16)
- [x] User returns exports/screenshots (2026-12-16; Q00–Q10 CSVs + 12-page Power BI PDF export; PNGs rendered from the PDF)
- [x] Step 2 — Fact sheet + limitations register — draft saved 2026-12-16 (`deliverables/fact_sheet.md`, `deliverables/known_limitations.md`); updated with Step 3 results (see below)
- [x] Step 3 — Analysis + figures — complete 2026-12-17 (`deliverables/analysis/step3_analysis.py`; 6 figures + 10 result tables + `step3_summary.md` + `run_log.txt` in `deliverables/evidence/figures/`; dashboard replication 33/36 match, 2 not recomputable; 0/72 FDR-significant lag tests; storm-vs-quiet pooled T1 +2.02% (n.s.); fact sheet §7)
- [x] Step 4 — Business report — complete 2026-12-17 (`deliverables/business_report/Quantalytics_Business_Report.tex` + 15-page PDF; TikZ architecture; 5 dashboard screenshots + Appendix C defect crops via `analysis/make_crops.py`; FinOps scenario table; numbers audited against fact sheet §7)
- [x] Step 5 — IEEE research paper — complete 2026-12-17 (`deliverables/paper/Quantalytics_Research_Paper.tex` + `refs.bib` + 8-page PDF; IEEEtran conference two-column; 4 tables, 4 figures (`fig2`–`fig5`); 21 verified references; appendix with definitions, estimators and evidence map; numbers audited against `fact_sheet.md` §7 and evidence CSVs)
- [x] Step 6 — Review & package — complete 2026-12-17 (all revision tasks executed, both PDFs rebuilt, changelog written, pushed to `main`)
- [ ] **Next Session / Post-Submission Roadmap:**
  1. **Zenodo DOI:** Upload the reproducibility package (`deliverables/zenodo/`) to Zenodo, obtain DOI, and insert it into paper §VIII and report Appendix A.
  2. **Q09 Qubit-Level Re-export:** Re-export full snapshot-level calibration rows (`q09_full_snapshots.csv`) using Databricks SQL and run the higher-power qubit panel regression model.
  3. **ArXiv Preparation & Submission Setup:** Package the IEEE research paper sources (`Quantalytics_Research_Paper.tex`, `refs.bib`, vector `.pdf` figures) into a clean tarball compliant with ArXiv LaTeX submission requirements (ensure `\bibliographystyle{IEEEtran}` and flattened inputs without subfolder references).

**Outstanding user inputs:** `author_info.md` filled 2026-12-16 ✓; confirm Power BI capture time/last refresh in `deliverables/evidence/screenshots/notes.md` (non-blocking); optional full `q09_daily_qubit_means.csv` re-export and adding the `unit` column to `q10_databricks_usage.csv`.
