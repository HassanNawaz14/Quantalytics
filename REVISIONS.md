# Quantalytics: Remaining Revisions (Round 2)

> **Status 2026-12-30:** Source propagation and QA are complete except R7.8 Zenodo DOI (blocked on upload), R7.6/B5 Q09 export (blocked on Databricks re-export), and R7.7 optional paper restructure (pipeline audit remains in body; paper 11 pp). See `plan.md` "Publication Readiness Audit" for the current open blockers (Zenodo DOI, arXiv categories, public-repo raw-data decision).

Follows `QUANTALYTICS_REVISION_TASKS.md` (round 1). Round 1 items A1–A9, C2, C6 and the Table III `p_circ` column are DONE and verified. Everything below is still open. Same ground rules as round 1: edit sources not PDFs, do not touch pipeline/dashboard code, keep seed `20261216`, propagate every changed number to paper, report, `fact_sheet.md`, `known_limitations.md` and `evidence/figures/*`, report results honestly (if a new analysis changes a conclusion, change the narrative).

---

## R0. Status check first (do this before anything else)

1. Read `deliverables/CHANGELOG.md`, `evidence/figures/step4_*`, `step4_summary.md` and the run log. List which round-1 tasks B1–B8 actually produced outputs (May dip, demeaned pooling, circular-shift p-values, max-statistic placebo, MDE/TOST, block-length sensitivity, independent pre-trend baseline).
2. For any B task with **no output**, implement it in `step4_analysis.py` exactly as specified in round 1 before writing text about it. For any with output, **use the real values from those files**: do not copy numbers from this file.
3. Confirm `step3_analysis.py` baseline still reproduces (pooled T1 storm +2.02%, p=0.336; lag-7 r=0.125; +30d placebo r=0.133).

---

## R1. Paper and report are out of sync (highest priority)

**Problem:** Report Table 10 (page 14) cites a May common-mode shift (`2026-05-15`…`2026-06-03`) and `p_max = 0.849`, but neither is described anywhere in the report body or in the paper.

**Change:** every figure in Table 10 must be explained in the body of **both** documents, with values taken from step4 outputs (R0).
- **May shift, paper:** new short paragraph at the end of §V.B (Calibration Evolution): window dates (plain text, e.g. "15 May–3 June 2026", **VERIFY**), that all three backends drop together, that its cause is not established (state a cause only if evidenced), and the table of variants (original vs window-excluded vs detrended/first-differenced vs level-shift dummy) for the three T1 trends, pooled T1 storm contrast, pooled T1 lag-7 r and max |r|. Add one line to §VII internal validity.
- **May shift, report:** paragraph in §6.1 right after the sentence "Figure 8 shows that the largest feature is a sharp, synchronised dip in May", plus the variants table (small, can go in Appendix D).
- **Max-statistic placebo, paper:** replace/extend the placebo paragraph in §V.F: describe the all-shifts distribution of max |r| over the 72 cells, observed max (0.174, marrakesh T1 lag 1), `p_max` and the +30/+60 points; add the histogram figure (`step4_placebo_max_distribution`). Update the sentence in §VI ("Why the null is plausible") and §IX to mention it.
- **Max-statistic placebo, report:** §6.3 after the "+30-day shift" sentence; Table 6 row "BQ3 lags" gets `p_max`; Fig. 11 area or new Fig. with the histogram.
- If any number in Table 10 does not match step4 output, fix the table.

## R2. Dangling claims in the paper

