# Quantalytics: Revision Tasks for Coding Agent

Targets: IEEE paper ("Quantalytics: A Reproducible Medallion Warehouse and Evidence-Based Reanalysis...") and the 15-page Business Report (DS3001). Both are built from a frozen snapshot (2026-12-16, commit `dd51b48`). All locations below are given as document section + quoted anchor text. Search the sources for the anchor text rather than relying on page numbers.

---

## 0. Ground rules (read first)

1. **Find the sources.** Glob for `**/*.tex`, `**/*.bib`, `deliverables/**`, `evidence/**`, `fact_sheet.md`, `known_limitations.md`. Edit sources, never the PDFs. If a source is not in the repo, stop and report it as BLOCKED.
2. **Do not touch pipeline code**: no Bronze/Silver/Gold notebooks, collectors, job specs, DAX or PBIP. Only edit `deliverables/` (docs + analysis) and evidence files.
3. **Do not edit `step3_analysis.py` behavior.** New analyses go in `deliverables/analysis/step4_analysis.py`, which imports or copies the loaders and definitions from step3. Keep seed `20261216`. Prefer already-pinned libs (Python 3.11.9, pandas 3.0.6, numpy 2.4.6, scipy 1.17.1, matplotlib 3.11.1); add no new dependencies.
4. **Baseline first.** Run step3 and confirm it reproduces: pooled T1 storm 188.89 vs 185.15 µs, +2.02%, CI [−2.19, +6.29], p=0.336, g=0.215; lag-7 pooled T1 r=0.125; +30d placebo r=0.133; 0/16 and 0/72 FDR. If not, stop and report.
5. **Propagate every changed number** to: paper, report, `fact_sheet.md`, `known_limitations.md`, `evidence/figures/*` tables. Grep for old values after each change.
6. **Report outcomes honestly.** If a new analysis changes a conclusion (e.g. a cell survives FDR), update abstract, discussion, conclusion and report executive summary accordingly. Do not force the null.
7. Items marked **VERIFY** must be checked against data before wording is written.
8. At the end: rebuild both PDFs, check IEEE page count and that no figure/table is broken, and write `deliverables/CHANGELOG.md` listing every task ID as DONE / BLOCKED (reason).

Task order = Phase A (text fixes) → Phase B (new analysis, depends on step4) → Phase C (presentation, depends on B results).

---

## PHASE A: Text and consistency fixes

### A1. Kp gap arithmetic (24 → 26)
- **Problem:** "5 days before + 7 internal gaps + 24 after the cutoff" sums to 36, but missing Kp days = 240 − 202 = 38. Days from 26 Sep to 21 Oct inclusive = 26.
- **Where:** Paper §III.D ("...and 24 follow the 25 September cutoff"); Report §4 "Space-weather coverage" ("24 days after the archive ends on 25 September"); Report Table 3 row "Kp coverage" is already "38 missing days" (leave).
- **Change:** 24 → 26 in both. Grep `fact_sheet.md`, `known_limitations.md` for the same phrase. Do not change unrelated "24" (24 Feb, 24 Oct).
- **VERIFY:** count days in `q08_env_daily.csv` within 2026-02-24..2026-10-21 lacking canonical Kp = 38; split 5 / 7 / 26.

### A2. Fact-table count differs between documents
- **Where:** Paper §III.B ("four fact tables, qubit calibration (480,012), backend-day (665), environment (1,832) and pipeline runs (25)"); Report §3 and Table 2 ("5 facts", including `fact_quarantine`, 0 rows).
- **Change:** Paper → "five fact tables (four populated; `fact_quarantine` is empty)". Update the paper's Table I row or text if it states a fact count. Keep the report as is.

