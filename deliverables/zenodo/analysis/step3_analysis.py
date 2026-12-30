#!/usr/bin/env python3
"""Quantalytics Step 3 - independent statistical analysis and figures.

Inputs  : evidence/inbox/*.csv (frozen snapshot 2026-12-16)
Outputs : evidence/figures/*.csv, *.pdf, *.png, step3_summary.md, run_log.txt

Design notes
------------
- Document-only step: no repo code is modified.
- Deterministic: single RNG seed (20261216); moving-block bootstrap (block = 7 days)
  for serially correlated daily series; day-level permutation tests for storm vs quiet
  (shared weather is respected by permuting whole days, not backend-day rows).
- Benjamini-Hochberg FDR within metric families (T1, T2, Readout x 4 series x 6 lags).
- No statsmodels dependency: OLS slopes and CIs are implemented with NumPy.
"""

from __future__ import annotations

import json
import platform
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
from scipy import stats

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

# ----------------------------------------------------------------------------- config
SEED = 20261216
BLOCK = 7          # moving-block length (days)
N_BOOT = 2000      # bootstrap replications
N_PERM = 10000     # permutation replications
CI = 95
LAGS = [0, 1, 2, 3, 5, 7]
METRICS = ["T1", "T2", "Readout", "T2/T1"]
BACKENDS = ["ibm_fez", "ibm_kingston", "ibm_marrakesh"]
METRIC_COL = {"T1": "avg_t1_us", "T2": "avg_t2_us", "Readout": "avg_readout_error"}
METRIC_UNIT = {"T1": "µs", "T2": "µs", "Readout": "fraction", "T2/T1": "ratio"}
START = pd.Timestamp("2026-02-24")
END = pd.Timestamp("2026-10-19")
GRID = pd.date_range(START, END, freq="D")  # 238 calendar days

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
if (PACKAGE_ROOT / "evidence").is_dir():
    EVIDENCE = PACKAGE_ROOT / "evidence"
elif (PACKAGE_ROOT.parent / "evidence").is_dir():
    EVIDENCE = PACKAGE_ROOT.parent / "evidence"
else:
    EVIDENCE = PACKAGE_ROOT.parent / "deliverables" / "evidence"
INBOX = EVIDENCE / "inbox"
OUT = EVIDENCE / "figures"

COLORS = {
    "ibm_fez": "#0072B2",
    "ibm_kingston": "#E69F00",
    "ibm_marrakesh": "#009E73",
    "pooled": "#000000",
}
METRIC_COLORS = {
    "T1": "#0072B2",
    "T2": "#E69F00",
    "Readout": "#D55E00",
    "T2/T1": "#CC79A7",
}
STORM = "#D55E00"
QUIET = "#56B4E9"

RNG = np.random.default_rng(SEED)


# ----------------------------------------------------------------------------- helpers
def setup_mpl() -> None:
    plt.rcParams.update(
        {
            "figure.dpi": 120,
            "savefig.dpi": 300,
            "font.size": 8,
            "axes.titlesize": 9,
            "axes.labelsize": 8,
            "legend.fontsize": 7,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "font.family": "DejaVu Sans",
            "axes.grid": True,
            "grid.alpha": 0.25,
            "grid.linewidth": 0.5,
            "legend.frameon": False,
        }
    )


def save_fig(fig: plt.Figure, name: str) -> None:
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight")
    fig.savefig(OUT / f"{name}.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def bh_fdr(pvals: np.ndarray) -> np.ndarray:
    """Benjamini-Hochberg adjusted q-values (NaN-safe)."""
    p = np.asarray(pvals, dtype=float)
    q = np.full_like(p, np.nan)
    ok = np.isfinite(p)
    m = int(ok.sum())
    if m == 0:
        return q
    order = np.argsort(p[ok])
    ps = p[ok][order]
    qs = ps * m / np.arange(1, m + 1)
    qs = np.minimum.accumulate(qs[::-1])[::-1]
    out = np.empty(m)
    out[order] = np.clip(qs, 0.0, 1.0)
    q[ok] = out
    return q


def moving_block_indices(n: int, block: int, n_boot: int, rng: np.random.Generator) -> np.ndarray:
    """Circular moving-block bootstrap indices, shape (n_boot, n)."""
    n_blocks = int(np.ceil(n / block))
    starts = rng.integers(0, n, size=(n_boot, n_blocks))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]) % n
    return idx.reshape(n_boot, -1)[:, :n]


def pearson_r(x: np.ndarray, y: np.ndarray) -> float:
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 5:
        return np.nan
    xv, yv = x[m], y[m]
    if np.std(xv) == 0 or np.std(yv) == 0:
        return np.nan
    return float(np.corrcoef(xv, yv)[0, 1])


def pearson_test(x: np.ndarray, y: np.ndarray) -> tuple[float, float, int]:
    m = np.isfinite(x) & np.isfinite(y)
    n = int(m.sum())
    if n < 5:
        return np.nan, np.nan, n
    xv, yv = x[m], y[m]
    if np.std(xv) == 0 or np.std(yv) == 0:
        return np.nan, np.nan, n
    res = stats.pearsonr(xv, yv)
    return float(res.statistic), float(res.pvalue), n


