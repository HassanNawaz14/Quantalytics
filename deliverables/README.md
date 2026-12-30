# Quantalytics — Final Deliverables

This folder holds the evidence and sources for the two new deliverables requested in `../plan.md`:

1. **Business report (PDF)** — stakeholder-facing summary of the Quantalytics platform and findings.
2. **IEEE research paper (PDF)** — two-column paper on IBM QPU calibration vs space-weather activity.

The existing `Phase3/Quantalytics_Phase3_Architecture_FinOps_Report_2026-10-25.pdf` remains the technical appendix.

## Ground rules

- **Document-only:** no changes to Gold/PBIP/ingestion or existing docs. Confirmed defects are documented as limitations (`known_limitations.md`, written in Step 2).
- **Frozen snapshot:** code at commit `8913357` (`chore/pause-ibm-schedule`); data as-of date from the captured exports/screenshots.
- **Traceable numbers:** every figure in both documents traces to `fact_sheet.md` and an evidence file in `evidence/`.
- **Toolchain:** MiKTeX (pdflatex/IEEEtran/latexmk); Python 3.11 (pandas, numpy, scipy, matplotlib, pypdf).

## Layout

```
deliverables/
  README.md                     # this file
  fact_sheet.md                 # verified numbers + evidence index (Step 2)
  known_limitations.md          # defect & data-quality register (Step 2)
  analysis/
    step3_analysis.py           # deterministic Step 3 script (seed 20261216; ~2 min run)
    make_crops.py               # deterministic dashboard defect crops for report Appendix C
  evidence/
    data_requests.md            # SQL pack + screenshot checklist (Step 1 — ready)
    inbox/                      # your CSV exports + errors.md + author_info.md
    screenshots/                # your PNGs + notes.md
    figures/                    # Step 3 figures (fig1–fig6, PDF+PNG), tables, summary, run log, Step 4 crops
  business_report/              # LaTeX source + Quantalytics_Business_Report.pdf
  paper/                        # IEEEtran source + refs.bib + Quantalytics_Research_Paper.pdf
```

## Current status (2026-12-17)

- [x] Plan saved to `../plan.md`
- [x] **Step 1 complete:** request pack + user exports (Q00–Q10 CSVs; 12-page Power BI PDF export; page PNGs rendered from the PDF in `evidence/screenshots/`).
- [x] **Step 2 complete:** `fact_sheet.md` (verified counts, coverage, pipeline audit, dashboard cross-check, evidence index) and `known_limitations.md` (H/M/L defect & limitation register).
- [x] **Step 3 complete (2026-12-17):** `analysis/step3_analysis.py` regenerates 6 figures, 10 result tables, `step3_summary.md` and `run_log.txt` in `evidence/figures/`; dashboard replication 33/36 match, 2 not recomputable; `fact_sheet.md` §7 records all recomputed results.
- [x] **Step 4 complete (2026-12-17):** `business_report/Quantalytics_Business_Report.tex` + 15-page PDF (cover, document control, executive summary, solution overview, data foundation, dashboard walkthrough, evidence-based findings, FinOps, recommendations, limitations, evidence index, glossary, defect-crop appendix); six defect crops in `evidence/figures/crop_*.png` via `analysis/make_crops.py`.
- [x] **Step 5 complete (2026-12-17):** `paper/Quantalytics_Research_Paper.tex` + `refs.bib` + 8-page PDF (IEEEtran conference two-column; abstract, Sections I–IX, Appendix A; 4 tables; 4 figures fig2–fig5; 21 verified references; numbers audited against `fact_sheet.md` §7 and the evidence CSVs).
- [ ] Step 6 — Review & package — **next**

## Headline findings from the snapshot

- Snapshot captured `2026-12-16T00:19:41Z`; IBM data `2026-02-24 → 2026-10-19`; Gold Kp ends `2026-09-25`; Gold `fact_environment` 1,832 rows, `fact_backend_daily` 665, `fact_qubit_calibration` 480,012.
- NOAA Kp covers 202/240 report days (2026-09-25 gap); 1,095 newer NOAA Bronze rows (3 files, 26 Oct–9 Nov) not yet in Silver; IBM collection stops after 19 Oct; dashboard Data Freshness shows 1,344 h.
- `init_error` is 100% NULL and `operational` 100% true; quarantine rows retained = 0; Gold audit `rows_updated = 0` everywhere and incremental `rows_inserted` includes candidate `fact_environment` rows (audit artifact).
- Dashboard descriptive cards (counts, averages, coverage, 26 storm / 87 quiet days, Health Index, T2/T1, SDs) replicate from the exports; row-level "T2 > 2×T1 = 0.4%" and Data Freshness are not recomputable.
- **Step 3 inferential results:** 0 of 72 lag correlations survive BH-FDR (strongest pooled T1 lag 7 r=0.125, 95% CI −0.04 to 0.28, q=0.34); storm-vs-quiet pooled daily T1 +2.02% (95% CI −2.19 to +6.29%, p=0.336; 0/16 FDR-significant); event study near-null (pooled T1 day 0 +0.38%, day +1 +2.38%, CIs span 0); placebo Kp shift +30 d gives r=0.133 ≈ strongest real lag; T1 trends negative (fez −2.13, kingston −3.01, marrakesh −6.01 µs per 30 d).
- Evidence gaps: `q09_daily_qubit_means.csv` was truncated to 1,000 rows (optional); `q10_databricks_usage.csv` lacks the `unit` column.

## What is still needed from you

1. Confirm Power BI capture time / last refresh in `evidence/screenshots/notes.md` (partially pre-filled; non-blocking).
2. Optional: re-export `q09_daily_qubit_means.csv` using **Download full results** and add the missing `unit` column in the Q10 usage query.
3. Step 6: cross-document consistency check and final packaging (both PDFs are now complete: business report 19 pp, IEEE paper 11 pp as of 2026-12-30).

## Publication packaging status (2026-12-31)

- `paper/Quantalytics_Research_Paper.tex` and `business_report/Quantalytics_Business_Report.tex` now include all Step-4 results and full appendix tables (`appendix_tables.tex` in each folder); both PDFs rebuilt with no undefined references.
- `zenodo/` is a standalone reproducibility package: run `pip install -r analysis/requirements.lock`, then `python analysis/step3_analysis.py` and `python analysis/step4_analysis.py --variant all` from the package root. Clean extraction was tested and reproduced the key tables; Docker was not available locally.
- `arxiv/` plus `../Quantalytics_arXiv.tar.gz` are the flattened arXiv source package (11 pp on clean compile).
- Research paper preprint published on Zenodo: https://doi.org/10.5281/zenodo.25804174.
- Software/reproducibility package published on Zenodo: https://doi.org/10.5281/zenodo.25792432 (inserted into paper/report; repository URL linked).
- Repository front page now links the paper DOI, software DOI, PDFs, evidence index, and `CITATION.cff`; GitHub release `v1.0.0` packages the release.
- Remaining items: submit to arXiv (choose categories/endorsement); optional B5 Q09 re-export; GitHub closed-PR refs retain old raw-file commits by user decision.