### A3. Gold reconciliation sentence is ambiguous
- **Where:** Paper §III.B last sentence: "The Gold facts reconcile exactly: 480,012 + 1,832 + 665 + 18 = 482,527."
- **Change:** Rewrite so it states it is the **24 October full Gold load**: "The 24 October full load inserted 482,527 rows = 480,012 (qubit calibration) + 1,832 (environment) + 665 (backend-day) + 18 (pipeline-run audit rows existing at that time)." Do not place it next to "pipeline runs (25)" without that explanation.
- **VERIFY:** that 18 equals the number of audit rows existing at the 24 Oct load (`q07_gold_runs.csv`). If not, derive the correct decomposition and use it.

### A4. 49 rows unexplained in the Gold full load
- **Fact:** the load read 482,576 rows and inserted 482,527; the difference is 49.
- **Where:** Paper §V.G (sentence "Gold full load on 24 October read 482,576 rows and inserted 482,527 in 150 s"); Report Table 5 row "Gold full rebuild (24 Oct)".
- **Change:** Add one sentence explaining the 49 rows. **VERIFY** by reading the Gold notebook/log and `q07_*.csv` (read only). If it cannot be determined, write "49 input rows are not accounted for in the log" and add it as a new medium-severity audit-artifact in the Report Table 10 audit row, in §V.G "audit artifacts" of the paper, and in `known_limitations.md`.

### A5. Lag sample-size ranges disagree
- **Where:** Paper §IV.D "(n = 185–198)"; Report §6.3 "n ≈ 187–198".
- **Change:** Compute actual min/max `n` from the lag-correlations result table in `evidence/figures/`, use the same range in both. Add per-cell `n` column to the full lag table in the appendix (see C3).

### A6. Two different statistics conflated (T2/T1 qubits vs rows)
- **Where:** Paper §V.A last sentence ("Two fez qubits have per-qubit mean T2/T1 > 1.5 (maximum 6.8), consistent with the dashboard's 0.4% implausible-ratio flag"); Report §6.1 ("...consistent with the dashboard's warning card for implausible ratios").
- **Problem:** 2 of 468 qubits (0.43%) uses a different unit (qubit means) and threshold (>1.5) than the dashboard's row-level T2 > 2×T1 share (0.4%).
- **Change:** Delete "consistent with...". Replace with: "Two fez qubits have per-qubit mean T2/T1 above 1.5 (maximum 6.8). This is a qubit-level quantity and is not comparable to the dashboard's row-level share of T2 > 2T1 (0.4%), which cannot be recomputed from the exports." Keep Paper §III.E/§VII statements that the share is non-recomputable.

### A7. Pre-trend claim is circular
- **Where:** Paper §V.E ("pre-window offsets from −7 to −1 stay within −0.83% to +0.40%, indicating no systematic pre-trend"); Report §6.4 ("pre-window offsets stay between −0.83% and +0.40%") and Fig. 12 caption if it claims the same.
- **Problem:** The baseline is the mean of days −7..−1, so offsets in that window average ≈ 0 by construction.
- **Change (immediate):** Remove the "no systematic pre-trend" inference. Replace with: "Offsets in days −7 to −1 are zero-centred by construction because they define the baseline."
- **Change (preferred, implemented in step4, task B7):** recompute event study with baseline = days −21..−8 (require ≥3 known non-storm days; exclude baseline days that belong to another storm cluster). Report offsets −7..−1 against this independent baseline as the pre-trend check, with the number of valid clusters. Keep the original −7..−1 baseline results as primary. If fewer than ~8 clusters remain valid, keep only the immediate change and state why.

### A8. Bootstrap reference mismatch and block length
- **Where:** Paper contribution 3 ("7-day moving-block bootstrap CIs [18]"), §II.E and §IV.C ("circular moving-block bootstrap [18]"), reference [18] (Politis & Romano 1994 = *stationary* bootstrap with random block lengths; the paper uses fixed-length circular blocks).
- **Change:**
  1. Add references and cite alongside or instead of [18] where the method is described: Künsch (1989), "The jackknife and the bootstrap for general stationary observations," *Ann. Statist.* 17(3):1217–1241; Politis & Romano (1992), "A circular block-resampling procedure for stationary data," in *Exploring the Limits of Bootstrap*, Wiley, pp. 263–270; Politis & White (2004), "Automatic block-length selection for the dependent bootstrap," *Econometric Reviews* 23(1):53–70. Keep Politis & Romano 1994 only if the stationary bootstrap is actually run as a sensitivity check. Renumber IEEE references and in-text cites. **VERIFY** bibliographic details before inserting.
  2. Add block-length sensitivity (task B8) and one sentence in §IV.C/§IV.F + report §6 method box.