1. **§IV.C** says CIs have "sensitivity to block lengths 3, 7 and 14 days and to stationary resampling (Sec. V)" but Section V reports none of it. Add a block-length sensitivity table (pooled T1 storm CI, pooled T1 lag-7 CI, three T1 trend CIs at 3/7/14 days, plus Politis–White length if computed) in §V.F or an appendix, with one sentence saying whether conclusions change. If the stationary bootstrap was **not** run, delete "and to stationary resampling". If it was run, add reference Politis & Romano (1994), *J. Amer. Statist. Assoc.* 89(428):1303–1313 (VERIFY) and report it.
2. **Table III shows `p_circ` but §IV.C never defines it.** Add to §IV.C: circular-shift null (shift the storm/quiet label vector along the calendar over all shifts, preserving clustering) and, if computed, block permutation. Add to §IV.D the circular-shift null for lag correlations.
3. **Say which p feeds q.** State in the Table III caption and §IV.C whether q is BH-adjusted from the whole-day p or from `p_circ`. If q is still from the whole-day p, recompute q from `p_circ` as well (round-1 B3 required it) and add both columns to the appendix table (R4).
4. **§V.C** results text: add the `p_circ` values (e.g. kingston T2/T1 0.063, marrakesh T1 0.286) and the lag-cell `p_circ`/FDR outcome (does anything survive?). Mirror in report §6.2/§6.3.

## R3. May dip described inconsistently

- Report Table 10 row says "simultaneous drop across fez and kingston", but Fig. 8 caption and the data say all three backends. **VERIFY** per-backend in step4 output and make every mention consistent (paper, report, `known_limitations.md`).
- Same row contains raw backtick/quote artifacts around the dates (` ‘2026-05-15‘ `). Rewrite as plain text "15 May–3 June 2026" and rebuild.

## R4. Report page 15 overflow

- Appendix A "Reproduction" paragraph: the inline command `python deliverables/analysis/step3_analysis.py and python deliverables/analysis/step4_an…` runs off the right margin and is cut off. Put the commands in a code block (one per line) or enable line breaking for the path. Check the rendered PDF: no text clipped on any page. Also grep both documents for other long `\texttt`/inline paths (paper Appendix "Evidence map" file names) and fix any overfull lines.

## R5. Paper §IV.H still describes one script

- "All recomputations are produced by one deterministic script (`step3_analysis.py` …)" → two scripts (`step3_analysis.py`, `step4_analysis.py`), same seed, plus `analysis/requirements.lock` and `analysis/Dockerfile`. Make it consistent with §VIII.

## R6. "Reproducible warehouse" wording vs. unscheduled pipeline

§VIII now correctly says the live pipeline is not scheduled; the title, abstract and conclusion still call the **warehouse** reproducible.
- **Title:** "Quantalytics: An Auditable Medallion Warehouse and Reproducible Evidence-Based Reanalysis of Space-Weather Associations with Superconducting-Qubit Calibration". Apply it and note it in the CHANGELOG so the author can revert.
- **Abstract:** "This paper reports Quantalytics, a reproducible Bronze–Silver–Gold medallion warehouse…" → "…an auditable Bronze–Silver–Gold medallion warehouse… and a reproducible reanalysis from a frozen snapshot".
- **§IX first sentence:** "a reproducible medallion warehouse and independent reanalysis" → "an auditable medallion warehouse and a reproducible independent reanalysis".
- Keep "reproducibility" in Index Terms. Check the report: title is fine; grep for "reproducible" and apply the same logic.

---

## R7. Items from round 1 still not done

### R7.1 Full tables in appendix (C3)
- **Paper Table III** stays as the 8 selected rows; change caption to say "selected rows; all 16 tests in Appendix". New appendix table, all 16 storm tests: Metric, Series, Δ%, 95% CI, p (whole-day), `p_circ`, `p_blockperm` (if computed), g, q. Source: the storm-vs-quiet table in `evidence/figures/`.
- New appendix lag table, 72 rows (or compact): metric, series, lag, n, r, 95% CI, p, q, `p_circ`.
- **Report:** new Appendix D with the same two tables (plus the May-variants and block-length tables from R1/R2) and references from §6.2/§6.3.

