# Quantalytics — Final Deliverables

This folder holds the evidence and sources for the two new deliverables requested in `../plan.md`:

1. **Business report (PDF)** — stakeholder-facing summary of the Quantalytics platform and findings.
2. **IEEE research paper (PDF)** — two-column paper on IBM QPU calibration vs space-weather activity.

The existing `Phase3/Quantalytics_Phase3_Architecture_FinOps_Report_2026-10-25.pdf` remains the technical appendix.

## Ground rules

- **Document-only:** no changes to Gold/PBIP/ingestion or existing docs. Confirmed defects are documented as limitations (`known_limitations.md`, written in Step 2).
- **Frozen snapshot:** code at commit `dd51b48` (`chore/pause-ibm-schedule`); data as-of date from the captured exports/screenshots.
- **Traceable numbers:** every figure in both documents traces to `fact_sheet.md` and an evidence file in `evidence/`.
- **Toolchain:** MiKTeX (pdflatex/IEEEtran/latexmk); Python 3.11 (pandas, numpy, scipy, matplotlib, pypdf).

## Layout

```
deliverables/
  README.md                     # this file
  fact_sheet.md                 # verified numbers + evidence index (Step 2)
  known_limitations.md          # defect & data-quality register (Step 2)
  evidence/
    data_requests.md            # SQL pack + screenshot checklist (Step 1 — ready)
    inbox/                      # your CSV exports + errors.md + author_info.md
    screenshots/                # your PNGs + notes.md
    figures/                    # generated figures/tables for the documents
  business_report/              # LaTeX source + Quantalytics_Business_Report.pdf
  paper/                        # IEEEtran source + refs.bib + Quantalytics_Research_Paper.pdf
```

## Current status (2026-12-16)

- [x] Plan saved to `../plan.md`
- [x] **Step 1 complete:** request pack + user exports (Q00–Q10 CSVs; 12-page Power BI PDF export; page PNGs rendered from the PDF in `evidence/screenshots/`).
- [x] **Step 2 draft saved:** `fact_sheet.md` (verified counts, coverage, pipeline audit, dashboard cross-check, evidence index) and `known_limitations.md` (H/M/L defect & limitation register).
- [ ] Step 3 — Analysis + figures — **next session**
- [ ] Step 4 — Business report
- [ ] Step 5 — IEEE paper
- [ ] Step 6 — Review & package

## Headline findings from the snapshot

- Snapshot captured `2026-12-16T00:19:41Z`; IBM data `2026-02-24 → 2026-10-19`; Gold Kp ends `2026-09-25`; Gold `fact_environment` 1,832 rows, `fact_backend_daily` 665, `fact_qubit_calibration` 480,012.
- NOAA Kp covers 202/240 report days (2026-09-25 gap); 1,095 newer NOAA Bronze rows (3 files, 26 Oct–9 Nov) not yet in Silver; IBM collection stops after 19 Oct; dashboard Data Freshness shows 1,344 h.
- `init_error` is 100% NULL and `operational` 100% true; quarantine rows retained = 0; Gold audit `rows_updated = 0` everywhere and incremental `rows_inserted` includes candidate `fact_environment` rows (audit artifact).
- Dashboard cards for row counts, averages, coverage, storm (26) and quiet (87) days match the exports; correlation/effect cards remain exploratory (to be recomputed in Step 3).
- Evidence gaps: `q09_daily_qubit_means.csv` was truncated to 1,000 rows (optional); `q10_databricks_usage.csv` lacks the `unit` column.

## What is still needed from you

1. Fill in `evidence/screenshots/notes.md` (partially pre-filled) — confirm Power BI last refresh, PBIX file used, and "nothing else to add".
2. Fill in `evidence/inbox/author_info.md` — author names, affiliation, emails, course/instructor, print date, and confirm page targets (business report ~10–15 pp, IEEE paper ~6–8 pp).
3. Optional: re-export `q09_daily_qubit_means.csv` using **Download full results** (currently only 1,000 rows / through 3 Mar 2026) and add the missing `unit` column in the Q10 usage query.
4. Next session: I run the statistical analysis + figures (Step 3), then draft the business report (Step 4) and IEEE paper (Step 5) from `fact_sheet.md` + `known_limitations.md`.