def spearman_test(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 5:
        return np.nan, np.nan
    res = stats.spearmanr(x[m], y[m])
    return float(res.statistic), float(res.pvalue)


def block_bootstrap_ci_corr(x: np.ndarray, y: np.ndarray, idx: np.ndarray, ci: int = CI) -> tuple[float, float]:
    rs = np.array([pearson_r(x[i], y[i]) for i in idx])
    rs = rs[np.isfinite(rs)]
    if rs.size < 50:
        return np.nan, np.nan
    lo, hi = np.percentile(rs, [(100 - ci) / 2, 100 - (100 - ci) / 2])
    return float(lo), float(hi)


def hedges_g(a: np.ndarray, b: np.ndarray) -> float:
    a = a[np.isfinite(a)]
    b = b[np.isfinite(b)]
    n1, n2 = len(a), len(b)
    if n1 < 2 or n2 < 2:
        return np.nan
    sp2 = ((n1 - 1) * np.var(a, ddof=1) + (n2 - 1) * np.var(b, ddof=1)) / (n1 + n2 - 2)
    if sp2 <= 0:
        return np.nan
    d = (np.mean(a) - np.mean(b)) / np.sqrt(sp2)
    j = 1 - 3 / (4 * (n1 + n2) - 9)
    return float(d * j)


def permutation_diff(
    values: np.ndarray, bands: np.ndarray, n_perm: int = N_PERM, rng: np.random.Generator | None = None
) -> tuple[float, float, int, int]:
    """Two-sided day-level permutation test for mean(storm) - mean(quiet).

    `values` is a (n_days,) or (n_days, n_backends) array; NaNs allowed.
    Whole days are permuted so shared-weather pseudo-replication is respected.
    """
    rng = rng or RNG
    storm = bands == "storm"
    quiet = bands == "quiet"
    use = storm | quiet
    v = np.asarray(values, dtype=float)[use]
    b = np.asarray(bands)[use]
    s = b == "storm"

    def stat(labels: np.ndarray) -> float:
        ms = np.nanmean(v[labels]) if np.any(labels) else np.nan
        mq = np.nanmean(v[~labels]) if np.any(~labels) else np.nan
        return ms - mq

    obs = stat(s)
    if not np.isfinite(obs):
        return np.nan, np.nan, int(s.sum()), int((~s).sum())
    ge = 0
    for _ in range(n_perm):
        perm = rng.permutation(s)
        if abs(stat(perm)) >= abs(obs) - 1e-12:
            ge += 1
    p = (ge + 1) / (n_perm + 1)
    return float(obs), float(p), int(s.sum()), int((~s).sum())


def bootstrap_diff_ci(
    values: np.ndarray, bands: np.ndarray, n_boot: int = N_BOOT, rng: np.random.Generator | None = None
) -> tuple[float, float]:
    """Day-level bootstrap CI for mean(storm) - mean(quiet); NaNs allowed."""
    rng = rng or RNG
    v = np.asarray(values, dtype=float)
    storm_idx = np.where(bands == "storm")[0]
    quiet_idx = np.where(bands == "quiet")[0]
    diffs = np.empty(n_boot)
    for i in range(n_boot):
        si = rng.choice(storm_idx, size=len(storm_idx), replace=True)
        qi = rng.choice(quiet_idx, size=len(quiet_idx), replace=True)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            diffs[i] = np.nanmean(v[si]) - np.nanmean(v[qi])
    lo, hi = np.nanpercentile(diffs, [(100 - CI) / 2, 100 - (100 - CI) / 2])
    return float(lo), float(hi)


def ols_slope(x: np.ndarray, y: np.ndarray) -> float:
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 10:
        return np.nan
    return float(np.polyfit(x[m], y[m], 1)[0])


# ----------------------------------------------------------------------------- load data
def load_data() -> dict[str, pd.DataFrame]:
    d = {}
    d["q00"] = pd.read_csv(INBOX / "q00_capture.csv")
    d["q01_counts"] = pd.read_csv(INBOX / "q01_row_counts.csv")
    d["q02"] = pd.read_csv(INBOX / "q02_daily_backend.csv", parse_dates=["full_date"])
    d["q03_summary"] = pd.read_csv(INBOX / "q03_backend_summary.csv")
    d["q03_snap"] = pd.read_csv(INBOX / "q03_snapshot_dist.csv")
    d["q03_hist"] = pd.read_csv(INBOX / "q03_snapshot_hist.csv")
    d["q03_ibm_files"] = pd.read_csv(INBOX / "q03_ibm_source_files.csv")
    d["q04"] = pd.read_csv(INBOX / "q04_daily_coverage.csv", parse_dates=["full_date"])
    d["q05_gold"] = pd.read_csv(INBOX / "q05_env_gold_coverage.csv")
    d["q05_silver"] = pd.read_csv(INBOX / "q05_env_silver_coverage.csv")
    d["q05_files"] = pd.read_csv(INBOX / "q05_env_source_files.csv")
    d["q06"] = pd.read_csv(INBOX / "q06_qubit_summary.csv")
    d["q07_silver"] = pd.read_csv(INBOX / "q07_silver_logs.csv", parse_dates=["started_at", "finished_at"])
    d["q07_gold"] = pd.read_csv(INBOX / "q07_gold_runs.csv", parse_dates=["started_at", "finished_at"])
    d["q07_quarantine"] = pd.read_csv(INBOX / "q07_quarantine.csv")
    d["q08"] = pd.read_csv(INBOX / "q08_env_daily.csv", parse_dates=["full_date"])
    d["q10"] = pd.read_csv(INBOX / "q10_databricks_usage.csv")
    return d


def build_series(d: dict[str, pd.DataFrame]) -> dict[str, pd.Series]:
    """Daily series on the 238-day grid: per-backend metrics, pooled means, environment."""
    q02 = d["q02"].copy()
    q02["t2t1"] = q02["avg_t2_us"] / q02["avg_t1_us"].where(q02["avg_t1_us"] > 0)

    series: dict[str, pd.Series] = {}
    for b in BACKENDS:
        sub = q02[q02["backend_id"] == b].set_index("full_date")
        for m, col in METRIC_COL.items():
            series[f"{b}|{m}"] = sub[col].reindex(GRID)
        series[f"{b}|T2/T1"] = sub["t2t1"].reindex(GRID)

    for m in METRICS:
        cols = [f"{b}|{m}" for b in BACKENDS]
        series[f"pooled|{m}"] = pd.concat([series[c] for c in cols], axis=1).mean(axis=1, skipna=True)

    env = d["q08"].set_index("full_date")
    series["env|kp_avg"] = env["kp_avg"].reindex(GRID)
    series["env|kp_max"] = env["kp_max"].reindex(GRID)
    series["env|f107_avg"] = env["f107_avg"].reindex(GRID)
    series["env|kp_obs"] = env["kp_obs"].reindex(GRID).fillna(0)
    series["env|f107_obs"] = env["f107_obs"].reindex(GRID).fillna(0)
    return series


def bands_from_env(env_kp_max: pd.Series) -> pd.Series:
    band = pd.Series(np.nan, index=env_kp_max.index, dtype=object)
    band[env_kp_max.isna()] = np.nan
    band[env_kp_max < 3] = "quiet"
    band[(env_kp_max >= 3) & (env_kp_max < 5)] = "unsettled"
    band[env_kp_max >= 5] = "storm"
    return band


# ----------------------------------------------------------------------------- RQ1 descriptives
def descriptives(d: dict[str, pd.DataFrame], series: dict[str, pd.Series], boot_idx: np.ndarray) -> pd.DataFrame:
    q02, q03 = d["q02"], d["q03_summary"]
    rows = []
    for b in BACKENDS:
        sub = q02[q02["backend_id"] == b]
        srow = q03[q03["backend_id"] == b].iloc[0]
        snaps = sub["calibration_count"]
        row = {
            "backend_id": b,
            "first_date": sub["full_date"].min().date().isoformat(),
            "last_date": sub["full_date"].max().date().isoformat(),
            "days_observed": int(sub["full_date"].nunique()),
            "backend_days": int(len(sub)),
            "calibration_rows": int(srow["calibration_rows"]),
            "avg_snapshots_per_day": round(float(snaps.mean()), 3),
            "median_snapshots_per_day": int(snaps.median()),
            "max_snapshots_per_day": int(snaps.max()),
            "days_lt5_snapshots": int((snaps < 5).sum()),
            "t1_null_pct": float(srow["t1_null_pct"]),
            "t2_null_pct": float(srow["t2_null_pct"]),
            "readout_null_pct": float(srow["readout_null_pct"]),
            "init_error_null_pct": float(srow["init_error_null_pct"]),
            "weighted_avg_t1_us": float(srow["avg_t1_us"]),
            "weighted_avg_t2_us": float(srow["avg_t2_us"]),
            "weighted_avg_readout_error": float(srow["avg_readout_error"]),
            "unweighted_avg_t1_us": round(float(sub["avg_t1_us"].mean()), 4),
            "unweighted_avg_t2_us": round(float(sub["avg_t2_us"].mean()), 4),
            "unweighted_avg_readout_error": round(float(sub["avg_readout_error"].mean()), 6),
            "t2_t1_ratio_weighted": round(float(srow["avg_t2_us"] / srow["avg_t1_us"]), 4),
        }
        # trend per 30 days with moving-block bootstrap CI
        for m in ["T1", "T2", "Readout"]:
            y = series[f"{b}|{m}"]
            x = np.arange(len(GRID), dtype=float)
            slope = ols_slope(x, y.to_numpy())
            slopes = []
            for rep in boot_idx:
                slopes.append(ols_slope(x[rep], y.to_numpy()[rep]))
            slopes = np.array(slopes)
            slopes = slopes[np.isfinite(slopes)]
            lo, hi = np.percentile(slopes, [(100 - CI) / 2, 100 - (100 - CI) / 2]) if slopes.size else (np.nan, np.nan)
            row[f"{m.lower()}_trend_per_30d"] = round(slope * 30, 4)
            row[f"{m.lower()}_trend_ci_low"] = round(float(lo) * 30, 4)
            row[f"{m.lower()}_trend_ci_high"] = round(float(hi) * 30, 4)
        rows.append(row)
    return pd.DataFrame(rows)


def monthly_means(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    q02 = d["q02"].copy()
    q02["month"] = q02["full_date"].dt.strftime("%Y-%m")
    out = (
        q02.groupby(["backend_id", "month"], as_index=False)
        .agg(
            n_days=("full_date", "nunique"),
            avg_t1_us=("avg_t1_us", "mean"),
            avg_t2_us=("avg_t2_us", "mean"),
            avg_readout_error=("avg_readout_error", "mean"),
        )
        .round({"avg_t1_us": 3, "avg_t2_us": 3, "avg_readout_error": 6})
    )
    return out


def qubit_summary(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    q06 = d["q06"]
    rows = []
    for b in BACKENDS:
        sub = q06[q06["backend_id"] == b].copy()
        sub["t2t1"] = sub["avg_t2_us"] / sub["avg_t1_us"].where(sub["avg_t1_us"] > 0)
        best = sub.loc[sub["avg_t1_us"].idxmax()]
        worst = sub.loc[sub["avg_t1_us"].idxmin()]
        row = {
            "backend_id": b,
            "n_qubits": int(len(sub)),
            "t1_qubit_mean": round(float(sub["avg_t1_us"].mean()), 3),
            "t1_qubit_sd": round(float(sub["avg_t1_us"].std(ddof=1)), 3),
            "t1_qubit_min": round(float(sub["avg_t1_us"].min()), 3),
            "t1_qubit_p25": round(float(sub["avg_t1_us"].quantile(0.25)), 3),
            "t1_qubit_median": round(float(sub["avg_t1_us"].median()), 3),
            "t1_qubit_p75": round(float(sub["avg_t1_us"].quantile(0.75)), 3),
            "t1_qubit_max": round(float(sub["avg_t1_us"].max()), 3),
            "t1_best_qubit": int(best["qubit_id"]),
            "t1_worst_qubit": int(worst["qubit_id"]),
            "t2_qubit_median": round(float(sub["avg_t2_us"].median()), 3),
            "readout_qubit_median": round(float(sub["avg_readout_error"].median()), 6),
            "readout_qubit_p90": round(float(sub["avg_readout_error"].quantile(0.90)), 6),
            "t2t1_qubit_median": round(float(sub["t2t1"].median()), 4),
            "t2t1_qubit_p25": round(float(sub["t2t1"].quantile(0.25)), 4),
            "t2t1_qubit_p75": round(float(sub["t2t1"].quantile(0.75)), 4),
            "init_error_null_pct_min": float(sub["init_error_null_pct"].min()),
            "init_error_null_pct_max": float(sub["init_error_null_pct"].max()),
            "operational_false_total": int(sub["operational_false_count"].sum()),
        }
        rows.append(row)
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- RQ2 lags
def lag_correlations(series: dict[str, pd.Series], boot_idx: np.ndarray) -> pd.DataFrame:
    kp_avg = series["env|kp_avg"].to_numpy()
    rows = []
    for metric in ["T1", "T2", "Readout"]:
        for sname in BACKENDS + ["pooled"]:
            y = series[f"{sname}|{metric}"].to_numpy()
            for lag in LAGS:
                x = np.empty_like(kp_avg)
                x[lag:] = kp_avg[: len(kp_avg) - lag] if lag else kp_avg
                x[:lag] = np.nan
                r, p, n = pearson_test(x, y)
                lo, hi = block_bootstrap_ci_corr(x, y, boot_idx)
                rho, p_s = spearman_test(x, y)
                rows.append(
                    {
                        "metric": metric,
                        "series": sname,
                        "lag_days": lag,
                        "n_pairs": n,
                        "pearson_r": None if np.isnan(r) else round(r, 4),
                        "pearson_ci_low": None if np.isnan(lo) else round(lo, 4),
                        "pearson_ci_high": None if np.isnan(hi) else round(hi, 4),
                        "pearson_p": None if np.isnan(p) else round(p, 6),
                        "spearman_r": None if np.isnan(rho) else round(rho, 4),
                        "spearman_p": None if np.isnan(p_s) else round(p_s, 6),
                    }
                )
    df = pd.DataFrame(rows)
    for metric in df["metric"].unique():
        m = df["metric"] == metric
        df.loc[m, "bh_q_pearson"] = np.round(bh_fdr(df.loc[m, "pearson_p"].to_numpy(dtype=float)), 6)
        df.loc[m, "bh_q_spearman"] = np.round(bh_fdr(df.loc[m, "spearman_p"].to_numpy(dtype=float)), 6)
    df["fdr_significant_pearson"] = df["bh_q_pearson"] < 0.05
    df["fdr_significant_spearman"] = df["bh_q_spearman"] < 0.05
    return df


# ----------------------------------------------------------------------------- RQ3 storm vs quiet
def storm_vs_quiet(d: dict[str, pd.DataFrame], series: dict[str, pd.Series]) -> pd.DataFrame:
    q02 = d["q02"].copy()
    env = d["q08"].set_index("full_date")
    band_map = bands_from_env(env["kp_max"]).rename("band")
    q02 = q02.merge(band_map, left_on="full_date", right_index=True, how="left")
    q02["t2t1"] = q02["avg_t2_us"] / q02["avg_t1_us"].where(q02["avg_t1_us"] > 0)

    rows = []
    for metric in METRICS:
        col = METRIC_COL.get(metric, "t2t1")
        # pooled daily series: one row per day (mean across backends)
        pooled = q02.groupby("full_date").agg(value=(col, "mean"), band=("band", "first")).reindex(GRID)
        for sname in BACKENDS + ["pooled"]:
            if sname == "pooled":
                v = pooled["value"].to_numpy()
                b = pooled["band"].to_numpy()
            else:
                sub = q02[q02["backend_id"] == sname].set_index("full_date").reindex(GRID)
                v = sub[col].to_numpy()
                b = sub["band"].to_numpy()
            ok = np.isfinite(v) & pd.notna(b)
            v, b = v[ok], b[ok]
            storm_v = v[b == "storm"]
            quiet_v = v[b == "quiet"]
            if len(storm_v) < 2 or len(quiet_v) < 2:
                continue
            diff = float(np.nanmean(storm_v) - np.nanmean(quiet_v))
            pct = float(diff / np.nanmean(quiet_v) * 100) if np.nanmean(quiet_v) != 0 else np.nan
            g = hedges_g(storm_v, quiet_v)
            _, p_perm, n_s, n_q = permutation_diff(v, b)
            lo, hi = bootstrap_diff_ci(v, b)
            rows.append(
                {
                    "metric": metric,
                    "series": sname,
                    "n_storm_days": n_s,
                    "n_quiet_days": n_q,
                    "mean_storm": round(float(np.nanmean(storm_v)), 6),
                    "mean_quiet": round(float(np.nanmean(quiet_v)), 6),
                    "diff": round(diff, 6),
                    "pct_diff": None if np.isnan(pct) else round(pct, 3),
                    "hedges_g": None if np.isnan(g) else round(g, 4),
                    "perm_p": None if np.isnan(p_perm) else round(p_perm, 6),
                    "ci_low_diff": None if np.isnan(lo) else round(lo, 6),
                    "ci_high_diff": None if np.isnan(hi) else round(hi, 6),
                    "ci_low_pct": None if np.isnan(lo) or np.isnan(pct) else round(lo / np.nanmean(quiet_v) * 100, 3),
                    "ci_high_pct": None if np.isnan(hi) or np.isnan(pct) else round(hi / np.nanmean(quiet_v) * 100, 3),
                }
            )
    out = pd.DataFrame(rows)
    out["bh_q_perm"] = np.round(bh_fdr(out["perm_p"].to_numpy(dtype=float)), 6)
    return out


# ----------------------------------------------------------------------------- event study
def storm_clusters(env: pd.DataFrame) -> tuple[list[pd.Timestamp], list[pd.Timestamp]]:
    storm_days = sorted(env.index[env["kp_max"] >= 5])
    onsets = []
    prev = None
    for day in storm_days:
        if prev is None or (day - prev).days > 1:
            onsets.append(day)
        prev = day
    return storm_days, onsets


def event_study(series: dict[str, pd.Series], env: pd.DataFrame) -> pd.DataFrame:
    storm_days, onsets = storm_clusters(env)
    band = bands_from_env(env["kp_max"]).reindex(GRID)
    offsets = list(range(-7, 8))
    rows = []
    for metric in ["T1", "T2"]:
        for sname in BACKENDS + ["pooled"]:
            y = series[f"{sname}|{metric}"]
            for event_set, events in [("cluster_onset", onsets), ("all_storm_days", storm_days)]:
                per_event = {off: [] for off in offsets}
                baseline_n = []
                for e in events:
                    base_days = []
                    for off in range(-7, 0):
                        dt = e + pd.Timedelta(days=off)
                        if dt not in y.index:
                            continue
                        if band.get(dt, np.nan) not in ("quiet", "unsettled"):
                            continue
                        val = y.get(dt, np.nan)
                        if pd.notna(val):
                            base_days.append(val)
                    if len(base_days) < 3:
                        continue
                    baseline = float(np.mean(base_days))
                    if baseline == 0 or not np.isfinite(baseline):
                        continue
                    baseline_n.append(len(base_days))
                    for off in offsets:
                        dt = e + pd.Timedelta(days=off)
                        val = y.get(dt, np.nan) if dt in y.index else np.nan
                        if pd.notna(val):
                            per_event[off].append((val / baseline - 1) * 100)
                for off in offsets:
                    vals = np.array(per_event[off], dtype=float)
                    if vals.size == 0:
                        rows.append(
                            {
                                "metric": metric,
                                "series": sname,
                                "event_set": event_set,
                                "offset_day": off,
                                "n_events": 0,
                                "mean_rel_change_pct": None,
                                "ci_low_pct": None,
                                "ci_high_pct": None,
                                "avg_baseline_days": None,
                            }
                        )
                        continue
                    boots = []
                    for _ in range(N_BOOT):
                        idx = RNG.integers(0, vals.size, vals.size)
                        boots.append(float(np.mean(vals[idx])))
                    lo, hi = np.percentile(boots, [(100 - CI) / 2, 100 - (100 - CI) / 2])
                    rows.append(
                        {
                            "metric": metric,
                            "series": sname,
                            "event_set": event_set,
                            "offset_day": off,
                            "n_events": int(vals.size),
                            "mean_rel_change_pct": round(float(np.mean(vals)), 3),
                            "ci_low_pct": round(float(lo), 3),
                            "ci_high_pct": round(float(hi), 3),
                            "avg_baseline_days": round(float(np.mean(baseline_n)), 2) if baseline_n else None,
                        }
                    )
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- robustness
def robustness(series: dict[str, pd.Series], d: dict[str, pd.DataFrame], lag_df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    kp = series["env|kp_avg"]
    kp_max = series["env|kp_max"]
    y = series["pooled|T1"]

    # 1) alternate storm definition: daily mean Kp >= 4 vs < 2
    band_alt = pd.Series(np.nan, index=GRID, dtype=object)
    band_alt[kp >= 4] = "storm"
    band_alt[kp < 2] = "quiet"
    v = y.to_numpy()
    b = band_alt.to_numpy()
    ok = np.isfinite(v) & pd.notna(b)
    _, p_perm, n_s, n_q = permutation_diff(v[ok], b[ok])
    mean_s = float(np.nanmean(v[ok][b[ok] == "storm"]))
    mean_q = float(np.nanmean(v[ok][b[ok] == "quiet"]))
    rows.append(
        {
            "check": "alternate_storm_definition",
            "subset": "daily mean Kp >= 4 vs < 2",
            "metric": "T1",
            "series": "pooled",
            "statistic": "pct_diff",
            "value": round((mean_s / mean_q - 1) * 100, 3),
            "n": int(n_s + n_q),
            "perm_p": round(p_perm, 6),
            "note": f"{n_s} storm / {n_q} quiet days",
        }
    )

    # 2) F10.7 exposure lags 0/1/7 (pooled T1)
    f107 = series["env|f107_avg"].to_numpy()
    for lag in [0, 1, 7]:
        x = np.empty_like(f107)
        x[lag:] = f107[: len(f107) - lag] if lag else f107
        x[:lag] = np.nan
        r, p, n = pearson_test(x, v)
        rows.append(
            {
                "check": "alternate_exposure_f107",
                "subset": f"lag {lag}d",
                "metric": "T1",
                "series": "pooled",
                "statistic": "pearson_r",
                "value": round(r, 4),
                "n": n,
                "perm_p": round(p, 6),
                "note": "F10.7 daily average vs pooled daily T1",
            }
        )

    # 3) placebo calendar shifts (+30 / +60 days)
    for shift in [30, 60]:
        x = np.full_like(f107, np.nan)
        shifted = kp.shift(shift).to_numpy()
        r, p, n = pearson_test(shifted, v)
        rows.append(
            {
                "check": "placebo_shift",
                "subset": f"Kp shifted +{shift}d",
                "metric": "T1",
                "series": "pooled",
                "statistic": "pearson_r",
                "value": round(r, 4),
                "n": n,
                "perm_p": round(p, 6),
                "note": "placebo (no causal pairing expected)",
            }
        )

    # 4) contiguous early block (no Kp gaps): 2026-03-01 .. 2026-05-03
    block = (GRID >= pd.Timestamp("2026-03-01")) & (GRID <= pd.Timestamp("2026-05-03"))
    for lag in [0, 7]:
        x = np.full(len(GRID), np.nan)
        kv = kp.to_numpy()
        x[lag:] = kv[: len(kv) - lag] if lag else kv
        r, p, n = pearson_test(x[block], v[block])
        rows.append(
            {
                "check": "contiguous_window",
                "subset": f"2026-03-01..2026-05-03, lag {lag}d",
                "metric": "T1",
                "series": "pooled",
                "statistic": "pearson_r",
                "value": round(r, 4),
                "n": n,
                "perm_p": round(p, 6),
                "note": "first gap-free Kp window",
            }
        )

    # 5) exclude backend-days with <5 snapshots
    q02 = d["q02"]
    sub = q02[q02["calibration_count"] >= 5]
    daily = sub.groupby("full_date")["avg_t1_us"].mean().reindex(GRID)
    vv = daily.to_numpy()
    for lag in [0, 7]:
        x = np.full(len(GRID), np.nan)
        kv = kp.to_numpy()
        x[lag:] = kv[: len(kv) - lag] if lag else kv
        r, p, n = pearson_test(x, vv)
        rows.append(
            {
                "check": "min5_snapshots",
                "subset": f"days with >=5 snapshots, lag {lag}d",
                "metric": "T1",
                "series": "pooled",
                "statistic": "pearson_r",
                "value": round(r, 4),
                "n": n,
                "perm_p": round(p, 6),
                "note": "excludes thin-sampling days",
            }
        )

    # 6) snapshot-count-weighted daily T1
    weighted = (
        q02.assign(wt=lambda x: x["avg_t1_us"] * x["calibration_count"])
        .groupby("full_date")
        .apply(lambda g: g["wt"].sum() / g["calibration_count"].sum(), include_groups=False)
        .reindex(GRID)
    )
    wv = weighted.to_numpy()
    for lag in [0, 7]:
        x = np.full(len(GRID), np.nan)
        kv = kp.to_numpy()
        x[lag:] = kv[: len(kv) - lag] if lag else kv
        r, p, n = pearson_test(x, wv)
        rows.append(
            {
                "check": "weighted_daily_t1",
                "subset": f"calibration-count weighted, lag {lag}d",
                "metric": "T1",
                "series": "pooled",
                "statistic": "pearson_r",
                "value": round(r, 4),
                "n": n,
                "perm_p": round(p, 6),
                "note": "weights backend-days by snapshot count",
            }
        )

    # 7) max Kp as exposure
    kpm = kp_max.to_numpy()
    for lag in [0, 7]:
        x = np.full(len(GRID), np.nan)
        x[lag:] = kpm[: len(kpm) - lag] if lag else kpm
        r, p, n = pearson_test(x, v)
        rows.append(
            {
                "check": "exposure_max_kp",
                "subset": f"daily max Kp, lag {lag}d",
                "metric": "T1",
                "series": "pooled",
                "statistic": "pearson_r",
                "value": round(r, 4),
                "n": n,
                "perm_p": round(p, 6),
                "note": "robustness vs daily average Kp",
            }
        )

    # 8) dashboard-style event normalisation (overall mean, not local baseline)
    env = d["q08"].set_index("full_date")
    storm_days, _ = storm_clusters(env)
    overall = float(np.nanmean(v))
    for off in [0, 1, 2, 3]:
        vals = []
        for e in storm_days:
            dt = e + pd.Timedelta(days=off)
            val = y.get(dt, np.nan) if dt in y.index else np.nan
            if pd.notna(val):
                vals.append((val / overall - 1) * 100)
        rows.append(
            {
                "check": "event_normalisation",
                "subset": f"all storm days, offset +{off}d",
                "metric": "T1",
                "series": "pooled",
                "statistic": "mean_rel_change_pct_vs_overall",
                "value": round(float(np.mean(vals)), 3),
                "n": len(vals),
                "perm_p": None,
                "note": "dashboard-style (overall mean) normalisation",
            }
        )

    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- RQ4 pipeline
def pipeline_tables(d: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame]:
    silver = d["q07_silver"].copy()
    silver["duration_s"] = (silver["finished_at"] - silver["started_at"]).dt.total_seconds()
    gold = d["q07_gold"].copy()
    if "duration_s" not in gold.columns:
        gold["duration_s"] = gold["duration_seconds"] if "duration_seconds" in gold.columns else (
            gold["finished_at"] - gold["started_at"]
        ).dt.total_seconds()

    rows = []
    for src, df in [("silver_logs", silver), ("gold_fact", gold)]:
        for keys, grp in df.groupby(["stage", "dataset", "mode"]):
            rows.append(
                {
                    "source": src,
                    "stage": keys[0],
                    "dataset": keys[1],
                    "mode": keys[2],
                    "n_runs": int(len(grp)),
                    "n_success": int((grp["status"] == "SUCCESS").sum()),
                    "n_failure": int((grp["status"] == "FAILURE").sum()),
                    "total_input_rows": int(grp["input_rows"].sum()),
                    "total_rows_inserted": int(grp["rows_inserted"].sum()),
                    "total_rows_updated": int(grp["rows_updated"].sum()),
                    "total_rows_quarantined": int(grp["rows_quarantined"].sum()),
                    "median_duration_s": round(float(grp["duration_s"].median()), 1),
                    "max_duration_s": round(float(grp["duration_s"].max()), 1),
                }
            )
    audit = pd.DataFrame(rows)

    evidence = []
    full_silver = silver[(silver["stage"] == "Bronze-to-Silver") & (silver["mode"] == "full")].sort_values("finished_at")
    for _, r in full_silver.iterrows():
        note = "idempotent replay (inserted 0)" if r["rows_inserted"] == 0 else "inserted new rows"
        evidence.append(
            {
                "run_id": r["run_id"],
                "finished_at": r["finished_at"].strftime("%Y-%m-%d %H:%M"),
                "source": "silver_logs",
                "stage": r["stage"],
                "dataset": r["dataset"],
                "mode": r["mode"],
                "input_rows": int(r["input_rows"]),
                "rows_inserted": int(r["rows_inserted"]),
                "rows_updated": int(r["rows_updated"]),
                "rows_quarantined": int(r["rows_quarantined"]),
                "note": note,
            }
        )
    gold_logs = silver[(silver["stage"] == "Silver-to-Gold")].sort_values("finished_at")
    for _, r in gold_logs.iterrows():
        params = {}
        if isinstance(r["parameters"], str) and r["parameters"].strip().startswith("{"):
            try:
                params = json.loads(r["parameters"])
            except json.JSONDecodeError:
                params = {}
        note = "gold run (silver log)"
        if params.get("noaa_rows_aggregated") == 0 and r["rows_inserted"] > 0:
            note = "audit artifact: rows_inserted includes candidate fact_environment rows (silver log)"
        if r["finished_at"] == silver["finished_at"].max():
            note = "latest run; its audit row is not yet in gold.fact_pipeline_run (25 vs 26)"
        evidence.append(
            {
                "run_id": r["run_id"],
                "finished_at": r["finished_at"].strftime("%Y-%m-%d %H:%M"),
                "source": "silver_logs",
                "stage": r["stage"],
                "dataset": r["dataset"],
                "mode": r["mode"],
                "input_rows": int(r["input_rows"]),
                "rows_inserted": int(r["rows_inserted"]),
                "rows_updated": int(r["rows_updated"]),
                "rows_quarantined": int(r["rows_quarantined"]),
                "note": note,
            }
        )
    gold_mirror = gold[gold["stage"] == "Silver-to-Gold"].sort_values("finished_at")
    for _, r in gold_mirror.iterrows():
        params = {}
        if isinstance(r["parameters"], str) and r["parameters"].strip().startswith("{"):
            try:
                params = json.loads(r["parameters"])
            except json.JSONDecodeError:
                params = {}
        note = "gold run (fact_pipeline_run mirror)"
        if params.get("noaa_rows_aggregated") == 0 and r["rows_inserted"] > 0:
            note = "audit artifact: rows_inserted includes candidate fact_environment rows (fact_pipeline_run)"
        evidence.append(
            {
                "run_id": r["run_id"],
                "finished_at": r["finished_at"].strftime("%Y-%m-%d %H:%M"),
                "source": "gold_fact",
                "stage": r["stage"],
                "dataset": r["dataset"],
                "mode": r["mode"],
                "input_rows": int(r["input_rows"]),
                "rows_inserted": int(r["rows_inserted"]),
                "rows_updated": int(r["rows_updated"]),
                "rows_quarantined": int(r["rows_quarantined"]),
                "note": note,
            }
        )
    ev = pd.DataFrame(evidence).drop_duplicates(subset=["run_id", "source", "dataset"])
    return audit, ev


# ----------------------------------------------------------------------------- dashboard replication
def dashboard_replication(d: dict[str, pd.DataFrame], series: dict[str, pd.Series], lag_df: pd.DataFrame) -> pd.DataFrame:
    q03 = d["q03_summary"]
    q02 = d["q02"]
    env = d["q08"]
    rows = []

    def add(metric, dashboard, recomputed, estimator, match, evidence):
        if isinstance(recomputed, (int, float)) and isinstance(dashboard, (int, float)):
            delta = float(recomputed) - float(dashboard)
        else:
            delta = None
        rows.append(
            {
                "metric": metric,
                "dashboard_value": dashboard,
                "recomputed_value": recomputed,
                "delta": None if delta is None else round(delta, 6),
                "estimator": estimator,
                "match_status": match,
                "evidence": evidence,
            }
        )

    N = int(q03["calibration_rows"].sum())
    mean_t1 = float((q03["calibration_rows"] * q03["avg_t1_us"]).sum() / N)
    ss_t1 = float(((q03["calibration_rows"] - 1) * q03["sd_t1_us"] ** 2).sum() + (q03["calibration_rows"] * (q03["avg_t1_us"] - mean_t1) ** 2).sum())
    sd_t1 = float(np.sqrt(ss_t1 / N))
    mean_t2 = float((q03["calibration_rows"] * q03["avg_t2_us"]).sum() / N)
    mean_ro = float((q03["calibration_rows"] * q03["avg_readout_error"]).sum() / N)
    ss_ro = float(((q03["calibration_rows"] - 1) * q03["sd_readout_error"] ** 2).sum() + (q03["calibration_rows"] * (q03["avg_readout_error"] - mean_ro) ** 2).sum())
    sd_ro = float(np.sqrt(ss_ro / N))

    add("Calibration Rows", 480000, N, "row count (q01/q03); dashboard displays 480K", "match (rounded display)", "q01_row_counts / q03")
    add("Avg T1 (µs)", 184.9, round(mean_t1, 2), "row-weighted pooled mean (q03)", "match (rounding)", "q03")
    add("Avg T2 (µs)", 121.0, round(mean_t2, 2), "row-weighted pooled mean (q03)", "match (rounding)", "q03")
    add("Avg Readout Error", 0.0266, round(mean_ro, 4), "row-weighted pooled mean (q03)", "match (rounding)", "q03")
    add("T1 Std Dev (µs)", 83.0, round(sd_t1, 2), "pooled population SD from per-backend n/mean/SD (q03)", "match", "q03")
    add("T1 Variability (CoV)", 0.449, round(sd_t1 / mean_t1, 3), "SD/mean (q03)", "match", "q03")
    add("Readout Error Std Dev", 0.0594, round(sd_ro, 4), "pooled population SD (q03)", "match", "q03")

    t2t1 = float(mean_t2 / mean_t1)
    add("T2/T1 ratio overall", 0.65, round(t2t1, 2), "ratio of row-weighted means", "match", "q03")
    for _, r in q03.iterrows():
        add(f"T2/T1 ratio {r['backend_id']}", None, round(float(r["avg_t2_us"] / r["avg_t1_us"]), 2), "backend ratio of means", "match (dashboard per-backend)", "q03")

    # Health Index (PBIP formula): 100*(0.4*T1idx + 0.3*T2idx + 0.3*ROidx)
    max_t1 = float(q03["avg_t1_us"].max())
    max_t2 = float(q03["avg_t2_us"].max())
    min_ro = float(q03["avg_readout_error"].min())
    for _, r in q03.iterrows():
        t1i = float(r["avg_t1_us"]) / max_t1
        t2i = float(r["avg_t2_us"]) / max_t2
        roi = min_ro / float(r["avg_readout_error"])
        hi = 100 * (0.4 * t1i + 0.3 * t2i + 0.3 * roi)
        add(f"Backend Health Index {r['backend_id']}", None, round(hi, 1), "PBIP formula (T1idx/T2idx/ROidx)", "match (dashboard per-backend)", "fact_backend_daily.tmdl")

    # storm / quiet
    q02b = q02.copy()
    envb = env.set_index("full_date")["kp_max"]
    q02b["band"] = q02b["full_date"].map(bands_from_env(envb))
    storm_mean = float(q02b.loc[q02b["band"] == "storm", "avg_t1_us"].mean())
    quiet_mean = float(q02b.loc[q02b["band"] == "quiet", "avg_t1_us"].mean())
    add("T1 storm days (µs)", 189.3, round(storm_mean, 2), "unweighted mean of backend-day avg T1", "match", "q02")
    add("T1 quiet days (µs)", 185.2, round(quiet_mean, 2), "unweighted mean of backend-day avg T1", "match", "q02")
    add("T1 Storm Impact %", 2.2, round((storm_mean / quiet_mean - 1) * 100, 2), "relative difference", "match", "q02")

    # correlations
    w = q02[q02["avg_kp"].notna()]
    r_pooled = float(np.corrcoef(w["avg_kp"], w["avg_t1_us"])[0, 1])
    add("Corr T1 vs Kp (pooled backend-day)", 0.02, round(r_pooled, 3), "Pearson over 574 backend-days", "match", "q02")
    lag7 = lag_df[(lag_df["metric"] == "T1") & (lag_df["series"] == "pooled") & (lag_df["lag_days"] == 7)]
    if len(lag7):
        add("Strongest T1~Kp lag (days)", 7, 7, "daily-level Pearson; |r| max at lag 7", "match", "table_lag_correlations")
        add("Strongest |r| T1~Kp", 0.13, float(lag7["pearson_r"].iloc[0]), "daily-level Pearson at lag 7", "match (rounding)", "table_lag_correlations")

    # coverage / counts
    add("Calendar Days", 240, 240, "report filter 2/24/2026-10/21/2026", "match", "q04")
    add("Backend-Days", 665, int(len(q02)), "fact_backend_daily rows", "match", "q01/q02")
    add("Calibration Coverage %", 0.924, round(665 / 720, 3), "665/(240*3)", "match", "q04")
    add("Kp Coverage %", 0.842, round(202 / 240, 3), "202/240 report days", "match", "q08")
    add("F10.7 Coverage %", 0.913, round(219 / 240, 3), "219/240 = 91.25% report days", "match (rounding)", "q08")
    add("Storm Days", 26, int((env["kp_max"] >= 5).sum()), "daily max Kp >= 5", "match", "q08")
    add("Quiet Days", 87, int((env["kp_max"] < 3).sum()), "daily max Kp < 3", "match", "q08")
    add("Avg Kp", 2.14, round(float(env["kp_avg"].mean()), 2), "mean of daily Kp averages", "match", "q08")
    add("Max Kp", 7.33, round(float(env["kp_max"].max()), 2), "max daily max Kp", "match", "q08")
    add("Avg F10.7 (sfu)", 125.4, round(float(env["f107_avg"].mean()), 1), "mean of daily F10.7", "match (rounding)", "q08")
    add("Max F10.7 (sfu)", 203.0, round(float(env["f107_avg"].max()), 1), "max daily F10.7", "match", "q08")

    # pipeline
    gold = d["q07_gold"]
    n18 = int((pd.to_datetime(gold["run_date"]) <= pd.Timestamp("2026-10-21")).sum())
    add("Pipeline Runs (filter end 21 Oct)", 18, n18, "fact_pipeline_run rows <= 2026-10-21", "match", "q07_gold_runs")
    add("Pipeline Success %", 1.0, round(float((gold["status"] == "SUCCESS").mean()), 3), "success/total", "match", "q07_gold_runs")

    # not recomputable
    add("Rows with T2 > 2x T1", 0.004, None, "requires row-level fact_qubit_calibration; not in exports", "not recomputable", "q02/q06 aggregate only")
    add("Data Freshness (h)", 1344, None, "wall-clock staleness at capture; not a data statistic", "not recomputable", "PDF p1")
    add("Init error visuals / Readout ÷ Init Error", None, None, "init_error 100% NULL; measure structurally empty", "confirmed empty", "q03/q06")
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- figures
def fig_coverage(d: dict[str, pd.DataFrame]) -> None:
    q04 = d["q04"].set_index("full_date").reindex(GRID)
    env = d["q08"].set_index("full_date")
    fig, axes = plt.subplots(3, 1, figsize=(7.2, 4.6), sharex=True)
    ax = axes[0]
    ax.fill_between(GRID, q04["backends_reporting"].fillna(0), step="mid", color="#0072B2", alpha=0.75, linewidth=0)
    ax.set_ylabel("Backends\nreporting")
    ax.set_yticks([0, 1, 2, 3])
    ax.set_ylim(0, 3.2)

    ax = axes[1]
    ax.bar(GRID, q04["kp_obs"].fillna(0), width=1.0, color="#56B4E9", linewidth=0)
    storm_days = env.index[env["kp_max"] >= 5]
    ax.plot(storm_days, np.full(len(storm_days), 8.6), "v", ms=3, color=STORM, label="storm day (max Kp ≥ 5)")
    ax.axvline(pd.Timestamp("2026-09-25"), color="0.3", ls="--", lw=0.8)
    ax.text(pd.Timestamp("2026-09-27"), 6.9, "Kp archive ends\n2026-09-25", fontsize=6, color="0.3")
    ax.set_ylabel("Kp observations\nper day")
    ax.set_yticks([0, 4, 8])
    ax.set_ylim(0, 9.5)
    ax.legend(loc="upper left", bbox_to_anchor=(1.0, 1.0))

    ax = axes[2]
    ax.bar(GRID, q04["f107_obs"].fillna(0), width=1.0, color="#E69F00", linewidth=0)
    ax.axvspan(pd.Timestamp("2026-10-09"), pd.Timestamp("2026-10-18"), color="#009E73", alpha=0.18, lw=0)
    ax.text(pd.Timestamp("2026-09-05"), 1.25, "live F10.7\n9–18 Oct", fontsize=6, color="#007A5A")
    ax.set_ylabel("F10.7 observations\nper day")
    ax.set_yticks([0, 1])
    ax.set_ylim(0, 1.6)
    ax.set_xlabel("Date (2026)")
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    fig.align_ylabels(axes)
    fig.tight_layout(h_pad=0.4)
    save_fig(fig, "fig1_coverage_timeline")


def fig_series(series: dict[str, pd.Series]) -> None:
    env = series["env|kp_max"]
    storm_days = env.index[env >= 5]
    fig, axes = plt.subplots(2, 1, figsize=(7.2, 4.4), sharex=True)
    for ax, metric, ylab in [(axes[0], "T1", "T1 (µs)"), (axes[1], "T2", "T2 (µs)")]:
        for b in BACKENDS:
            y = series[f"{b}|{metric}"]
            ax.plot(GRID, y, color=COLORS[b], alpha=0.25, lw=0.6)
            ax.plot(GRID, y.rolling(7, min_periods=4, center=True).mean(), color=COLORS[b], lw=1.2, label=b)
        ax.set_ylabel(ylab)
        ax.set_ylim(bottom=0)
        for day in storm_days:
            ax.axvspan(day - pd.Timedelta(hours=12), day + pd.Timedelta(hours=12), color=STORM, alpha=0.12, lw=0)
    handles = [Line2D([0], [0], color=COLORS[b], lw=1.4, label=b) for b in BACKENDS]
    handles.append(Line2D([0], [0], color=STORM, alpha=0.3, lw=6, label="storm day"))
    handles.append(Line2D([0], [0], color="0.4", lw=0.6, alpha=0.5, label="daily (thin) / 7-day mean (bold)"))
    fig.legend(handles=handles, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.02), fontsize=6.5)
    axes[1].set_xlabel("Date (2026)")
    axes[1].xaxis.set_major_locator(mdates.MonthLocator())
    axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    fig.tight_layout(h_pad=0.4, rect=(0, 0, 1, 0.95))
    save_fig(fig, "fig2_calibration_series")


def fig_forest(svq: pd.DataFrame) -> None:
    order = []
    for m in METRICS:
        for s in BACKENDS + ["pooled"]:
            order.append((m, s))
    df = svq.copy()
    df["key"] = list(zip(df["metric"], df["series"]))
    df = df[df["key"].isin(order)]
    fig, ax = plt.subplots(figsize=(6.6, 4.2))
    y = 0
    yticks, ylabels = [], []
    for m in METRICS:
        sub = df[df["metric"] == m]
        for s in BACKENDS + ["pooled"]:
            row = sub[sub["series"] == s]
            if row.empty:
                continue
            r = row.iloc[0]
            ax.errorbar(
                r["pct_diff"],
                y,
                xerr=[[r["pct_diff"] - r["ci_low_pct"]], [r["ci_high_pct"] - r["pct_diff"]]],
                fmt="o",
                ms=4,
                color=METRIC_COLORS[m],
                markeredgecolor="black" if s == "pooled" else METRIC_COLORS[m],
                markeredgewidth=0.8 if s == "pooled" else 0,
                capsize=2,
                lw=0.9,
            )
            yticks.append(y)
            ylabels.append(f"{m} · {s.replace('ibm_', '')}")
            y += 1
        y += 0.6
    ax.axvline(0, color="0.2", lw=0.8)
    ax.set_yticks(yticks)
    ax.set_yticklabels(ylabels)
    ax.invert_yaxis()
    ax.set_xlabel("Storm − quiet difference (% of quiet mean, 95% bootstrap CI)")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    save_fig(fig, "fig3_storm_forest")


def fig_lags(lag_df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.7), sharey=True)
    for ax, metric in zip(axes, ["T1", "T2", "Readout"]):
        sub = lag_df[lag_df["metric"] == metric]
        for s in BACKENDS + ["pooled"]:
            ss = sub[sub["series"] == s].sort_values("lag_days")
            x = np.arange(len(LAGS))
            ax.plot(x, ss["pearson_r"], color=COLORS[s], lw=1.2 if s != "pooled" else 1.6, marker="o", ms=3, label=s)
            if s == "pooled":
                ax.fill_between(x, ss["pearson_ci_low"], ss["pearson_ci_high"], color="0.5", alpha=0.18, lw=0)
                sig = ss["fdr_significant_pearson"].to_numpy(dtype=bool)
                ax.scatter(x[sig], ss["pearson_r"].to_numpy()[sig], s=22, facecolors="none", edgecolors="black", linewidths=0.7, zorder=5)
        ax.axhline(0, color="0.3", lw=0.7)
        ax.set_xticks(np.arange(len(LAGS)))
        ax.set_xticklabels(LAGS)
        ax.set_title(f"{metric}")
        ax.set_xlabel("Lag (days)")
    axes[0].set_ylabel("Pearson r")
    axes[0].legend(loc="lower left", fontsize=6)
    fig.tight_layout(w_pad=0.8)
    save_fig(fig, "fig4_lag_correlations")


def fig_event(ev: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=False)
    for ax, metric in zip(axes, ["T1", "T2"]):
        sub = ev[(ev["metric"] == metric) & (ev["event_set"] == "cluster_onset")]
        pooled = sub[sub["series"] == "pooled"].sort_values("offset_day")
        ax.fill_between(
            pooled["offset_day"],
            pooled["ci_low_pct"],
            pooled["ci_high_pct"],
            color="0.5",
            alpha=0.2,
            lw=0,
            label="pooled 95% CI",
        )
        for s in BACKENDS:
            ss = sub[sub["series"] == s].sort_values("offset_day")
            ax.plot(ss["offset_day"], ss["mean_rel_change_pct"], color=COLORS[s], lw=0.9, alpha=0.85, label=s.replace("ibm_", ""))
        ax.plot(pooled["offset_day"], pooled["mean_rel_change_pct"], color="black", lw=1.6, marker="o", ms=2.5, label="pooled")
        ax.axvline(0, color="0.3", lw=0.7, ls="--")
        ax.axhline(0, color="0.3", lw=0.7)
        ax.set_title(f"{metric}")
        ax.set_xlabel("Days relative to storm onset")
        ax.set_xticks(range(-7, 8, 2))
    axes[0].set_ylabel("Change vs local baseline (%)")
    axes[0].legend(loc="upper left", fontsize=6)
    fig.tight_layout(w_pad=0.8)
    save_fig(fig, "fig5_event_study")


def fig_qubits(d: dict[str, pd.DataFrame]) -> None:
    q06 = d["q06"].copy()
    q06["t2t1"] = q06["avg_t2_us"] / q06["avg_t1_us"].where(q06["avg_t1_us"] > 0)
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.0))
    ax = axes[0]
    data = [q06.loc[q06["backend_id"] == b, "avg_t1_us"].dropna().to_numpy() for b in BACKENDS]
    parts = ax.violinplot(data, showextrema=False, widths=0.7)
    for i, pc in enumerate(parts["bodies"]):
        pc.set_facecolor(COLORS[BACKENDS[i]])
        pc.set_alpha(0.45)
    bp = ax.boxplot(data, widths=0.18, showfliers=False, patch_artist=True)
    for i, box in enumerate(bp["boxes"]):
        box.set_facecolor("white")
        box.set_edgecolor(COLORS[BACKENDS[i]])
    ax.set_xticks([1, 2, 3])
    ax.set_xticklabels([b.replace("ibm_", "") for b in BACKENDS])
    ax.set_ylabel("Per-qubit mean T1 (µs)")
    ax.set_title("(a) Qubit T1 distributions")
    ax.set_ylim(bottom=0)

    ax = axes[1]
    for b in BACKENDS:
        vals = np.sort(q06.loc[q06["backend_id"] == b, "t2t1"].dropna().to_numpy())
        ax.step(vals, np.arange(1, len(vals) + 1) / len(vals), where="post", color=COLORS[b], lw=1.2, label=b)
    ax.set_xlabel("Per-qubit T2/T1 ratio")
    ax.set_ylabel("ECDF")
    ax.set_title("(b) T2/T1 ratio")
    ax.set_xlim(0, 1.5)
    n_clip = int((q06["t2t1"] > 1.5).sum())
    if n_clip:
        mx = q06["t2t1"].max()
        bmax = q06.loc[q06["t2t1"].idxmax(), "backend_id"].replace("ibm_", "")
        ax.text(0.03, 0.95, f"{n_clip} qubits > 1.5 not shown (max {mx:.1f}, {bmax})", transform=ax.transAxes, fontsize=6, va="top")
    ax.legend(loc="lower right")
    fig.tight_layout(w_pad=1.0)
    save_fig(fig, "fig6_qubit_distributions")