### A9. Minor wording
- **Report Table 8 caption:** "$0.30 per DBU-hour" → "$0.30 per DBU" (a DBU already includes the time dimension; the table's arithmetic already uses per-DBU).
- **Paper abstract:** after "T1 trends are negative for all three backends (−2.1 to −6.0 µs per 30 days)" add "(95% CIs exclude zero for two of three)". Apply the same qualifier wherever the paper/report summarises trends in one line without it (Contribution/Conclusion if present; Report exec summary already has it).

---

## PHASE B: New analysis (`deliverables/analysis/step4_analysis.py`)

**Shared definitions (identical to step3):** day-level series (unweighted mean of backend daily means per day); storm = daily max Kp ≥ 5 (26 days), quiet = < 3 (84 with data), unsettled otherwise; lags 0,1,2,3,5,7; metrics T1/T2/readout (3) × series fez/kingston/marrakesh/pooled (4) × 6 lags = 72 cells; storm family = 4 metrics × 4 series = 16 tests; BH-FDR within each family. Inputs: `q02_daily_backend.csv`, `q08_env_daily.csv`. Make step4 accept a `--variant` flag so every analysis below runs under `raw`, `demeaned` (B2) and `dip_handled` (B1). Outputs: new tables/figures into `evidence/figures/` with a `step4_` prefix, plus `step4_summary.md` and run log.

### B1. Investigate and handle the May dip (highest impact)
- **Observation:** a sharp, simultaneous T1/T2 drop on all three backends (≈ mid-May to early June 2026; Paper Fig. 1, Report Fig. 8). It is currently noted but not analysed, and it distorts OLS trends (esp. kingston), and lag correlations on non-stationary levels.
- **Steps:**
  1. Locate the window from data: compute pooled and per-backend daily T1 deviations from a centred rolling median; find start/end dates (use CUSUM or a grid-search for two breakpoints in numpy/scipy only).
  2. Diagnose before claiming a cause: check snapshot counts per backend-day, null rates, and qubit composition during the window; check whether the change is across all qubits or a subset (use `q06_qubit_summary.csv` if possible). Optionally web-search public IBM maintenance/calibration notices for those dates. State a cause only if evidenced; otherwise call it an "unexplained common-mode shift".
  3. Re-run under handling variants: (a) level-shift dummy for the window in the trend regressions; (b) exclusion of the window; (c) detrended series (subtract a per-backend 30-day rolling median) and (d) first-differenced series for lag correlations and storm contrasts.
  4. Output a comparison table: original vs variants for T1/T2/readout trends (3 backends, 30-day slope + CI), pooled T1 storm contrast (Δ%, CI, p), pooled T1 lag-7 r, and max |r| across 72 cells.
- **Docs:** Paper new subsection under §V.A or §V.F ("Common-mode shift in May") + one line in §VII internal validity; Report §6.1 paragraph + new risk row (medium) in Table 10 + `known_limitations.md`.

### B2. Composition effect in pooled series
- **Problem:** the pooled day value is an unweighted mean of whichever backends reported; kingston sits ≈100 µs above fez, so missing days create artificial jumps correlated with calendar structure.
- **Steps:** build `pooled_demeaned`: subtract each backend's own mean over covered days (also provide z-score version), then average across backends reporting that day; convert effects to % of the pooled quiet mean level. Also provide a backend fixed-effects estimate: metric ~ storm + backend FE, CI by day-level circular block bootstrap (numpy OLS, no statsmodels).
- **Report:** count of days with 3 / 2 / 1 / 0 backends and the number of storm and quiet days with fewer than 3 backends. Re-run pooled storm contrast, pooled lags, pooled event study with the demeaned series and compare with raw.
- **Docs:** Paper §IV.B (estimator definition) and §V.B/V.D (compare), Report §6 method box + §6.2.

### B3. Autocorrelation-aware p-values (replace anticonservative permutation as the primary p)
- **Storm contrast:** two additional p-values per test: (i) circular-shift of the storm/quiet label vector along the calendar (all shifts 1..N−1, preserving clustering); (ii) block permutation of 7-day blocks of labels. Keep the existing whole-day permutation p. Add columns `p_circshift`, `p_blockperm`; recompute BH-FDR q on the 16-test family for each.
- **Lag correlations:** for each of the 72 cells, a circular-shift null distribution of r (shift Kp along the calendar grid, preserve NaNs, recompute complete-case r) → `p_circshift`; BH-FDR over 72.
- **Docs:** Paper §IV.C/§IV.D (methods), Table III (extra column), §V.B/V.C; flag explicitly that the nominal cells (kingston T2/T1 p=0.028; marrakesh T1 lag-1 p=0.016) are re-evaluated. Report §6.2/§6.3.

### B4. Placebo as a distribution (max-statistic test)
- **Steps:** for every integer circular shift s of the Kp series with |s| ≥ 14 (avoid near-alignment with the real series), recompute all 72 Pearson r and record `T_s = max |r|` over the 72 cells (also the pooled-T1-only max). Observed `T_obs` = 0.174 (marrakesh T1 lag-1). Compute `p_max = (1 + #{T_s ≥ T_obs}) / (1 + n_shifts)`. Mark the existing +30 and +60 placebos as points on the distribution.
- **Caveat to document:** Kp ends 25 Sep, so wrap-around pairs calendar ends; state this and, as a sensitivity check, repeat with non-wrapping shifts (use only overlapping dates).
- **Output:** table + figure `step4_placebo_max_distribution` (histogram of `T_s` with observed line, +30/+60 marked).
- **Docs:** Paper §V.F (replace "two placebo shifts" framing with the distribution; keep the +30/+60 numbers), abstract placebo sentence, Conclusion; Report §6.3 + Table 6 row "BQ3 lags".

### B5. Higher-power snapshot/qubit-level panel (STRETCH; BLOCKED on data)
- **Blocker:** the qubit-day export (`q09`) is truncated at 1,000 rows. Agent cannot query Databricks. Create `deliverables/analysis/REQUEST_q09_export.md` telling the user exactly what to export: either (a) the full qubit-day table (468 qubits × ~225 days: `qubit_id, backend, date, mean_t1, mean_t2, mean_readout, n_snapshots`), or (b) snapshot-level rows from `fact_qubit_calibration` (480,012 rows) with a UTC timestamp column. Prefer (b).
- **If the data arrives:** model `log(T1_{q,snapshot})` ~ Kp exposure + qubit fixed effects + backend×week fixed effects, exposure = mean and max Kp over the 24 h preceding the snapshot UTC timestamp (Kp is 3-hourly), plus daily lags 1,2,3,5,7; inference by 7-day circular block bootstrap over days (or cluster-robust by day). Report effect in % per unit Kp and FDR across lags.
- **If not available:** do not write result text. Only: (i) add one sentence to Paper §IX Future Work and §VII ("a snapshot-level panel with qubit fixed effects would raise power"), (ii) add a sentence in §III.A stating timestamp handling, **VERIFY** that IBM snapshot times and NOAA Kp are both UTC and how snapshots map to dates; if undocumented, write "date assignment follows the Gold date dimension (UTC assumed)" only if that is true; otherwise add to `known_limitations.md`.

### B6. Bound the effect (MDE + equivalence)
- **Steps:** from bootstrap CIs, SE ≈ (CI_hi − CI_lo) / (2 × 1.96). Minimum detectable effect at α=0.05 two-sided, 80% power ≈ 2.8 × SE. Sanity check: pooled T1 storm contrast should give roughly SE ≈ 2.2%, MDE ≈ 6%. Add TOST equivalence: 90% bootstrap CI vs margins ±5% and ±10% of the quiet mean; report which margins are established. Do this for pooled T1, T2, readout, T2/T1 and for lag r (equivalence margin |r| < 0.2 with Fisher-z or bootstrap).
- **Docs:** Paper §VI first paragraph (replace informal "rules out above +6%" with MDE/TOST statement), abstract (one clause), appendix table; Report §6.2 + Table 6. Report honestly if ±5% is *not* established.

### B7. Independent pre-trend baseline for event study (see A7)
Implement baseline −21..−8; output offsets −7..+7; report valid cluster count; add to Fig. 4 / Fig. 12 only as a secondary panel or a separate appendix figure.

### B8. Block-length sensitivity
Re-run pooled T1 storm contrast CI, pooled T1 lag-7 CI, and the three T1 trend CIs at block lengths 3, 7, 14 days (and the Politis–White automatic length if it can be computed with numpy/scipy). Small table in the paper appendix and report appendix; one sentence in §IV.C stating whether conclusions change.

---

## PHASE C: Presentation and structure

### C1. Restructure the paper (after Phase B results exist)
- **Problem:** the pipeline audit competes with the statistics for space.
- **Change (paper only; the report keeps its full audit):**
  1. Contributions list: lead with the statistical reanalysis and negative finding; pipeline/replication items follow.
  2. Shorten §III.C-D and §V.G to one compact paragraph each (headline: 26/26 success, idempotent replay, 33/36 replicated, 0 quarantine rows).
  3. Move to a new **Appendix: Pipeline audit details**: Table IV, the audit-artifact paragraph (zero updated rows, over-counted Gold inserts, missing 9 Nov audit row), the 1,095 pending NOAA rows, the Gold count reconciliation (A3/A4), dashboard rendering defects.
  4. Keep every cross-reference and table number valid after moving.

### C2. "Document-only / no code changed" appears too often
- **Keep exactly one statement per document:** Paper §VIII (one sentence); Report cover page (one line).
- **Remove elsewhere:** Paper §I ("document-only study"), §VII Data limitations ("the study is document-only and changes no pipeline or dashboard code"), §VIII duplicate sentence, Appendix Evidence map ("No pipeline, Gold or dashboard code was changed."). Report: cover page second occurrence, **the running footer on every page** (change footer to "DS3001 – DAV · Page X of 15" only), §2 scope sentence, Appendix A Reproduction ("the document-only rule means..."). Preserve meaning that nothing was *repaired* in §VII limitations only by saying "None of these limitations is repaired in this study."

### C3. Full 16-row Table III (and full lag table)
- Main-text Table III keeps its 8 rows; change caption to say "selected rows; all 16 tests in Appendix X".
- New appendix table with all 16 storm tests: Metric, Series, Δ%, 95% CI, p (whole-day), p_circshift, p_blockperm (from B3), g, q. Source: storm-vs-quiet table in `evidence/figures/`.
- New appendix lag table (72 rows or a compact heat-table): metric, series, lag, n, r, CI, p, q, p_circshift. Add the same appendix to the Report (new Appendix D) and reference it from §6.2/§6.3.

### C4. Define "reproducible" precisely
- **Where:** Paper title and abstract ("reproducible Bronze–Silver–Gold medallion warehouse"), Contribution 1, §VIII, Conclusion; Report Appendix A.
- **Change:** the *analysis* is reproducible from the frozen exports and `step3_analysis.py`/`step4_analysis.py`; the *live pipeline* is not currently scheduled (IBM collector paused after 19 Oct; Databricks job spec has an empty existing cluster ID). Reword claims accordingly; consider retitling to "...A Reproducible Analysis of..." (flag to user rather than silently changing the title).
- **Artifacts to create:** `deliverables/analysis/requirements.lock` (pins: Python 3.11.9, pandas 3.0.6, numpy 2.4.6, scipy 1.17.1, matplotlib 3.11.1), a `Dockerfile` (`python:3.11.9-slim`, installs the lockfile, runs step3 then step4), and a `deliverables/zenodo/` package (snapshot exports, figures/tables, scripts, `ZENODO_README.md`, `.zenodo.json`).
- **Check IBM platform terms** (paper §VIII notes data are subject to them): if raw IBM rows cannot be redistributed, package only the derived daily tables (`q02`, `q08`-derived) and say so.
- **User action needed:** the user uploads to Zenodo and supplies the DOI. Until then do not add a DOI to the docs; after receiving it, cite it in Paper §VIII and Report Appendix A.

### C5. Health Index sensitivity
- Compute index and rank for weights (T1,T2,readout): (0.4,0.3,0.3) baseline, (⅓,⅓,⅓), (0.6,0.2,0.2), (0.2,0.2,0.6), plus z-score normalisation instead of best-backend normalisation. Report ranking stability and values (baseline must reproduce 100.0 / 72.0 / 68.2).
- **Docs:** Report §5.1 (one sentence + small table in an appendix); Paper Appendix "Definitions" (one sentence that weights are unjustified and ranking is/isn't stable). Word it by the actual result.

### C6. Table I caption formatting
- **Where:** Paper Table I caption renders as "(2026-12-16; CODE D D51B48)" because the caption style capitalises the hash.
- **Change:** remove the hash from the caption: "Frozen snapshot at a glance (captured 2026-12-16)". The commit `dd51b48` is already in §III.A; keep it there in monospace lowercase (`\texttt{dd51b48}`).

### C7. Text additions on mechanism and exposure
- Paper §VI "Why the null is plausible": add that Kp is not a direct measure of the particle/radiation flux reaching a shielded dilution refrigerator, and that neutron-monitor counts (NMDB, nmdb.eu) or GOES proton flux (NOAA SWPC, already [16]) would be more direct exposures. Add the same to §IX Future Work. If citing NMDB, add a reference (Mavromichalaki et al. 2011, *Adv. Space Res.* 47(12):2210–2222). **VERIFY** details first.
- Report §8 roadmap: add one line under P2 "Re-run the space-weather analysis" naming these exposures and the snapshot-level panel (B5).

---

## Phase D: Propagation and QA checklist

- [ ] Baseline numbers reproduced before any change (ground rule 4).
- [ ] A1–A9 applied in paper and report; `fact_sheet.md` / `known_limitations.md` updated (Kp gap fixed; 49-row note; May dip; any new limitation rows added to Report Table 10).
- [ ] step4 outputs generated with fixed seed; every new table/figure referenced in the docs.
- [ ] Abstract, discussion, conclusion, Report exec summary and Table 6 consistent with final results (0/16, 0/72, placebo, MDE statements).
- [ ] "Document-only" statement appears once per document (C2); footer changed.
- [ ] Reference list renumbered; all `[n]` cites resolve; new references verified.
- [ ] Paper builds without overfull boxes or dangling references; page count noted; report is still coherent at its page count.
- [ ] `deliverables/CHANGELOG.md` written (task ID → DONE/BLOCKED with reason).
- [ ] BLOCKED items surfaced to the user: B5 data re-export, C4 Zenodo upload/DOI, any source file not found.

## Suggested execution order
1. A1–A9, C2, C6 (text-only; ~30 min).
2. Step4 scaffold with `--variant` flag; B2, B3, B4, B6, B8, B7.
3. B1 (May dip) then re-run B2–B4/B6 under `dip_handled`.
4. B5 request file (and results if data arrives).
5. C1, C3, C4, C5, C7 once final numbers exist.
6. Phase D checklist and CHANGELOG.
