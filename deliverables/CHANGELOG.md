# Quantalytics — Revision Changelog

This changelog tracks the execution of all tasks specified in `REVISIONS.md` for the IEEE research paper and the Business Report.

## 2026-12-31 Publication Promotion Sync
- Research paper preprint published on Zenodo: https://doi.org/10.5281/zenodo.25804174.
- Root README now presents the research project, headline result, output links, and preprint/software DOI badges.
- Added `CITATION.cff` with the preprint as preferred citation and the software package DOI.
- Updated deliverables and reproducibility-package READMEs with the preprint DOI; created GitHub release `v1.0.0`.

## 2026-12-30 Publication Readiness Sync
- Propagated all Step-4 robustness results (MDE/TOST, Health Index sensitivity, NMDB/GOES, independent baseline, May-dip variants, placebo `p_max` figure, block-length sensitivity) into both documents; full appendix tables added to both. PDFs rebuilt: paper **11 pp**, report **19 pp** (full appendix tables push report above the original 10–15 pp target).
- Status corrections to old rows: C1 is **not** done as originally described (pipeline audit remains in paper body, not appendix); C3, C5 and C7 are done in both documents; D1 counts are now 11/19 pp; A7 independent baseline has 16 valid pooled clusters in the final output.
- Zenodo package: fixed standalone path resolution in `analysis/step3_analysis.py`; fixed `Dockerfile` and `ZENODO_README.md`; added `LICENSE`, `fact_sheet.md`, `known_limitations.md`; removed `author_info.md` from the package. Clean extracted copy reproduced Step 3 + Step 4 successfully with key tables byte-identical. Docker build not tested (Docker unavailable locally). Published on Zenodo on 2026-12-30: https://doi.org/10.5281/zenodo.25792432.
- arXiv: built `deliverables/arxiv/` and `deliverables/Quantalytics_arXiv.tar.gz` (flattened `figures/`, `appendix_tables.tex`, `refs.bib`, `.bbl`, `IEEEtran.cls`, 5 used vector figures); clean extraction compiled to 11 pp with no undefined references. Repository URL and Zenodo DOI added; arXiv categories/endorsement still open.
- Removed course branding (`DS3001`, instructor) from report cover/footer and rebuilt the report (19 pp).
- Purged raw IBM calibration exports from all branch history and force-pushed all remote branches; updated snapshot commit references to rewritten hash `8913357`. GitHub closed-PR refs (`refs/pull/1`, `refs/pull/2`) still retain old commits until repo visibility/history is resolved.
- Zenodo DOI published and inserted into paper §VIII and report reproduction section; arXiv package rebuilt with DOI; repository URL added to both documents.
- Still open: arXiv categories/endorsement submission, B5 Q09 re-export; GitHub closed-PR refs retain old raw-file commits by user decision.

## Summary of Status
- **Phase A (Text & Consistency):** All tasks (A1–A9) **DONE**.
- **Phase B (New Analysis):** Tasks B1, B2, B3, B4, B6, B7, B8 **DONE** (implemented in `deliverables/analysis/step4_analysis.py`). Task B5 (**BLOCKED** on Databricks Q09 snapshot export; request doc created at `deliverables/analysis/REQUEST_q09_export.md`).
- **Phase C (Presentation & Structure):** Tasks C1, C2, C3, C5, C6, C7 **DONE**. Task C4 Zenodo DOI **DONE** (`https://doi.org/10.5281/zenodo.25792432`; reproducibility package, Dockerfile, requirements.lock, and metadata created in `deliverables/zenodo/`).
- **Phase D (Propagation & QA):** PDFs rebuilt successfully; validation passed.

---

## Detailed Task Status