### R7.2 Bound the effect (B6): MDE and equivalence
- If missing from step4: SE ≈ (CI_hi − CI_lo)/(2×1.96); MDE(80% power, α=0.05) ≈ 2.8×SE (pooled T1 storm should land near ≈6%); TOST with 90% bootstrap CIs vs margins ±5% and ±10% of the quiet mean (and |r|<0.2 for lags). Report honestly if ±5% is **not** established.
- **Paper:** replace the informal "rules out average effects above roughly +6%…" in §VI with the MDE/TOST statement; one clause in the abstract; appendix table. **Report:** §6.2 and Table 6.

### R7.3 Health Index sensitivity (C5)
- Weights (T1,T2,readout): (0.4,0.3,0.3) baseline (must reproduce 100.0 / 72.0 / 68.2), (⅓,⅓,⅓), (0.6,0.2,0.2), (0.2,0.2,0.6), plus z-score normalisation. Report ranks and values.
- **Report:** one sentence in §5.1 + small appendix table. **Paper:** one sentence in the Appendix "Definitions". Word it by the actual result.

### R7.4 Exposure/mechanism text (C7)
- **Paper §VI "Why the null is plausible":** add that Kp does not measure the particle/radiation flux reaching a shielded dilution refrigerator and that neutron-monitor counts (NMDB, nmdb.eu) or GOES proton flux (NOAA SWPC, already [19]) would be more direct. Same in §IX Future Work. If citing NMDB, add Mavromichalaki et al. (2011), *Adv. Space Res.* 47(12):2210–2222 (VERIFY).
- **Report §8:** one line under the P2 re-analysis row naming these exposures and a snapshot-level panel.

### R7.5 Independent pre-trend baseline (B7), if not already done
- If step4 has the baseline −21…−8 event study with output, add one sentence to §V.E and report §6.4 with offsets −7…−1 and the valid-cluster count. If it has no output and valid clusters would be fewer than ~8, keep the current wording ("zero-centred by construction") and say why in the CHANGELOG.

### R7.6 Snapshot-level panel (B5): data request only
- Check `deliverables/analysis/REQUEST_q09_export.md` exists; if not, create it (full qubit-day table, or snapshot-level rows from `fact_qubit_calibration` with UTC timestamp; preferred). Do **not** write result text. Make sure §IX Future Work and §VII contain the one-sentence panel suggestion.

### R7.7 Restructure the paper (C1), last
- Do this after all new content is in, to keep within the IEEE page budget.
- Contributions list already leads with the reanalysis (done). Now shorten §III.C–D and §V.G to one compact paragraph each (26/26 success, idempotent replay, 33/36 replicated, 0 quarantine rows) and move **Table IV, the audit-artifact paragraph, the 1,095 pending NOAA rows, the Gold count reconciliation (482,527 and the 49-row explanation) and the dashboard rendering defects** to a new "Appendix: Pipeline audit details". Keep every cross-reference and table number valid.

### R7.8 Zenodo DOI (C4): leave
- Do **not** add a DOI until the author supplies it. Verify `deliverables/zenodo/` has `ZENODO_README.md` and `.zenodo.json`; if IBM raw rows are not redistributable under IBM terms, the package should contain derived daily tables only.

---

## QA checklist
- [ ] R0 status check done; every number in the docs traces to a step3/step4 output.
- [ ] Every row of report Table 10 is explained in the report body and in the paper where relevant.
- [ ] No "(Sec. V)" or other cross-reference points to content that does not exist.
- [ ] Table III caption states which p drives q; appendix tables present in both documents.
- [ ] Abstract, §VI, §IX and report Executive Summary and Table 6 match final results (0/16, 0/72, `p_max`, MDE).
- [ ] No overflow or clipped text in either PDF; IEEE page count noted; references renumbered and all `[n]` resolve.
- [ ] `known_limitations.md` and `fact_sheet.md` updated; `deliverables/CHANGELOG.md` extended with R-IDs as DONE / BLOCKED (reason), including the title change (R6).

## Suggested order
R0 → R2 → R3, R4, R5 (quick fixes) → R1 and R7.2/R7.5 (results into text) → R6 → R7.1, R7.3, R7.4 → R7.7 (restructure last) → R7.6, R7.8 → QA checklist.