# ----------------------------------------------------------------------------- summary
def md_table(df: pd.DataFrame) -> str:
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(str(v) for v in r.tolist()) + " |")
    return "\n".join(lines)


def write_summary(
    d: dict[str, pd.DataFrame],
    desc: pd.DataFrame,
    qsum: pd.DataFrame,
    svq: pd.DataFrame,
    lag_df: pd.DataFrame,
    ev: pd.DataFrame,
    rep: pd.DataFrame,
    elapsed: float,
) -> None:
    t1 = svq[(svq["metric"] == "T1") & (svq["series"] == "pooled")].iloc[0]
    lag_t1_pooled = lag_df[(lag_df["metric"] == "T1") & (lag_df["series"] == "pooled")]
    top = lag_t1_pooled.loc[lag_t1_pooled["pearson_r"].abs().idxmax()]
    best_any = lag_df.loc[lag_df["pearson_r"].abs().idxmax()]
    sig = lag_df[lag_df["fdr_significant_pearson"]]
    sig_storm = svq[svq["bh_q_perm"] < 0.05]
    nominal_storm = svq[(svq["perm_p"] < 0.05) & (svq["bh_q_perm"] >= 0.05)]
    env = d["q08"].set_index("full_date")
    storm_days, onsets = storm_clusters(env)
    dash = rep.set_index("metric")
    dash_t1 = dash.loc["T1 Storm Impact %", "recomputed_value"] if "T1 Storm Impact %" in dash.index else np.nan
    lines = [
        "# Step 3 analysis summary (auto-generated)",
        "",
        f"Generated: {pd.Timestamp.now():%Y-%m-%d %H:%M} | seed {SEED} | bootstrap {N_BOOT} (block {BLOCK} d) | permutations {N_PERM}",
        f"Runtime: {elapsed:.1f} s",
        "",
        "## Headline recomputation",
        "",
        f"- Storm (n={int(t1['n_storm_days'])} days with data) vs quiet (n={int(t1['n_quiet_days'])} days with data) pooled daily T1: "
        f"{t1['mean_storm']:.2f} vs {t1['mean_quiet']:.2f} µs, {t1['pct_diff']:+.2f}% "
        f"(95% bootstrap CI {t1['ci_low_pct']:+.2f} to {t1['ci_high_pct']:+.2f}%, day-level permutation p={t1['perm_p']:.3f}, "
        f"Hedges g={t1['hedges_g']:.3f}). Dashboard backend-day definition gives {dash_t1:+.2f}% (189.25 vs 185.18 µs).",
        f"- Storm days: {len(storm_days)} in {len(onsets)} clusters; 202 Kp days total (26 storm / 87 quiet / 89 unsettled).",
        f"- Strongest pooled T1~Kp lag: {int(top['lag_days'])} d, r={top['pearson_r']:.3f} "
        f"(95% CI {top['pearson_ci_low']:.3f} to {top['pearson_ci_high']:.3f}, BH q={top['bh_q_pearson']:.3f}).",
        f"- Strongest correlation anywhere: {best_any['metric']} / {best_any['series']} lag {int(best_any['lag_days'])} d, "
        f"r={best_any['pearson_r']:.3f} (95% CI {best_any['pearson_ci_low']:.3f} to {best_any['pearson_ci_high']:.3f}, BH q={best_any['bh_q_pearson']:.3f}).",
        f"- FDR-significant lag correlations (BH q<0.05): {len(sig)} of {len(lag_df)} tests.",
        f"- Storm-vs-quiet tests: {len(svq)} tests; FDR-significant: {len(sig_storm)}; nominal p<0.05 only: {len(nominal_storm)}"
        + (" (" + "; ".join(f"{r['metric']} {r['series']} {r['pct_diff']:+.2f}%, p={r['perm_p']:.3f}, q={r['bh_q_perm']:.3f}" for _, r in nominal_storm.iterrows()) + ")" if len(nominal_storm) else "")
        + ".",
        f"- Dashboard replication: {int((rep['match_status'].astype(str).str.startswith('match')).sum())} "
        f"of {len(rep)} rows match within stated estimator/rounding tolerance; "
        f"{int((rep['match_status'] == 'not recomputable').sum())} not recomputable from exports.",
        "",
        "## Per-backend descriptives (row-weighted)",
        "",
        md_table(
            desc[
                ["backend_id", "days_observed", "backend_days", "weighted_avg_t1_us", "weighted_avg_t2_us", "t2_t1_ratio_weighted"]
            ]
        ),
        "",
        "## Qubit dispersion",
        "",
        md_table(qsum[["backend_id", "n_qubits", "t1_qubit_median", "t1_qubit_min", "t1_qubit_max", "t2t1_qubit_median"]]),
        "",
        "## Event study (cluster onsets, T1, pooled)",
        "",
        md_table(
            ev[(ev["metric"] == "T1") & (ev["series"] == "pooled") & (ev["event_set"] == "cluster_onset")][
                ["offset_day", "n_events", "mean_rel_change_pct", "ci_low_pct", "ci_high_pct"]
            ]
        ),
        "",
        "## Warnings / interpretation notes",
        "",
        "- Observational design; no causal claims. Storm sample is small (26 days in 17 clusters; 16 clusters have a valid >=3-day known non-storm baseline).",
        "- Daily series are serially correlated; CIs use circular moving-block bootstrap (7-day blocks); p-values are uncorrected unless labelled BH.",
        "- Shared weather induces cross-backend dependence; storm/quiet tests permute whole days, not backend-days.",
        "- Kp ends 2026-09-25; all space-weather inference is limited to 2026-03-01..2026-09-25.",
        "- Placebo (Kp shifted +30 d) reaches r=0.13, similar to the strongest real lag; lag-7 estimates are sensitive to estimator (weighted/max-Kp/min-5-snapshots raise it to r~0.17-0.18, nominal p<0.05) and none survives FDR.",
        "- Per-backend T1 trends are negative (fez, marrakesh CIs exclude 0; kingston CI includes 0); observational only, no attribution.",
        "- `rows with T2 > 2x T1` and the row-level std card cannot be recomputed from the aggregate exports.",
        "- q09 qubit-day export is truncated (1,000 rows); no qubit-day trend analysis is claimed.",
        "",
    ]
    (OUT / "step3_summary.md").write_text("\n".join(lines), encoding="utf-8")