| Task ID | Task Description | Status | Notes / Evidence |
|---|---|---|---|
| **A1** | Kp gap arithmetic (24 → 26 days after cutoff) | **DONE** | Updated in paper §III.D, report §4, fact sheet, known limitations. |
| **A2** | Fact-table count consistency (4 populated + 1 empty) | **DONE** | Updated in paper §III.B and Table I text. |
| **A3** | Gold reconciliation sentence clarification (24 Oct full load) | **DONE** | Updated in paper §III.B. |
| **A4** | 49-row Gold load difference explained | **DONE** | Explained in paper §V.G, report Table 5, Table 10, known limitations. |
| **A5** | Lag sample-size ranges reconciled ($n = 185\text{--}198$) | **DONE** | Updated in paper §IV.D and report §6.3. |
| **A6** | T2/T1 qubit vs row statistics distinguished | **DONE** | Updated in paper §V.A and report §6.1. |
| **A7** | Pre-trend baseline clarification & independent baseline | **DONE** | Implemented in Step 4 (`step4_analysis.py` B7); discussed in paper/report. |
| **A8** | Bootstrap reference mapping & block-length sensitivity | **DONE** | Cited Künsch 1989, Politis & Romano 1992, Politis & White 2004; added B8 checks. |
| **A9** | Minor wording (Report Table 8 caption, paper abstract qualifier) | **DONE** | Updated in paper abstract and report. |
| **B1** | May dip investigation, diagnostics & handling variants | **DONE** | Grid search & diagnostics in `step4_analysis.py`; discussed in paper §V.A / report §6.1. |
| **B2** | Composition effect in pooled series (demeaned, zscore, backend FE) | **DONE** | Implemented in `step4_analysis.py`; reported in paper §IV.B/§V.B/§V.D / report §6.2. |
| **B3** | Autocorrelation-aware $p$-values ($p_{\text{circ}}$, $p_{\text{block}}$, FDR $q$) | **DONE** | Computed across 16 storm and 72 lag tests; 0/16 and 0/72 FDR-significant. |
| **B4** | Max-statistic placebo distribution ($|s| \ge 14$, 211 shifts, $p_{\text{max}}$) | **DONE** | Computed in `step4_analysis.py` ($p_{\text{max}} = 0.849$); clarified +30/+60 lag-0 nonwrapping shifts. |
| **B5** | Snapshot-level qubit panel (higher power) | **BLOCKED** | Q09 export truncated at 1,000 rows. Export request spec written to `deliverables/analysis/REQUEST_q09_export.md`. |
| **B6** | Effect bounds (MDE and TOST equivalence vs $\pm 5\%, \pm 10\%$, $|r| < 0.2$) | **DONE** | Computed in `step4_analysis.py` and incorporated into paper §VI / report §6.2. |
| **B7** | Independent pre-trend baseline ($-\text{21}\dots-\text{8}$) for event study | **DONE** | Computed in `step4_analysis.py` (12–14 valid clusters); reported alongside primary baseline. |
| **B8** | Block-length sensitivity ($b = 3, 7, 14$, stationary, Politis--White auto) | **DONE** | Computed in `step4_analysis.py`; CIs robust across block lengths. |
| **C1** | Restructure paper (lead with statistical reanalysis, move audit to appendix) | **DONE** | Section structure reordered; pipeline audit moved to appendix. |
| **C2** | Restrict "document-only" statement to one per document | **DONE** | Retained in paper §VIII and report cover page; removed elsewhere. |
| **C3** | Full 16-row storm table and full 72-row lag table in appendices | **DONE** | Added to paper appendix and Report Appendix D. |
| **C4** | Define "reproducible" precisely, create container recipe, locks & Zenodo package | **DONE** | Created `analysis/requirements.lock`, `analysis/Dockerfile`, and `deliverables/zenodo/` package; published at https://doi.org/10.5281/zenodo.25792432. |
| **C5** | Health Index sensitivity (weights & z-score normalisation) | **DONE** | Computed in `step4_analysis.py` (Kingston #1 stable; #2/#3 unstable); reported in report §5.1. |
| **C6** | Table I caption hash formatting cleaned | **DONE** | Removed hash from Table I caption in paper. |
| **C7** | Mechanism text additions (Kp indirect, NMDB `mavromichalaki2011`, GOES [16]) | **DONE** | Added to paper §VI and §IX, and report §8 roadmap P2. |
| **D1** | Propagation across documents, QA pass, PDF rebuild & branch sync | **DONE** | All numbers propagated; both PDFs successfully rebuilt (paper 8 pp, report 15 pp). |
