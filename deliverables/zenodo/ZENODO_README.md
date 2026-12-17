# Quantalytics: Zenodo Reproducibility Package

This package contains the derived data tables, figure outputs, analysis scripts, and container definition for the study **"Quantalytics: A Reproducible Medallion Warehouse and Evidence-Based Reanalysis of Space-Weather Associations with Superconducting-Qubit Calibration"**.

## Contents

1. **Scripts (`analysis/`)**:
   - `step3_analysis.py`: Deterministic reproduction script (seed `20261216`, 2,000 bootstrap replicates, 10,000 permutations).
   - `step4_analysis.py`: Robustness analysis script (May dip detection and handling, demeaned/FE models, autocorrelation-aware permutation/circshift p-values, max-statistic placebo distribution, effect bounds / MDE / TOST equivalence, independent-baseline event study, block-length sensitivity).
   - `requirements.lock`: Pinned library versions (Python 3.11.9, pandas 3.0.6, numpy 2.4.6, scipy 1.17.1, matplotlib 3.11.1).
   - `Dockerfile`: Container build recipe.

2. **Derived Evidence (`evidence/`)**:
   - `inbox/`: Conformed and aggregated database exports (`q00` through `q10`, excluding raw IBM API snapshot rows subject to IBM platform terms).
   - `figures/`: All 10 result tables (`table_*.csv`), auto-generated summaries (`step3_summary.md`, `step4_summary.md`), run logs, and vector/raster figure files (`fig1` through `fig6`, `step4_*`).

## Reproducing the Analysis

### Option A: Local Python Environment
1. Ensure Python 3.11.9 is installed.
2. Install pinned dependencies:
   ```bash
   pip install -r deliverables/zenodo/analysis/requirements.lock
   ```
3. Run Step 3 then Step 4 from the repository root:
   ```bash
   python deliverables/zenodo/analysis/step3_analysis.py
   python deliverables/zenodo/analysis/step4_analysis.py --variant all
   ```

### Option B: Docker Container
1. Build the container from the repository root:
   ```bash
   docker build -f deliverables/zenodo/Dockerfile -t quantalytics .
   ```
2. Run the container:
   ```bash
   docker run --rm quantalytics
   ```

## Platform Terms and Data Governance
- **IBM Quantum Data**: Raw calibration rows are subject to IBM's platform terms and are not redistributed in this public package. Publicly distributed exports contain derived conformed daily aggregates (`q02`, `q08`, summaries, and statistical tables).
- **NOAA Space Weather**: Planetary Kp and F10.7 series are public data from NOAA SWPC and the GFZ German Research Centre for Geosciences.

## Citation and DOI
Please cite this archive and the accompanying IEEE research paper and business report. *(DOI assigned upon Zenodo upload).*