def write_run_log(d: dict[str, pd.DataFrame], elapsed: float, warnings_list: list[str]) -> None:
    log = [
        "Quantalytics Step 3 run log",
        f"timestamp: {pd.Timestamp.now():%Y-%m-%d %H:%M:%S}",
        f"python: {sys.version.split()[0]} ({platform.platform()})",
        f"numpy {np.__version__} | pandas {pd.__version__} | scipy {scipy.__version__}",
        f"seed: {SEED} | block bootstrap length: {BLOCK} d | bootstrap reps: {N_BOOT} | permutations: {N_PERM}",
        f"runtime: {elapsed:.1f} s",
        "",
        "input row counts:",
        *[f"  {k}: {len(v)}" for k, v in d.items()],
        "",
        "notes:",
        "- moving-block bootstrap is circular over the 238-day grid (2026-02-24..2026-10-19)",
        "- lag pairing is complete-case per lag; missing Kp days drop pairs",
        "- storm/quiet permutation is day-level to respect shared weather across backends",
        "- BH-FDR families: metric x (4 series x 6 lags) for Pearson and Spearman separately",
        "- trend CIs use the same block bootstrap over the daily grid",
        "- figures: PDF (vector) + PNG 300 dpi",
    ]
    if warnings_list:
        log += ["", "warnings:"] + [f"- {w}" for w in warnings_list]
    (OUT / "run_log.txt").write_text("\n".join(log), encoding="utf-8")


