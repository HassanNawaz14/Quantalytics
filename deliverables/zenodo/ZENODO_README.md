# Quantalytics: Zenodo Reproducibility Package

This package contains the derived data tables, figure outputs, analysis scripts, and container definition for the study **"Quantalytics: An Auditable Medallion Warehouse and Reproducible Evidence-Based Reanalysis of Space-Weather Associations with Superconducting-Qubit Calibration"**.

## Contents

1. **Scripts (`analysis/`)**:
   - `step3_analysis.py`: Deterministic reproduction script (seed `20261216`, 2,000 bootstrap replicates, 10,000 permutations).
   - `step4_analysis.py`: Robustness analysis script (May dip detection and handling, demeaned/FE models, autocorrelation-aware permutation/circshift p-values, max-statistic placebo distribution, effect bounds / MDE / TOST equivalence, independent-baseline event study, block-length sensitivity).
   - `requirements.lock`: Pinned library versions (Python 3.11.9, pandas 3.0.6, numpy 2.4.6, scipy 1.17.1, matplotlib 3.11.1).
   - `Dockerfile`: Container build recipe.

2. **Derived Evidence (`evidence/`)**:
   - `inbox/`: Conformed and aggregated database exports (`q00` through `q10`, excluding raw IBM API snapshot rows subject to IBM platform terms).
   - `figures/`: All 10 result tables (`table_*.csv`), auto-generated summaries (`step3_summary.md`, `step4_summary.md`), run logs, and vector/raster figure files (`fig1` through `fig6`, `step4_*`).

3. **Reference documents**: `fact_sheet.md`, `known_limitations.md`, and `LICENSE` (MIT).

## Reproducing the Analysis

Run all commands from the package root (the directory containing this README and the `analysis/` and `evidence/` folders).

### Option A: Local Python Environment
1. Ensure Python 3.11.9 is installed.
2. Install pinned dependencies:
   ```bash
   pip install -r analysis/requirements.lock
   ```
3. Run Step 3 then Step 4. Outputs are written to `evidence/figures/` and overwrite the packaged copies:
   ```bash
   python analysis/step3_analysis.py
   python analysis/step4_analysis.py --variant all
   ```
   The scripts resolve inputs and outputs relative to the package root, so they work after extraction and inside the repository (`deliverables/zenodo/`).

### Option B: Docker Container
1. Build the container from the package root:
   ```bash
   docker build -t quantalytics .
   ```
2. Build-time reproducibility check: the image runs Step 3 and Step 4 during the build, so a successful build indicates the scripts execute. To regenerate interactively:
   ```bash
   docker run --rm quantalytics
   ```

## Platform Terms and Data Governance
- **IBM Quantum Data**: Raw calibration rows are subject to IBM's platform terms and are not redistributed in this public package. Publicly distributed exports contain derived conformed daily aggregates (`q02`, `q08`, summaries, and statistical tables).
- **NOAA Space Weather**: Planetary Kp and F10.7 series are public data from NOAA SWPC and the GFZ German Research Centre for Geosciences.

## Citation and DOI
Please cite the research paper preprint and this reproducibility archive, and reference the business report where relevant:

- Research paper preprint: https://doi.org/10.5281/zenodo.25804174
- Reproducibility package (this archive): https://doi.org/10.5281/zenodo.25792432