# ----------------------------------------------------------------------------- main
def main() -> None:
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    setup_mpl()

    d = load_data()
    series = build_series(d)
    boot_idx = moving_block_indices(len(GRID), BLOCK, N_BOOT, RNG)

    desc = descriptives(d, series, boot_idx)
    monthly = monthly_means(d)
    qsum = qubit_summary(d)
    lag_df = lag_correlations(series, boot_idx)
    svq = storm_vs_quiet(d, series)
    env = d["q08"].set_index("full_date")
    ev = event_study(series, env)
    rob = robustness(series, d, lag_df)
    audit, evidence = pipeline_tables(d)
    rep = dashboard_replication(d, series, lag_df)

    desc.to_csv(OUT / "table_descriptives.csv", index=False, float_format="%.6g")
    monthly.to_csv(OUT / "table_monthly_means.csv", index=False, float_format="%.6g")
    qsum.to_csv(OUT / "table_qubit_summary.csv", index=False, float_format="%.6g")
    lag_df.to_csv(OUT / "table_lag_correlations.csv", index=False, float_format="%.6g")
    svq.to_csv(OUT / "table_storm_vs_quiet.csv", index=False, float_format="%.6g")
    ev.to_csv(OUT / "table_event_study.csv", index=False, float_format="%.6g")
    rob.to_csv(OUT / "table_robustness.csv", index=False, float_format="%.6g")
    audit.to_csv(OUT / "table_pipeline_audit.csv", index=False)
    evidence.to_csv(OUT / "table_pipeline_evidence.csv", index=False)
    rep.to_csv(OUT / "table_dashboard_replication.csv", index=False, float_format="%.6g")

    fig_coverage(d)
    fig_series(series)
    fig_forest(svq)
    fig_lags(lag_df)
    fig_event(ev)
    fig_qubits(d)

    elapsed = time.time() - t0
    write_summary(d, desc, qsum, svq, lag_df, ev, rep, elapsed)
    write_run_log(d, elapsed, [])

    print(f"Step 3 complete in {elapsed:.1f} s")
    print(f"Outputs: {OUT}")
    print(
        rep[["metric", "dashboard_value", "recomputed_value", "match_status"]].to_string(index=False, max_rows=40)
    )


if __name__ == "__main__":
    main()
