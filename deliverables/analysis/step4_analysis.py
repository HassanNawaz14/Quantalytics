#!/usr/bin/env python3
"""Quantalytics Step 4 - robustness, dip handling, effect bounds and Health Index sensitivity.

Inputs  : deliverables/evidence/inbox/*.csv (frozen snapshot 2026-12-16)
          deliverables/evidence/figures/table_*.csv (Step 3 primary tables)
Outputs : deliverables/evidence/figures/step4_* tables/figures, step4_summary.md,
          step4_run_log.txt

Design notes
------------
- Does not modify step3_analysis.py or any pipeline code; imports and reuses its
  loaders/definitions (GRID, bands, bootstrap helpers, BH-FDR).
- Deterministic: all random draws use seeds derived from SEED = 20261216.
- `--variant` selects which daily-series variant is run through the B3/B4/B6/B7/B8
  pipeline: `raw`, `demeaned` (B2: per-backend mean removed) or `dip_handled`
  (B1: canonical May dip window 2026-05-15..2026-06-03 set to missing).
  `all` (default) runs the three.
- The B1/B2 comparison tables are always computed for all handling variants.
- Native NumPy/SciPy only.
"""

from __future__ import annotations

import argparse
import platform
import sys
import time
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
import step3_analysis as s3  # noqa: E402

# ----------------------------------------------------------------------------- config
SEED = s3.SEED
GRID = s3.GRID
N = len(GRID)
LAGS = s3.LAGS
METRICS = s3.METRICS
BACKENDS = s3.BACKENDS
STORM_BAND = "storm"
QUIET_BAND = "quiet"
N_BOOT4 = 5000      # Step 4 bootstrap replications
N_BOOT_CMP = 2000   # trend / lag CI replications in comparisons
N_BOOT_FE = 2000    # backend fixed-effects bootstrap
N_PERM = s3.N_PERM  # 10,000
Z975 = stats.norm.ppf(0.975)
Z80 = stats.norm.ppf(0.80)
MDE_FACTOR = Z975 + Z80  # 2.8016 at alpha=0.05, 80% power
DIP_SEARCH = dict(start_lo=pd.Timestamp("2026-04-25"), start_hi=pd.Timestamp("2026-05-20"), min_len=7, max_len=25)

VARIANT_LABELS = {"raw": "raw", "demeaned": "demeaned", "dip_handled": "exclude_window"}
PIPELINE_VARIANTS = ["raw", "demeaned", "dip_handled"]


# ----------------------------------------------------------------------------- helpers
def rng(offset: int) -> np.random.Generator:
    return np.random.default_rng(SEED + offset)


def corr_rows(X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    """Row-wise Pearson r with NaN handling; broadcasts Y to X's shape."""
    X = np.asarray(X, dtype=float)
    Y = np.broadcast_to(np.asarray(Y, dtype=float), X.shape)
    valid = np.isfinite(X) & np.isfinite(Y)
    xv = np.where(valid, X, 0.0)
    yv = np.where(valid, Y, 0.0)
    n = valid.sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        sx = xv.sum(axis=1)
        sy = yv.sum(axis=1)
        sxx = (xv * xv).sum(axis=1)
        syy = (yv * yv).sum(axis=1)
        sxy = (xv * yv).sum(axis=1)
        cov = sxy - sx * sy / n
        vx = sxx - sx * sx / n
        vy = syy - sy * sy / n
        r = cov / np.sqrt(vx * vy)
    r[(n < 5) | ~np.isfinite(r)] = np.nan
    return r


def slope_rows(X: np.ndarray, Y: np.ndarray, D: np.ndarray | None = None):
    """Row-wise OLS slope of Y on X, optionally controlling for a binary D (group means removed)."""
    Y = np.asarray(Y, dtype=float)
    one_d = Y.ndim == 1
    if one_d:
        Y = Y[None, :]
    X = np.broadcast_to(np.asarray(X, dtype=float), Y.shape)
    valid = np.isfinite(X) & np.isfinite(Y)
    xv = np.where(valid, X, 0.0)
    yv = np.where(valid, Y, 0.0)
    n = valid.sum(axis=1)
    if D is None:
        mx = xv.sum(axis=1) / np.maximum(n, 1)
        my = yv.sum(axis=1) / np.maximum(n, 1)
        xc = np.where(valid, X - mx[:, None], 0.0)
        yc = np.where(valid, Y - my[:, None], 0.0)
    else:
        D = np.broadcast_to(np.asarray(D, dtype=float), Y.shape)
        m1 = valid & (D > 0.5)
        m0 = valid & ~(D > 0.5)
        n1 = m1.sum(axis=1)
        n0 = m0.sum(axis=1)
        mx1 = (xv * m1).sum(axis=1) / np.maximum(n1, 1)
        mx0 = (xv * m0).sum(axis=1) / np.maximum(n0, 1)
        my1 = (yv * m1).sum(axis=1) / np.maximum(n1, 1)
        my0 = (yv * m0).sum(axis=1) / np.maximum(n0, 1)
        mx = np.where(D > 0.5, mx1[:, None], mx0[:, None])
        my = np.where(D > 0.5, my1[:, None], my0[:, None])
        xc = np.where(valid, X - mx, 0.0)
        yc = np.where(valid, Y - my, 0.0)
    den = (xc * xc).sum(axis=1)
    num = (xc * yc).sum(axis=1)
    out = np.full(Y.shape[0], np.nan)
    ok = (n >= 10) & (den > 0)
    out[ok] = num[ok] / den[ok]
    return float(out[0]) if one_d else out


def stationary_indices(n: int, mean_block: float, n_boot: int, rng_: np.random.Generator) -> np.ndarray:
    """Politis-Romano (1994) stationary bootstrap indices, shape (n_boot, n)."""
    p_new = 1.0 / float(mean_block)
    idx = np.empty((n_boot, n), dtype=np.int64)
    idx[:, 0] = rng_.integers(0, n, size=n_boot)
    for t in range(1, n):
        new_start = rng_.random(n_boot) < p_new
        idx[:, t] = np.where(new_start, rng_.integers(0, n, size=n_boot), (idx[:, t - 1] + 1) % n)
    return idx


def lagged_kp(kp: np.ndarray, lag: int) -> np.ndarray:
    x = np.empty_like(kp, dtype=float)
    if lag == 0:
        x[:] = kp
    else:
        x[lag:] = kp[: len(kp) - lag]
        x[:lag] = np.nan
    return x


def lag_matrix_rows(K: np.ndarray, lag: int) -> np.ndarray:
    """Apply lag pairing to each row of K (R,N): X[r,t] = K[r,t-lag], NaN for t<lag."""
    K = np.asarray(K, dtype=float)
    R, n = K.shape
    X = np.full_like(K, np.nan)
    if lag == 0:
        X[:] = K
    else:
        X[:, lag:] = K[:, : n - lag]
    return X


def perm_test_fast(values: np.ndarray, labels: np.ndarray, rng_: np.random.Generator, n_perm: int = N_PERM) -> tuple[float, float]:
    """Two-sided day-level permutation test (label permutation among storm/quiet days with data)."""
    s_mask = labels == STORM_BAND
    v_s = values[s_mask]
    v_q = values[~s_mask]
    ns, nq = len(v_s), len(v_q)
    if ns < 2 or nq < 2:
        return np.nan, np.nan
    obs = float(np.mean(v_s) - np.mean(v_q))
    m = ns + nq
    keys = rng_.random((n_perm, m))
    idx = np.argpartition(keys, ns - 1, axis=1)[:, :ns]
    sel = values[idx]
    sm = sel.sum(axis=1)
    tot = float(values.sum())
    diffs = sm / ns - (tot - sm) / nq
    ge = int(np.sum(np.abs(diffs) >= abs(obs) - 1e-12))
    return obs, (ge + 1) / (n_perm + 1)


def encode_bands(band: pd.Series) -> np.ndarray:
    arr = band.to_numpy(dtype=object)
    enc = np.full(N, -1, dtype=np.int8)
    enc[arr == STORM_BAND] = 1
    enc[arr == QUIET_BAND] = 0
    return enc


def build_label_mats(band: pd.Series) -> dict:
    """Label matrices for circular shifts (all N-1) and 7-day block permutations."""
    enc = encode_bands(band)
    shift_idx = (np.arange(N)[None, :] - np.arange(1, N)[:, None]) % N
    cs = enc[shift_idx]
    nb = N // 7
    blocks = enc[: nb * 7].reshape(nb, 7)
    perms = np.empty((N_PERM, nb), dtype=np.int64)
    rng_ = rng(11)
    for p in range(N_PERM):
        perms[p] = rng_.permutation(nb)
    bp = blocks[perms].reshape(N_PERM, nb * 7)
    return {
        "cs": ((cs == 1).astype(np.float32), (cs == 0).astype(np.float32)),
        "bp": ((bp == 1).astype(np.float32), (bp == 0).astype(np.float32)),
    }


def label_null_stats(mats: dict, v: np.ndarray) -> dict[str, np.ndarray]:
    valid = np.isfinite(v)
    vf = np.where(valid, v, 0.0)
    vm = valid.astype(np.float64)
    out = {}
    for key, (ms, mq) in mats.items():
        ns = ms @ vm
        nq = mq @ vm
        ss = ms @ vf
        sq = mq @ vf
        with np.errstate(invalid="ignore", divide="ignore"):
            st = ss / np.maximum(ns, 1.0) - sq / np.maximum(nq, 1.0)
        st[(ns < 1) | (nq < 1)] = np.nan
        out[key] = st
    return out


def p_from_null(null: np.ndarray, obs: float) -> tuple[float, int]:
    null = np.asarray(null, dtype=float)
    null = null[np.isfinite(null)]
    if not np.isfinite(obs) or null.size == 0:
        return np.nan, int(null.size)
    ge = int(np.sum(np.abs(null) >= abs(obs) - 1e-12))
    return (ge + 1) / (null.size + 1), int(null.size)


def get_env_band(d: dict) -> tuple[pd.DataFrame, pd.Series]:
    env = d["q08"].set_index("full_date")
    band = s3.bands_from_env(env["kp_max"]).reindex(GRID)
    return env, band


# ----------------------------------------------------------------------------- variants
def rebuild_pooled(series: dict[str, pd.Series]) -> dict[str, pd.Series]:
    for m in METRICS:
        series[f"pooled|{m}"] = pd.concat([series[f"{b}|{m}"] for b in BACKENDS], axis=1).mean(axis=1, skipna=True)
    return series


def transformed(series: dict[str, pd.Series], kind: str, dip_window: tuple[pd.Timestamp, pd.Timestamp] | None = None) -> dict[str, pd.Series]:
    out = {k: v.copy() for k, v in series.items()}
    if kind == "raw":
        return out
    if kind in ("exclude_window", "dip_handled"):
        ws, we = dip_window
        mask = pd.Series((GRID >= ws) & (GRID <= we), index=GRID)
        for b in BACKENDS:
            for m in METRICS:
                out[f"{b}|{m}"] = out[f"{b}|{m}"].mask(mask)
        return rebuild_pooled(out)
    if kind == "demeaned":
        for b in BACKENDS:
            for m in METRICS:
                y = out[f"{b}|{m}"]
                out[f"{b}|{m}"] = y - y.mean(skipna=True)
        return rebuild_pooled(out)
    if kind == "zscore":
        for b in BACKENDS:
            for m in METRICS:
                y = out[f"{b}|{m}"]
                mu = y.mean(skipna=True)
                sd = y.std(skipna=True)
                out[f"{b}|{m}"] = (y - mu) / sd if sd > 0 else y * np.nan
        return rebuild_pooled(out)
    if kind == "detrended":
        for b in BACKENDS:
            for m in METRICS:
                y = out[f"{b}|{m}"]
                med = y.rolling(30, center=True, min_periods=15).median()
                out[f"{b}|{m}"] = y - med
        return rebuild_pooled(out)
    if kind == "first_diff":
        for b in BACKENDS:
            for m in METRICS:
                out[f"{b}|{m}"] = out[f"{b}|{m}"].diff()
        return rebuild_pooled(out)
    raise ValueError(f"unknown variant kind: {kind}")


def quiet_reference(series_raw: dict[str, pd.Series], band: pd.Series) -> dict[tuple[str, str], float]:
    bn = band.to_numpy(dtype=object)
    ref = {}
    for m in METRICS:
        for sname in BACKENDS + ["pooled"]:
            v = series_raw[f"{sname}|{m}"].to_numpy(dtype=float)
            ok = np.isfinite(v) & (bn == QUIET_BAND)
            ref[(m, sname)] = float(np.mean(v[ok])) if ok.any() else np.nan
    return ref


# ----------------------------------------------------------------------------- B1 dip
def detect_dip_window(y: pd.Series, **kwargs) -> dict | None:
    params = {**DIP_SEARCH, **(kwargs or {})}
    mask = y.notna().to_numpy()
    yv = y.to_numpy(dtype=float)
    t = np.arange(N, dtype=float)
    idx_lo = int(np.argmax(GRID >= params["start_lo"]))
    idx_hi = int(np.argmax(GRID >= params["start_hi"]))
    x0 = np.column_stack([np.ones(N), t])
    b0 = np.linalg.lstsq(x0[mask], yv[mask], rcond=None)[0]
    rss0 = float(np.sum((yv[mask] - x0[mask] @ b0) ** 2))
    best = None
    for i in range(idx_lo, idx_hi + 1):
        for length in range(params["min_len"], params["max_len"] + 1):
            j = i + length - 1
            if j >= N:
                continue
            dum = ((t >= i) & (t <= j)).astype(float)
            X = np.column_stack([np.ones(N), t, dum])
            beta = np.linalg.lstsq(X[mask], yv[mask], rcond=None)[0]
            if beta[2] >= 0:
                continue
            rss = float(np.sum((yv[mask] - X[mask] @ beta) ** 2))
            gain = rss0 - rss
            if best is None or gain > best["rss_gain"]:
                best = {
                    "window_start": GRID[i],
                    "window_end": GRID[j],
                    "n_days": int(j - i + 1),
                    "shift": float(beta[2]),
                    "rss_gain": gain,
                    "rss0": rss0,
                    "rss": rss,
                }
    return best


def dip_search_table(series_raw: dict[str, pd.Series]) -> pd.DataFrame:
    rows = []
    for metric in ["T1", "T2"]:
        for sname in ["pooled"] + BACKENDS:
            res = detect_dip_window(series_raw[f"{sname}|{metric}"])
            if res is None:
                rows.append({"scope": sname, "metric": metric, "found": False, "window_start": None, "window_end": None, "n_days": None, "shift": None, "rss_gain": None})
            else:
                rows.append(
                    {
                        "scope": sname,
                        "metric": metric,
                        "found": True,
                        "window_start": res["window_start"].date().isoformat(),
                        "window_end": res["window_end"].date().isoformat(),
                        "n_days": res["n_days"],
                        "shift": round(res["shift"], 3),
                        "rss_gain": round(res["rss_gain"], 2),
                    }
                )
    return pd.DataFrame(rows)


def dip_diagnostics(d: dict, series_raw: dict[str, pd.Series], band: pd.Series, window: tuple[pd.Timestamp, pd.Timestamp]) -> pd.DataFrame:
    ws, we = window
    q02 = d["q02"]
    wb = band[(GRID >= ws) & (GRID <= we)]
    rows = []
    for b in BACKENDS:
        row = {"backend_id": b, "window_start": ws.date().isoformat(), "window_end": we.date().isoformat()}
        for m, label in [("T1", "t1"), ("T2", "t2"), ("Readout", "readout")]:
            y = series_raw[f"{b}|{m}"]
            pre = y[(GRID >= ws - pd.Timedelta(days=28)) & (GRID < ws)]
            win = y[(GRID >= ws) & (GRID <= we)]
            post = y[(GRID > we) & (GRID <= we + pd.Timedelta(days=28))]
            pre_m = float(pre.mean())
            win_m = float(win.mean())
            row[f"{label}_pre28_mean"] = round(pre_m, 6)
            row[f"{label}_window_mean"] = round(win_m, 6)
            row[f"{label}_post28_mean"] = round(float(post.mean()), 6)
            row[f"{label}_window_change_pct"] = round((win_m / pre_m - 1) * 100, 3) if pre_m else None
        sub = q02[(q02["backend_id"] == b) & (q02["full_date"] >= ws) & (q02["full_date"] <= we)]
        row["n_days_with_data"] = int(sub["full_date"].nunique())
        row["qubit_count_min"] = int(sub["qubit_count"].min()) if len(sub) else None
        row["qubit_count_max"] = int(sub["qubit_count"].max()) if len(sub) else None
        row["calibration_count_mean"] = round(float(sub["calibration_count"].mean()), 3) if len(sub) else None
        row["calibration_count_min"] = int(sub["calibration_count"].min()) if len(sub) else None
        row["calibration_count_max"] = int(sub["calibration_count"].max()) if len(sub) else None
        row["storm_days_in_window"] = int((wb == "storm").sum())
        row["quiet_days_in_window"] = int((wb == "quiet").sum())
        row["unsettled_days_in_window"] = int((wb == "unsettled").sum())
        row["missing_band_days_in_window"] = int(wb.isna().sum())
        rows.append(row)
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- B1/B2 comparison
def quick_lag_df(series_v: dict[str, pd.Series], kp: pd.Series) -> pd.DataFrame:
    kp_arr = kp.to_numpy(dtype=float)
    rows = []
    for metric in ["T1", "T2", "Readout"]:
        for sname in BACKENDS + ["pooled"]:
            y = series_v[f"{sname}|{metric}"].to_numpy(dtype=float)
            for lag in LAGS:
                x = lagged_kp(kp_arr, lag)
                r, p, n = s3.pearson_test(x, y)
                rows.append({"metric": metric, "series": sname, "lag_days": lag, "n_pairs": n, "pearson_r": r, "pearson_p": p})
    return pd.DataFrame(rows)


def storm_pooled_contrast(series_v: dict[str, pd.Series], band: pd.Series, ref_means: dict, metric: str = "T1", sname: str = "pooled", seed: int = 101) -> dict:
    bn = band.to_numpy(dtype=object)
    v = series_v[f"{sname}|{metric}"].to_numpy(dtype=float)
    valid = np.isfinite(v) & pd.notna(bn)
    sv = v[valid & (bn == STORM_BAND)]
    qv = v[valid & (bn == QUIET_BAND)]
    diff = float(np.mean(sv) - np.mean(qv))
    ref = ref_means[(metric, sname)]
    pct = diff / ref * 100 if np.isfinite(ref) and ref != 0 else np.nan
    rng_b = rng(seed)
    idx_s = rng_b.integers(0, len(sv), (N_BOOT_CMP, len(sv)))
    idx_q = rng_b.integers(0, len(qv), (N_BOOT_CMP, len(qv)))
    draws = sv[idx_s].mean(axis=1) - qv[idx_q].mean(axis=1)
    lo_n, hi_n = np.percentile(draws, [2.5, 97.5])
    lo_p = lo_n / ref * 100 if np.isfinite(ref) and ref != 0 else np.nan
    hi_p = hi_n / ref * 100 if np.isfinite(ref) and ref != 0 else np.nan
    mask_sq = valid & np.isin(bn, [STORM_BAND, QUIET_BAND])
    _, p_perm = perm_test_fast(v[mask_sq], bn[mask_sq], rng(seed + 1))
    return {
        "diff_native": diff,
        "pct_ref": pct,
        "pct_ci_low": float(lo_p),
        "pct_ci_high": float(hi_p),
        "native_ci_low": float(lo_n),
        "native_ci_high": float(hi_n),
        "perm_p": float(p_perm),
        "n_storm": int(len(sv)),
        "n_quiet": int(len(qv)),
    }


def variant_key_stats(series_map: dict[str, dict[str, pd.Series]], band: pd.Series, ref_means: dict, dip_window) -> pd.DataFrame:
    """Comparison table: trends (T1/T2/Readout x 3 backends), pooled T1 storm contrast, pooled T1 lag-7, max|r| 72."""
    rows = []
    grid_x = np.arange(N, dtype=float)
    ws, we = dip_window
    dummy = ((GRID >= ws) & (GRID <= we)).astype(float)

    steps = pd.read_csv(s3.OUT / "table_descriptives.csv").set_index("backend_id")
    trend_specs = [
        ("original", None, None),
        ("level_shift_dummy", None, "dummy"),
        ("exclude_window", "exclude_window", None),
        ("detrended", "detrended", None),
        ("demeaned", "demeaned", None),
    ]
    boot_tr = s3.moving_block_indices(N, s3.BLOCK, N_BOOT_CMP, rng(102))
    Xb_grid = grid_x[boot_tr]
    for vname, kind, control in trend_specs:
        if vname == "original":
            for b in BACKENDS:
                for m in ["T1", "T2", "Readout"]:
                    key = m.lower()
                    rows.append(
                        {
                            "variant": "original",
                            "analysis": "trend_per_30d",
                            "metric": m,
                            "series": b,
                            "estimate": float(steps.loc[b, f"{key}_trend_per_30d"]),
                            "ci_low": float(steps.loc[b, f"{key}_trend_ci_low"]),
                            "ci_high": float(steps.loc[b, f"{key}_trend_ci_high"]),
                            "p": np.nan,
                            "n": int(steps.loc[b, "days_observed"]),
                            "unit": "native units per 30 days",
                            "native_estimate": float(steps.loc[b, f"{key}_trend_per_30d"]),
                            "native_ci_low": float(steps.loc[b, f"{key}_trend_ci_low"]),
                            "native_ci_high": float(steps.loc[b, f"{key}_trend_ci_high"]),
                            "note": "step3 primary",
                        }
                    )
            continue
        sv = series_map.get(vname, series_map["original"])
        for b in BACKENDS:
            for m in ["T1", "T2", "Readout"]:
                y = sv[f"{b}|{m}"].to_numpy(dtype=float)
                Yb = y[boot_tr]
                if control == "dummy":
                    Db = dummy[boot_tr]
                    slopes = slope_rows(Xb_grid, Yb, Db) * 30
                    sl = slope_rows(grid_x, y, dummy) * 30
                else:
                    slopes = slope_rows(Xb_grid, Yb) * 30
                    sl = slope_rows(grid_x, y) * 30
                slopes = slopes[np.isfinite(slopes)]
                lo, hi = np.percentile(slopes, [2.5, 97.5]) if slopes.size else (np.nan, np.nan)
                rows.append(
                    {
                        "variant": vname,
                        "analysis": "trend_per_30d",
                        "metric": m,
                        "series": b,
                        "estimate": float(sl),
                        "ci_low": float(lo),
                        "ci_high": float(hi),
                        "p": np.nan,
                        "n": int(np.isfinite(y).sum()),
                        "unit": "native units per 30 days",
                        "native_estimate": float(sl),
                        "native_ci_low": float(lo),
                        "native_ci_high": float(hi),
                        "note": "level-shift dummy 2026-05-15..2026-06-03" if control == "dummy" else f"variant={kind}",
                    }
                )

    for vname in ["original", "exclude_window", "detrended", "first_diff", "demeaned"]:
        res = storm_pooled_contrast(series_map[vname], band, ref_means, "T1", "pooled", seed=103)
        unit = "% of raw pooled quiet mean"
        if vname == "first_diff":
            unit = "% of raw pooled quiet mean per day"
        rows.append(
            {
                "variant": vname,
                "analysis": "storm_contrast_pooled_T1",
                "metric": "T1",
                "series": "pooled",
                "estimate": res["pct_ref"],
                "ci_low": res["pct_ci_low"],
                "ci_high": res["pct_ci_high"],
                "p": res["perm_p"],
                "n": res["n_storm"] + res["n_quiet"],
                "unit": unit,
                "native_estimate": res["diff_native"],
                "native_ci_low": res["native_ci_low"],
                "native_ci_high": res["native_ci_high"],
                "note": f"{res['n_storm']} storm / {res['n_quiet']} quiet days",
            }
        )

    kp = series_map["original"]["env|kp_avg"]
    for vname in ["original", "exclude_window", "detrended", "first_diff", "demeaned", "zscore"]:
        ldf = quick_lag_df(series_map[vname], kp)
        lag7 = ldf[(ldf["metric"] == "T1") & (ldf["series"] == "pooled") & (ldf["lag_days"] == 7)].iloc[0]
        rows.append(
            {
                "variant": vname,
                "analysis": "lag7_pooled_T1",
                "metric": "T1",
                "series": "pooled",
                "estimate": float(lag7["pearson_r"]),
                "ci_low": np.nan,
                "ci_high": np.nan,
                "p": float(lag7["pearson_p"]),
                "n": int(lag7["n_pairs"]),
                "unit": "Pearson r",
                "native_estimate": float(lag7["pearson_r"]),
                "native_ci_low": np.nan,
                "native_ci_high": np.nan,
                "note": f"variant={vname}",
            }
        )
        top = ldf.loc[ldf["pearson_r"].abs().idxmax()]
        rows.append(
            {
                "variant": vname,
                "analysis": "max_abs_r_72",
                "metric": str(top["metric"]),
                "series": str(top["series"]),
                "estimate": float(abs(top["pearson_r"])),
                "ci_low": np.nan,
                "ci_high": np.nan,
                "p": np.nan,
                "n": 72,
                "unit": "|Pearson r|",
                "native_estimate": float(abs(top["pearson_r"])),
                "native_ci_low": np.nan,
                "native_ci_high": np.nan,
                "note": f"strongest cell: {top['metric']} {top['series']} lag {int(top['lag_days'])} (r={top['pearson_r']:.4f})",
            }
        )
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- B2 demeaned
def backend_fe(d: dict, band: pd.Series) -> pd.DataFrame:
    q02 = d["q02"].copy()
    q02 = q02.merge(band.rename("band"), left_on="full_date", right_index=True, how="left")
    q02["T2/T1"] = q02["avg_t2_us"] / q02["avg_t1_us"].where(q02["avg_t1_us"] > 0)
    cols = {"T1": "avg_t1_us", "T2": "avg_t2_us", "Readout": "avg_readout_error", "T2/T1": "T2/T1"}
    day_pos = {dt: i for i, dt in enumerate(GRID)}
    idx = s3.moving_block_indices(N, s3.BLOCK, N_BOOT_FE, rng(120))
    rows = []
    for metric, col in cols.items():
        sub = q02[q02["band"].isin([STORM_BAND, QUIET_BAND]) & q02[col].notna()].copy()
        sub["day"] = sub["full_date"].map(day_pos)
        storm = (sub["band"] == STORM_BAND).astype(float).to_numpy()
        dk = (sub["backend_id"] == "ibm_kingston").astype(float).to_numpy()
        dm = (sub["backend_id"] == "ibm_marrakesh").astype(float).to_numpy()
        X = np.column_stack([np.ones(len(sub)), storm, dk, dm])
        y = sub[col].to_numpy(dtype=float)
        se = np.nan
        p_nom = np.nan
        coef = np.nan
        try:
            beta, *_ = np.linalg.lstsq(X, y, rcond=None)
            coef = float(beta[1])
            resid = y - X @ beta
            dof = max(len(y) - X.shape[1], 1)
            sigma2 = float(resid @ resid / dof)
            cov = sigma2 * np.linalg.inv(X.T @ X)
            se = float(np.sqrt(max(cov[1, 1], 0.0)))
            p_nom = float(2 * (1 - stats.t.cdf(abs(coef) / se, dof))) if se > 0 else np.nan
        except np.linalg.LinAlgError:
            pass
        day_ids = sub["day"].to_numpy(dtype=int)
        boots = np.empty(N_BOOT_FE)
        for r in range(N_BOOT_FE):
            w = np.bincount(idx[r], minlength=N).astype(float)
            wr = w[day_ids]
            XtW = X.T * wr
            try:
                b = np.linalg.solve(XtW @ X, XtW @ y)
                boots[r] = b[1]
            except np.linalg.LinAlgError:
                boots[r] = np.nan
        lo, hi = np.nanpercentile(boots, [2.5, 97.5])
        quiet_mean = float(sub.loc[sub["band"] == QUIET_BAND, col].mean())
        rows.append(
            {
                "metric": metric,
                "coef": coef,
                "coef_se_nominal": se,
                "p_nominal": p_nom,
                "pct_of_quiet_mean": coef / quiet_mean * 100,
                "ci_low_native": float(lo),
                "ci_high_native": float(hi),
                "ci_low_pct": float(lo) / quiet_mean * 100,
                "ci_high_pct": float(hi) / quiet_mean * 100,
                "quiet_mean": quiet_mean,
                "n_rows": int(len(sub)),
                "n_storm_rows": int(storm.sum()),
                "n_days": int(sub["full_date"].nunique()),
                "note": "OLS y ~ storm + backend FE (fez reference); CI day-level circular block bootstrap (b=7, 2000 reps)",
            }
        )
    return pd.DataFrame(rows)


def reporting_counts(d: dict, band: pd.Series) -> pd.DataFrame:
    q04 = d["q04"].set_index("full_date").reindex(GRID)
    nrep = q04["backends_reporting"].fillna(0).astype(int)
    bdf = pd.DataFrame({"band": band.fillna("missing").to_numpy(), "n_backends": nrep.to_numpy()})
    rows = []
    for label, sub in [("all", bdf)] + [(b, bdf[bdf["band"] == b]) for b in ["storm", "quiet", "unsettled", "missing"]]:
        vc = sub["n_backends"].value_counts()
        for k in [0, 1, 2, 3]:
            rows.append({"band": label, "n_backends_reporting": k, "n_days": int(vc.get(k, 0))})
    return pd.DataFrame(rows)


def demeaned_comparison(d: dict, series_map: dict[str, dict[str, pd.Series]], band: pd.Series, ref_means: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rows = []
    for metric in METRICS:
        for vname in ["original", "demeaned", "zscore"]:
            res = storm_pooled_contrast(series_map[vname], band, ref_means, metric, "pooled", seed=121)
            rows.append(
                {
                    "section": "storm_pooled",
                    "variant": vname,
                    "metric": metric,
                    "series": "pooled",
                    "value": res["diff_native"],
                    "value_pct_of_raw_quiet_mean": res["pct_ref"] if vname != "zscore" else np.nan,
                    "ci_low": res["native_ci_low"],
                    "ci_high": res["native_ci_high"],
                    "ci_low_pct": res["pct_ci_low"] if vname != "zscore" else np.nan,
                    "ci_high_pct": res["pct_ci_high"] if vname != "zscore" else np.nan,
                    "p": res["perm_p"],
                    "n_storm": res["n_storm"],
                    "n_quiet": res["n_quiet"],
                    "unit": "native units" if vname != "zscore" else "SD units",
                    "note": "pooled daily series; % of raw pooled quiet mean",
                }
            )
    fe = backend_fe(d, band)
    for _, r in fe.iterrows():
        rows.append(
            {
                "section": "backend_fe",
                "variant": "fe",
                "metric": r["metric"],
                "series": "backend-day",
                "value": r["coef"],
                "value_pct_of_raw_quiet_mean": r["pct_of_quiet_mean"],
                "ci_low": r["ci_low_native"],
                "ci_high": r["ci_high_native"],
                "ci_low_pct": r["ci_low_pct"],
                "ci_high_pct": r["ci_high_pct"],
                "p": r["p_nominal"],
                "n_storm": r["n_storm_rows"],
                "n_quiet": r["n_rows"] - r["n_storm_rows"],
                "unit": "native units",
                "note": r["note"],
            }
        )
    kp = series_map["original"]["env|kp_avg"]
    for vname in ["original", "demeaned", "zscore"]:
        ldf_all = quick_lag_df(series_map[vname], kp)
        l7 = ldf_all[(ldf_all["metric"] == "T1") & (ldf_all["series"] == "pooled") & (ldf_all["lag_days"] == 7)].iloc[0]
        rows.append(
            {
                "section": "lag7_pooled_T1",
                "variant": vname,
                "metric": "T1",
                "series": "pooled",
                "value": l7["pearson_r"],
                "value_pct_of_raw_quiet_mean": np.nan,
                "ci_low": np.nan,
                "ci_high": np.nan,
                "ci_low_pct": np.nan,
                "ci_high_pct": np.nan,
                "p": l7["pearson_p"],
                "n_storm": np.nan,
                "n_quiet": int(l7["n_pairs"]),
                "unit": "Pearson r",
                "note": "lag 7 days, Kp levels",
            }
        )
        top = ldf_all.loc[ldf_all["pearson_r"].abs().idxmax()]
        rows.append(
            {
                "section": "max_abs_r_72",
                "variant": vname,
                "metric": top["metric"],
                "series": top["series"],
                "value": abs(top["pearson_r"]),
                "value_pct_of_raw_quiet_mean": np.nan,
                "ci_low": np.nan,
                "ci_high": np.nan,
                "ci_low_pct": np.nan,
                "ci_high_pct": np.nan,
                "p": top["pearson_p"],
                "n_storm": np.nan,
                "n_quiet": int(top["n_pairs"]),
                "unit": "|Pearson r|",
                "note": f"strongest cell: {top['metric']} {top['series']} lag {int(top['lag_days'])}",
            }
        )
    comp = pd.DataFrame(rows)

    base_lag = pd.read_csv(s3.OUT / "table_lag_correlations.csv")
    boot_lag = s3.moving_block_indices(N, s3.BLOCK, N_BOOT_CMP, rng(122))
    kp_arr = kp.to_numpy(dtype=float)
    lag_cache = {}
    lag_rows = []
    for vname in ["original", "demeaned", "zscore"]:
        sv = series_map[vname]
        for metric in ["T1", "T2", "Readout"]:
            y = sv[f"pooled|{metric}"].to_numpy(dtype=float)
            yb = y[boot_lag]
            for lag in LAGS:
                if lag not in lag_cache:
                    lag_cache[lag] = lagged_kp(kp_arr, lag)
                X = lag_cache[lag]
                r, p, n = s3.pearson_test(X, y)
                if vname == "original":
                    b = base_lag[(base_lag["metric"] == metric) & (base_lag["series"] == "pooled") & (base_lag["lag_days"] == lag)].iloc[0]
                    r = float(b["pearson_r"]); p = float(b["pearson_p"]); n = int(b["n_pairs"])
                    lo, hi = float(b["pearson_ci_low"]), float(b["pearson_ci_high"])
                else:
                    rb = corr_rows(X[boot_lag], yb)
                    rb = rb[np.isfinite(rb)]
                    lo, hi = np.percentile(rb, [2.5, 97.5]) if rb.size else (np.nan, np.nan)
                lag_rows.append({"variant": vname, "metric": metric, "series": "pooled", "lag_days": lag, "n_pairs": n, "pearson_r": r, "pearson_ci_low": float(lo), "pearson_ci_high": float(hi), "pearson_p": p})
    lags_df = pd.DataFrame(lag_rows)

    ev_rows = []
    storm_days, onsets = s3.storm_clusters(d["q08"].set_index("full_date"))
    offsets = list(range(-7, 8))
    boot_ev = rng(123)
    for vname in ["original", "demeaned"]:
        sv = series_map[vname]
        for metric in ["T1", "T2"]:
            y = sv[f"pooled|{metric}"]
            for event_set, events in [("cluster_onset", onsets), ("all_storm_days", storm_days)]:
                per_off = {off: [] for off in offsets}
                base_n = []
                for e in events:
                    base_days = []
                    for off in range(-7, 0):
                        dt = e + pd.Timedelta(days=off)
                        if dt not in y.index:
                            continue
                        if band.get(dt, np.nan) not in (QUIET_BAND, "unsettled"):
                            continue
                        val = y.get(dt, np.nan)
                        if pd.notna(val):
                            base_days.append(val)
                    if len(base_days) < 3:
                        continue
                    baseline = float(np.mean(base_days))
                    if baseline == 0 or not np.isfinite(baseline):
                        continue
                    base_n.append(len(base_days))
                    for off in offsets:
                        dt = e + pd.Timedelta(days=off)
                        val = y.get(dt, np.nan) if dt in y.index else np.nan
                        if pd.notna(val):
                            per_off[off].append((float(val), baseline))
                for off in offsets:
                    arr = per_off[off]
                    if len(arr) == 0:
                        ev_rows.append({"variant": vname, "metric": metric, "series": "pooled", "event_set": event_set, "offset_day": off, "n_events": 0, "mean_change_native": np.nan, "ci_low_native": np.nan, "ci_high_native": np.nan, "mean_rel_change_pct": np.nan, "ci_low_pct": np.nan, "ci_high_pct": np.nan, "avg_baseline_days": np.nan, "note": ""})
                        continue
                    vals = np.array([a[0] for a in arr])
                    bases = np.array([a[1] for a in arr])
                    native = vals - bases
                    idxb = boot_ev.integers(0, len(native), (N_BOOT_CMP, len(native)))
                    nd = native[idxb].mean(axis=1)
                    lo_n, hi_n = np.percentile(nd, [2.5, 97.5])
                    if vname == "original":
                        rd = (vals / bases - 1) * 100
                        rel_boot = rd[idxb].mean(axis=1)
                        lo_r, hi_r = np.percentile(rel_boot, [2.5, 97.5])
                        mean_rel, note = float(np.mean(rd)), "relative vs local baseline"
                    else:
                        mean_rel, lo_r, hi_r, note = np.nan, np.nan, np.nan, "demeaned series: level removed, native change reported; relative % not defined"
                    ev_rows.append(
                        {
                            "variant": vname,
                            "metric": metric,
                            "series": "pooled",
                            "event_set": event_set,
                            "offset_day": off,
                            "n_events": int(len(native)),
                            "mean_change_native": float(np.mean(native)),
                            "ci_low_native": float(lo_n),
                            "ci_high_native": float(hi_n),
                            "mean_rel_change_pct": mean_rel,
                            "ci_low_pct": float(lo_r) if np.isfinite(lo_r) else np.nan,
                            "ci_high_pct": float(hi_r) if np.isfinite(hi_r) else np.nan,
                            "avg_baseline_days": float(np.mean(base_n)) if base_n else np.nan,
                            "note": note,
                        }
                    )
    ev_df = pd.DataFrame(ev_rows)
    return comp, lags_df, ev_df
# ----------------------------------------------------------------------------- B3 autocorrelation-aware p
STORM_BASE_COLS = [
    "metric", "series", "n_storm_days", "n_quiet_days", "mean_storm", "mean_quiet", "diff", "pct_diff",
    "hedges_g", "perm_p", "ci_low_diff", "ci_high_diff", "ci_low_pct", "ci_high_pct", "bh_q_perm",
]
STORM_OUT_COLS = [
    "variant", "metric", "series", "n_storm_days", "n_quiet_days", "mean_storm", "mean_quiet", "diff", "pct_diff",
    "hedges_g", "perm_p", "ci_low_diff", "ci_high_diff", "ci_low_pct", "ci_high_pct",
    "p_circshift", "p_blockperm", "bh_q_perm", "bh_q_circshift", "bh_q_blockperm", "n_shift_null", "n_blockperm_null",
]


def storm_autocorr_table(
    series_v: dict[str, pd.Series],
    band: pd.Series,
    ref_means: dict,
    variant: str,
    mats: dict,
    base_raw: pd.DataFrame | None = None,
    seed: int = 140,
) -> pd.DataFrame:
    bn = band.to_numpy(dtype=object)
    rows = []
    counter = 0
    for metric in METRICS:
        for sname in BACKENDS + ["pooled"]:
            v = series_v[f"{sname}|{metric}"].to_numpy(dtype=float)
            valid = np.isfinite(v) & pd.notna(bn)
            sv = v[valid & (bn == STORM_BAND)]
            qv = v[valid & (bn == QUIET_BAND)]
            counter += 1
            if len(sv) < 2 or len(qv) < 2:
                continue
            diff = float(np.mean(sv) - np.mean(qv))
            ref = ref_means[(metric, sname)]
            pct = diff / ref * 100 if np.isfinite(ref) and ref != 0 else np.nan
            g = s3.hedges_g(sv, qv)
            mask_sq = valid & np.isin(bn, [STORM_BAND, QUIET_BAND])
            _, p_perm = perm_test_fast(v[mask_sq], bn[mask_sq], rng(seed + counter))
            rng_b = rng(seed + 100 + counter)
            idx_s = rng_b.integers(0, len(sv), (N_BOOT4, len(sv)))
            idx_q = rng_b.integers(0, len(qv), (N_BOOT4, len(qv)))
            draws = sv[idx_s].mean(axis=1) - qv[idx_q].mean(axis=1)
            lo95, hi95 = np.percentile(draws, [2.5, 97.5])
            st = label_null_stats(mats, v)
            p_cs, n_cs = p_from_null(st["cs"], diff)
            p_bp, n_bp = p_from_null(st["bp"], diff)
            rows.append(
                {
                    "variant": variant,
                    "metric": metric,
                    "series": sname,
                    "n_storm_days": int(len(sv)),
                    "n_quiet_days": int(len(qv)),
                    "mean_storm": round(float(np.mean(sv)), 6),
                    "mean_quiet": round(float(np.mean(qv)), 6),
                    "diff": round(diff, 6),
                    "pct_diff": round(pct, 3) if np.isfinite(pct) else None,
                    "hedges_g": None if not np.isfinite(g) else round(g, 4),
                    "perm_p": round(p_perm, 6),
                    "ci_low_diff": round(float(lo95), 6),
                    "ci_high_diff": round(float(hi95), 6),
                    "ci_low_pct": round(float(lo95) / ref * 100, 3) if np.isfinite(ref) else None,
                    "ci_high_pct": round(float(hi95) / ref * 100, 3) if np.isfinite(ref) else None,
                    "p_circshift": round(p_cs, 6),
                    "p_blockperm": round(p_bp, 6),
                    "n_shift_null": int(n_cs),
                    "n_blockperm_null": int(n_bp),
                }
            )
    df = pd.DataFrame(rows)
    if variant == "raw" and base_raw is not None:
        base = base_raw[STORM_BASE_COLS].copy()
        base["variant"] = "raw"
        out = base.merge(df[["metric", "series", "p_circshift", "p_blockperm", "n_shift_null", "n_blockperm_null"]], on=["metric", "series"], how="left")
        out["bh_q_circshift"] = np.round(s3.bh_fdr(out["p_circshift"].to_numpy(dtype=float)), 6)
        out["bh_q_blockperm"] = np.round(s3.bh_fdr(out["p_blockperm"].to_numpy(dtype=float)), 6)
        return out[STORM_OUT_COLS]
    df["bh_q_perm"] = np.round(s3.bh_fdr(df["perm_p"].to_numpy(dtype=float)), 6)
    df["bh_q_circshift"] = np.round(s3.bh_fdr(df["p_circshift"].to_numpy(dtype=float)), 6)
    df["bh_q_blockperm"] = np.round(s3.bh_fdr(df["p_blockperm"].to_numpy(dtype=float)), 6)
    return df[STORM_OUT_COLS]


def lag_circshift_table(
    series_v: dict[str, pd.Series],
    kp: pd.Series,
    variant: str,
    base_lag: pd.DataFrame | None = None,
    boot_idx_lag: np.ndarray | None = None,
) -> pd.DataFrame:
    kp_arr = kp.to_numpy(dtype=float)
    shift_idx = (np.arange(N)[None, :] - np.arange(1, N)[:, None]) % N
    K_shift = kp_arr[shift_idx]
    rows = []
    for lag in LAGS:
        X = lagged_kp(kp_arr, lag)
        Xs = lag_matrix_rows(K_shift, lag)
        Xb = X[boot_idx_lag] if (variant != "raw" and boot_idx_lag is not None) else None
        for metric in ["T1", "T2", "Readout"]:
            for sname in BACKENDS + ["pooled"]:
                y = series_v[f"{sname}|{metric}"].to_numpy(dtype=float)
                r, p, n = s3.pearson_test(X, y)
                rs = corr_rows(Xs, np.broadcast_to(y, Xs.shape))
                p_cs, n_cs = p_from_null(rs, r)
                if variant == "raw" and base_lag is not None:
                    b = base_lag[(base_lag["metric"] == metric) & (base_lag["series"] == sname) & (base_lag["lag_days"] == lag)].iloc[0]
                    lo, hi = float(b["pearson_ci_low"]), float(b["pearson_ci_high"])
                    rows.append(
                        {
                            "variant": "raw",
                            "metric": metric,
                            "series": sname,
                            "lag_days": lag,
                            "n_pairs": int(b["n_pairs"]),
                            "pearson_r": float(b["pearson_r"]),
                            "pearson_ci_low": lo,
                            "pearson_ci_high": hi,
                            "pearson_p": float(b["pearson_p"]),
                            "bh_q_pearson": float(b["bh_q_pearson"]),
                            "p_circshift": p_cs,
                            "n_shift_null": int(n_cs),
                            "n_pairs_calc": n,
                        }
                    )
                else:
                    yb = y[boot_idx_lag]
                    rb = corr_rows(Xb, yb)
                    rb = rb[np.isfinite(rb)]
                    lo, hi = np.percentile(rb, [2.5, 97.5]) if rb.size else (np.nan, np.nan)
                    rows.append(
                        {
                            "variant": variant,
                            "metric": metric,
                            "series": sname,
                            "lag_days": lag,
                            "n_pairs": int(n),
                            "pearson_r": r,
                            "pearson_ci_low": float(lo),
                            "pearson_ci_high": float(hi),
                            "pearson_p": p,
                            "bh_q_pearson": np.nan,
                            "p_circshift": p_cs,
                            "n_shift_null": int(n_cs),
                            "n_pairs_calc": int(n),
                        }
                    )
    df = pd.DataFrame(rows)
    df["q_circshift_72"] = np.round(s3.bh_fdr(df["p_circshift"].to_numpy(dtype=float)), 6)
    if variant != "raw":
        for metric in df["metric"].unique():
            m = df["metric"] == metric
            df.loc[m, "bh_q_pearson"] = np.round(s3.bh_fdr(df.loc[m, "pearson_p"].to_numpy(dtype=float)), 6)
    cols = ["variant", "metric", "series", "lag_days", "n_pairs", "pearson_r", "pearson_ci_low", "pearson_ci_high", "pearson_p", "bh_q_pearson", "p_circshift", "q_circshift_72", "n_shift_null"]
    return df[cols]


# ----------------------------------------------------------------------------- B4 placebo max
def placebo_distribution(series_v: dict[str, pd.Series], kp: pd.Series, variant: str) -> tuple[pd.DataFrame, dict]:
    kp_arr = kp.to_numpy(dtype=float)
    shifts = np.arange(14, N - 13)  # 14..224 inclusive -> 211 shifts, circular |s| >= 14
    ns = len(shifts)
    K_c = np.stack([np.roll(kp_arr, s) for s in shifts])
    K_nw = np.full((ns, N), np.nan)
    for j, s in enumerate(shifts):
        K_nw[j, s:] = kp_arr[: N - s]
    T72 = np.full(ns, -np.inf)
    Tnw = np.full(ns, -np.inf)
    Tp1 = np.full(ns, -np.inf)
    p1_lag7 = np.full(ns, np.nan)
    p1_lag7_nw = np.full(ns, np.nan)
    p1_lag0 = np.full(ns, np.nan)
    p1_lag0_nw = np.full(ns, np.nan)
    for lag in LAGS:
        Xc = lag_matrix_rows(K_c, lag)
        Xn = lag_matrix_rows(K_nw, lag)
        for metric in ["T1", "T2", "Readout"]:
            for sname in BACKENDS + ["pooled"]:
                y = series_v[f"{sname}|{metric}"].to_numpy(dtype=float)
                rc = corr_rows(Xc, np.broadcast_to(y, Xc.shape))
                rn = corr_rows(Xn, np.broadcast_to(y, Xn.shape))
                T72 = np.fmax(T72, np.where(np.isfinite(rc), np.abs(rc), -np.inf))
                Tnw = np.fmax(Tnw, np.where(np.isfinite(rn), np.abs(rn), -np.inf))
                if metric == "T1" and sname == "pooled":
                    Tp1 = np.fmax(Tp1, np.where(np.isfinite(rc), np.abs(rc), -np.inf))
                    if lag == 0:
                        p1_lag0 = np.where(np.isfinite(rc), rc, np.nan)
                        p1_lag0_nw = np.where(np.isfinite(rn), rn, np.nan)
                    if lag == 7:
                        p1_lag7 = np.where(np.isfinite(rc), rc, np.nan)
                        p1_lag7_nw = np.where(np.isfinite(rn), rn, np.nan)
    T72[~np.isfinite(T72)] = np.nan
    Tnw[~np.isfinite(Tnw)] = np.nan
    Tp1[~np.isfinite(Tp1)] = np.nan

    ldf = quick_lag_df(series_v, kp)
    top = ldf.loc[ldf["pearson_r"].abs().idxmax()]
    T_obs = float(abs(top["pearson_r"]))
    lp = ldf[(ldf["metric"] == "T1") & (ldf["series"] == "pooled")]
    obs_p1 = float(lp["pearson_r"].abs().max())

    def pmax(T: np.ndarray, obs: float) -> tuple[float, int, int]:
        t = T[np.isfinite(T)]
        if t.size == 0:
            return np.nan, 0, 0
        ge = int(np.sum(t >= obs - 1e-12))
        return (ge + 1) / (t.size + 1), ge, int(t.size)

    p72, ge72, n72 = pmax(T72, T_obs)
    p1, ge1, n1 = pmax(Tp1, obs_p1)
    pnw, genw, nnw = pmax(Tnw, T_obs)

    def at(s: int) -> tuple[float, float, float, float, float, float, float]:
        j = int(np.where(shifts == s)[0][0])
        return (
            float(T72[j]) if np.isfinite(T72[j]) else np.nan,
            float(Tp1[j]) if np.isfinite(Tp1[j]) else np.nan,
            float(p1_lag7[j]) if np.isfinite(p1_lag7[j]) else np.nan,
            float(Tnw[j]) if np.isfinite(Tnw[j]) else np.nan,
            float(p1_lag7_nw[j]) if np.isfinite(p1_lag7_nw[j]) else np.nan,
            float(p1_lag0[j]) if np.isfinite(p1_lag0[j]) else np.nan,
            float(p1_lag0_nw[j]) if np.isfinite(p1_lag0_nw[j]) else np.nan,
        )

    t30 = at(30)
    t60 = at(60)
    dist = pd.DataFrame(
        {
            "variant": variant,
            "shift_s": shifts,
            "max_abs_r_72": T72,
            "pooled_t1_max_abs_r": Tp1,
            "pooled_t1_lag7_r": p1_lag7,
            "max_abs_r_72_nonwrap": Tnw,
            "pooled_t1_lag7_r_nonwrap": p1_lag7_nw,
            "pooled_t1_lag0_r": p1_lag0,
            "pooled_t1_lag0_r_nonwrap": p1_lag0_nw,
        }
    )
    summary = {
        "variant": variant,
        "T_obs_72": T_obs,
        "observed_cell": f"{top['metric']} {top['series']} lag {int(top['lag_days'])}",
        "n_shifts": n72,
        "n_ge": ge72,
        "p_max_72": p72,
        "T_obs_pooled_t1": obs_p1,
        "n_ge_pooled_t1": ge1,
        "p_max_pooled_t1": p1,
        "T_obs_72_nonwrap": T_obs,
        "n_shifts_nonwrap": nnw,
        "n_ge_nonwrap": genw,
        "p_max_nonwrap_72": pnw,
        "T_shift30_72": t30[0],
        "T_shift30_pooled_t1": t30[1],
        "pooled_t1_lag7_r_shift30": t30[2],
        "T_shift30_nonwrap_72": t30[3],
        "pooled_t1_lag7_r_shift30_nonwrap": t30[4],
        "pooled_t1_lag0_r_shift30": t30[5],
        "pooled_t1_lag0_r_shift30_nonwrap": t30[6],
        "T_shift60_72": t60[0],
        "T_shift60_pooled_t1": t60[1],
        "pooled_t1_lag7_r_shift60": t60[2],
        "T_shift60_nonwrap_72": t60[3],
        "pooled_t1_lag7_r_shift60_nonwrap": t60[4],
        "pooled_t1_lag0_r_shift60": t60[5],
        "pooled_t1_lag0_r_shift60_nonwrap": t60[6],
        "q50_T72": float(np.nanpercentile(T72, 50)),
        "q90_T72": float(np.nanpercentile(T72, 90)),
        "q95_T72": float(np.nanpercentile(T72, 95)),
    }
    return dist, summary


def fig_placebo(dist_map: dict[str, pd.DataFrame], summary_map: dict[str, dict]) -> None:
    variants = [v for v in PIPELINE_VARIANTS if v in dist_map]
    if not variants:
        return
    fig, axes = plt.subplots(1, len(variants), figsize=(7.2, 2.5), sharey=True)
    axes = np.atleast_1d(axes)
    for ax, v in zip(axes, variants):
        d = dist_map[v]
        s = summary_map[v]
        circ = d["max_abs_r_72"].dropna().to_numpy()
        nw = d["max_abs_r_72_nonwrap"].dropna().to_numpy()
        ax.hist(circ, bins=30, color="0.65", edgecolor="white", linewidth=0.3, label="circular shifts")
        if len(nw):
            ax.hist(nw, bins=30, histtype="step", color="0.15", linewidth=0.9, label="non-wrapping")
        ax.axvline(s["T_obs_72"], color="black", lw=1.2, label=f"observed {s['T_obs_72']:.3f}")
        ax.axvline(s["T_shift30_72"], color="#0072B2", ls="--", lw=1.0, label=f"+30 d {s['T_shift30_72']:.3f}")
        ax.axvline(s["T_shift60_72"], color="#009E73", ls=":", lw=1.0, label=f"+60 d {s['T_shift60_72']:.3f}")
        ax.set_title(f"{v}: p$_{{max}}$={s['p_max_72']:.3f}")
        ax.set_xlabel("max |r| across 72 cells")
    axes[0].set_ylabel("circular shifts")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 1.07), fontsize=6.2)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    s3.save_fig(fig, "step4_placebo_max_distribution")


# ----------------------------------------------------------------------------- B6 effect bounds
def effect_bounds(
    series_v: dict[str, pd.Series],
    band: pd.Series,
    ref_means: dict,
    variant: str,
    base_storm: pd.DataFrame | None,
    base_lag: pd.DataFrame | None,
    boot_idx_b6: np.ndarray,
    Xb_b6: dict[int, np.ndarray],
    kp: pd.Series,
) -> pd.DataFrame:
    bn = band.to_numpy(dtype=object)
    kp_arr = kp.to_numpy(dtype=float)
    rows = []
    counter = 0
    for metric in METRICS:
        for sname in BACKENDS + ["pooled"]:
            v = series_v[f"{sname}|{metric}"].to_numpy(dtype=float)
            valid = np.isfinite(v) & pd.notna(bn)
            sv = v[valid & (bn == STORM_BAND)]
            qv = v[valid & (bn == QUIET_BAND)]
            counter += 1
            if len(sv) < 2 or len(qv) < 2:
                continue
            ref = ref_means[(metric, sname)]
            rng_b = rng(160 + counter)
            idx_s = rng_b.integers(0, len(sv), (N_BOOT4, len(sv)))
            idx_q = rng_b.integers(0, len(qv), (N_BOOT4, len(qv)))
            draws_pct = (sv[idx_s].mean(axis=1) - qv[idx_q].mean(axis=1)) / ref * 100
            lo90, hi90 = np.percentile(draws_pct, [5, 95])
            if variant == "raw" and base_storm is not None:
                b = base_storm[(base_storm["metric"] == metric) & (base_storm["series"] == sname)].iloc[0]
                eff = float(b["pct_diff"]); lo95 = float(b["ci_low_pct"]); hi95 = float(b["ci_high_pct"])
                n_s = int(b["n_storm_days"]); n_q = int(b["n_quiet_days"])
                note = "95% CI from step3 stratified day bootstrap; 90% CI from 5000 step4 draws"
            else:
                eff = float((np.mean(sv) - np.mean(qv)) / ref * 100)
                lo95, hi95 = np.percentile(draws_pct, [2.5, 97.5])
                n_s, n_q = int(len(sv)), int(len(qv))
                note = "5000 stratified day-bootstrap draws"
            se = (hi95 - lo95) / (2 * Z975)
            mde = MDE_FACTOR * se
            m1, m2 = 5.0, 10.0
            rows.append(
                {
                    "variant": variant,
                    "family": "storm",
                    "metric": metric,
                    "series": sname,
                    "lag_days": np.nan,
                    "effect": eff,
                    "ci95_low": lo95,
                    "ci95_high": hi95,
                    "ci90_low": float(lo90),
                    "ci90_high": float(hi90),
                    "se": se,
                    "mde": mde,
                    "margin1": m1,
                    "margin2": m2,
                    "equiv_margin1": bool(lo90 > -m1 and hi90 < m1),
                    "equiv_margin2": bool(lo90 > -m2 and hi90 < m2),
                    "n_a": n_s,
                    "n_b": n_q,
                    "note": note + f"; margin1={m1:g}%, margin2={m2:g}% of quiet mean",
                }
            )

    # lag correlations
    cells = [(m, s) for m in ["T1", "T2", "Readout"] for s in BACKENDS + ["pooled"]]
    yb_cache = {}
    for metric, sname in cells:
        y = series_v[f"{sname}|{metric}"].to_numpy(dtype=float)
        yb = y[boot_idx_b6]
        yb_cache[(metric, sname)] = yb
        for lag in LAGS:
            r, p, n = s3.pearson_test(lagged_kp(kp_arr, lag), y)
            rb = corr_rows(Xb_b6[lag], yb)
            rb = rb[np.isfinite(rb)]
            if rb.size == 0:
                continue
            if variant == "raw" and base_lag is not None:
                b = base_lag[(base_lag["metric"] == metric) & (base_lag["series"] == sname) & (base_lag["lag_days"] == lag)].iloc[0]
                eff = float(b["pearson_r"]); lo95 = float(b["pearson_ci_low"]); hi95 = float(b["pearson_ci_high"]); n_pairs = int(b["n_pairs"])
                note = "95% CI from step3 block bootstrap; 90% CI from 5000 step4 draws"
            else:
                eff = float(r); lo95, hi95 = np.percentile(rb, [2.5, 97.5]); n_pairs = int(n)
                note = "5000 circular block bootstrap (b=7) draws"
            lo90, hi90 = np.percentile(rb, [5, 95])
            se = (hi95 - lo95) / (2 * Z975) if (np.isfinite(lo95) and np.isfinite(hi95)) else np.nan
            mde = MDE_FACTOR * se
            rows.append(
                {
                    "variant": variant,
                    "family": "lag",
                    "metric": metric,
                    "series": sname,
                    "lag_days": lag,
                    "effect": eff,
                    "ci95_low": lo95,
                    "ci95_high": hi95,
                    "ci90_low": float(lo90),
                    "ci90_high": float(hi90),
                    "se": se,
                    "mde": mde,
                    "margin1": 0.2,
                    "margin2": np.nan,
                    "equiv_margin1": bool(lo90 > -0.2 and hi90 < 0.2),
                    "equiv_margin2": np.nan,
                    "n_a": n_pairs,
                    "n_b": np.nan,
                    "note": note + "; margin1=|r|<0.2",
                }
            )
    return pd.DataFrame(rows)
# ----------------------------------------------------------------------------- B7 independent baseline
def independent_event_baseline(
    series_v: dict[str, pd.Series],
    env: pd.DataFrame,
    band: pd.Series,
    variant: str,
    dip_window: tuple[pd.Timestamp, pd.Timestamp] | None = None,
    seed: int = 200,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    storm_days, onsets = s3.storm_clusters(env)
    storm_set = set(storm_days)
    offsets = list(range(-7, 8))
    ws = we = None
    if dip_window is not None:
        ws, we = dip_window
    rows = []
    meta = []
    counter = 0
    for metric in ["T1", "T2"]:
        for sname in BACKENDS + ["pooled"]:
            y = series_v[f"{sname}|{metric}"]
            per_off = {off: [] for off in offsets}
            valid_onsets = []
            base_days_n = []
            n_overlap_dip = 0
            for e in onsets:
                base_vals = []
                overlap_dip = False
                for off in range(-21, -7):  # -21..-8 relative to onset
                    dt = e + pd.Timedelta(days=off)
                    if dt not in y.index:
                        continue
                    if dt in storm_set:
                        continue
                    if band.get(dt, np.nan) not in (QUIET_BAND, "unsettled"):
                        continue
                    val = y.get(dt, np.nan)
                    if pd.notna(val):
                        base_vals.append(float(val))
                        if ws is not None and ws <= dt <= we:
                            overlap_dip = True
                if len(base_vals) < 3:
                    continue
                baseline = float(np.mean(base_vals))
                if baseline == 0 or not np.isfinite(baseline):
                    continue
                valid_onsets.append(e)
                base_days_n.append(len(base_vals))
                n_overlap_dip += int(overlap_dip)
                for off in offsets:
                    dt = e + pd.Timedelta(days=off)
                    val = y.get(dt, np.nan) if dt in y.index else np.nan
                    if pd.notna(val):
                        per_off[off].append((float(val) / baseline - 1) * 100)
            meta.append(
                {
                    "variant": variant,
                    "metric": metric,
                    "series": sname,
                    "n_onsets_total": int(len(onsets)),
                    "n_valid_clusters": int(len(valid_onsets)),
                    "n_baseline_overlap_dip": int(n_overlap_dip),
                    "avg_baseline_days": round(float(np.mean(base_days_n)), 2) if base_days_n else np.nan,
                    "valid_onset_dates": ";".join(e.strftime("%Y-%m-%d") for e in valid_onsets),
                }
            )
            for off in offsets:
                vals = np.array(per_off[off], dtype=float)
                counter += 1
                if vals.size == 0:
                    rows.append({"variant": variant, "metric": metric, "series": sname, "event_set": "cluster_onset_independent_baseline", "offset_day": off, "n_events": 0, "mean_rel_change_pct": np.nan, "ci_low_pct": np.nan, "ci_high_pct": np.nan, "avg_baseline_days": np.nan})
                    continue
                idxb = rng(seed + counter).integers(0, vals.size, (N_BOOT_CMP, vals.size))
                m = vals[idxb].mean(axis=1)
                lo, hi = np.percentile(m, [2.5, 97.5])
                rows.append(
                    {
                        "variant": variant,
                        "metric": metric,
                        "series": sname,
                        "event_set": "cluster_onset_independent_baseline",
                        "offset_day": off,
                        "n_events": int(vals.size),
                        "mean_rel_change_pct": round(float(np.mean(vals)), 3),
                        "ci_low_pct": round(float(lo), 3),
                        "ci_high_pct": round(float(hi), 3),
                        "avg_baseline_days": round(float(np.mean(base_days_n)), 2),
                    }
                )
    return pd.DataFrame(rows), pd.DataFrame(meta)


def fig_independent_baseline(ev_ind: pd.DataFrame, meta: pd.DataFrame, primary_ev: pd.DataFrame | None) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9))
    for ax, metric in zip(axes, ["T1", "T2"]):
        ind = ev_ind[(ev_ind["variant"] == "raw") & (ev_ind["metric"] == metric) & (ev_ind["series"] == "pooled")].sort_values("offset_day")
        if primary_ev is not None:
            prim = primary_ev[(primary_ev["metric"] == metric) & (primary_ev["series"] == "pooled") & (primary_ev["event_set"] == "cluster_onset")].sort_values("offset_day")
            if len(prim):
                ax.plot(prim["offset_day"], prim["mean_rel_change_pct"], color="0.45", lw=1.0, ls="--", label="primary baseline (-7..-1 d)")
        ax.fill_between(ind["offset_day"], ind["ci_low_pct"], ind["ci_high_pct"], color="#0072B2", alpha=0.18, lw=0)
        ax.plot(ind["offset_day"], ind["mean_rel_change_pct"], color="#0072B2", lw=1.5, marker="o", ms=2.5, label="independent baseline (-21..-8 d)")
        ax.axhline(0, color="0.3", lw=0.7)
        ax.axvline(0, color="0.3", lw=0.7, ls="--")
        mm = meta[(meta["variant"] == "raw") & (meta["metric"] == metric) & (meta["series"] == "pooled")]
        ncl = int(mm["n_valid_clusters"].iloc[0]) if len(mm) else 0
        ax.set_title(f"{metric} (valid clusters: {ncl})")
        ax.set_xlabel("Days relative to storm onset")
        ax.set_xticks(range(-7, 8, 2))
    axes[0].set_ylabel("Change vs independent baseline (%)")
    axes[0].legend(loc="upper left", fontsize=6)
    fig.tight_layout(w_pad=0.8)
    s3.save_fig(fig, "step4_event_independent_baseline")


# ----------------------------------------------------------------------------- B8 block length
def pw_optimal_length(x: np.ndarray) -> dict:
    """Politis-White (2004) automatic block length, corrected per Patton, Politis & White (2009).

    Translation of the reference R code b.star() (flat-top lag window, mhat rule,
    SB and CB formulas).
    """
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    out = {"n": int(n), "b_sb": 1.0, "b_cb": 1.0, "b_sb_int": 1, "b_cb_int": 1, "mhat": 1, "M": 1, "Kn": 5, "mmax": 0, "Bmax": 0}
    if n < 10:
        return out
    xc = x - x.mean()
    denom = float(np.sum(xc * xc))
    if denom <= 0:
        return out
    Kn = max(5, int(np.ceil(np.log10(n))))
    mmax = int(np.ceil(np.sqrt(n))) + Kn
    Bmax = int(np.ceil(min(3 * np.sqrt(n), n / 3)))
    acf = np.array([np.sum(xc[: n - k] * xc[k:]) / denom for k in range(1, mmax + 1)])
    crit = stats.norm.ppf(0.975) * np.sqrt(np.log10(n) / n)
    insig = np.abs(acf) < crit
    num_insig = np.array([insig[j : j + Kn].sum() for j in range(0, mmax - Kn + 1)])
    if np.any(num_insig == Kn):
        mhat = int(np.argmax(num_insig == Kn)) + 1
    else:
        sig = np.where(~insig)[0] + 1
        if len(sig) == 0:
            mhat = 1
        elif len(sig) == 1:
            mhat = int(sig[0])
        else:
            mhat = int(sig.max())
    M = min(2 * mhat, mmax)
    kk = np.arange(-M, M + 1)
    abskk = np.abs(kk).astype(float)
    gamma = np.array([np.sum(xc[: n - k] * xc[k:]) / n for k in abskk.astype(int)])
    s = abskk / M
    lam = (s < 0.5).astype(float) + 2 * (1 - s) * ((s >= 0.5) & (s <= 1))
    w = lam * gamma
    G = float(np.sum(lam * abskk * gamma))
    sumw = float(np.sum(w))
    DCB = (4.0 / 3.0) * sumw**2
    DSB = 2.0 * sumw**2
    if G <= 0 or DCB <= 0 or DSB <= 0:
        b_sb = b_cb = 1.0
    else:
        b_sb = ((2 * G * G) / DSB) ** (1.0 / 3.0) * n ** (1.0 / 3.0)
        b_cb = ((2 * G * G) / DCB) ** (1.0 / 3.0) * n ** (1.0 / 3.0)
    b_sb = float(min(b_sb, Bmax))
    b_cb = float(min(b_cb, Bmax))
    out.update(
        {
            "b_sb": b_sb,
            "b_cb": b_cb,
            "b_sb_int": int(max(1, round(b_sb))),
            "b_cb_int": int(max(1, round(b_cb))),
            "mhat": int(mhat),
            "M": int(M),
            "Kn": int(Kn),
            "mmax": int(mmax),
            "Bmax": int(Bmax),
        }
    )
    return out


def block_length_sensitivity(series_v: dict[str, pd.Series], band: pd.Series, variant: str, kp: pd.Series, base_tables: dict, ref_mean: float) -> pd.DataFrame:
    bn = band.to_numpy(dtype=object)
    bcodes = np.full(N, -1, dtype=np.int8)
    bcodes[bn == STORM_BAND] = 1
    bcodes[bn == QUIET_BAND] = 0
    kp_arr = kp.to_numpy(dtype=float)
    y_pool = series_v["pooled|T1"].to_numpy(dtype=float)
    x_lag7 = lagged_kp(kp_arr, 7)
    grid_x = np.arange(N, dtype=float)
    svq, lagt, desc = base_tables["svq"], base_tables["lag"], base_tables["desc"]
    valid_all = np.isfinite(y_pool)
    obs_pct = float((y_pool[valid_all & (bcodes == 1)].mean() - y_pool[valid_all & (bcodes == 0)].mean()) / ref_mean * 100)
    obs_r = float(s3.pearson_test(x_lag7, y_pool)[0])
    obs_slopes = {b: float(slope_rows(grid_x, series_v[f"{b}|T1"].to_numpy(dtype=float)) * 30) for b in BACKENDS}
    pw_pool = pw_optimal_length(y_pool)
    pw_back = {b: pw_optimal_length(series_v[f"{b}|T1"].to_numpy(dtype=float)) for b in BACKENDS}
    rows = []

    def add(stat: str, method: str, blen, est: float, lo: float, hi: float, note: str = "") -> None:
        rows.append({"variant": variant, "statistic": stat, "method": method, "block_length": blen, "estimate": est, "ci_low": lo, "ci_high": hi, "ci_level": 95, "note": note})

    def eval_idx(idx: np.ndarray, method: str, stat_keys: list[str], blen, note: str) -> None:
        if "storm_contrast_pooled_T1" in stat_keys:
            yy = y_pool[idx]
            cc = bcodes[idx]
            fin = np.isfinite(yy)
            sm = fin & (cc == 1)
            qm = fin & (cc == 0)
            nsv = sm.sum(axis=1)
            nqv = qm.sum(axis=1)
            ms = np.where(sm, yy, 0.0).sum(axis=1) / np.maximum(nsv, 1)
            mq = np.where(qm, yy, 0.0).sum(axis=1) / np.maximum(nqv, 1)
            ok = (nsv > 0) & (nqv > 0) & np.isfinite(ms) & np.isfinite(mq) & (mq != 0)
            pct = (ms - mq) / ref_mean * 100
            if ok.sum() > 10:
                lo, hi = np.percentile(pct[ok], [2.5, 97.5])
            else:
                lo, hi = np.nan, np.nan
            add("storm_contrast_pooled_T1", method, blen, obs_pct, float(lo), float(hi), note)
        if "lag7_pooled_T1" in stat_keys:
            rb = corr_rows(x_lag7[idx], y_pool[idx])
            rb = rb[np.isfinite(rb)]
            lo, hi = np.percentile(rb, [2.5, 97.5]) if rb.size > 10 else (np.nan, np.nan)
            add("lag7_pooled_T1", method, blen, obs_r, float(lo), float(hi), note)
        for b in BACKENDS:
            key = f"trend_per_30d_T1_{b}"
            if key not in stat_keys:
                continue
            yb = series_v[f"{b}|T1"].to_numpy(dtype=float)
            sl = slope_rows(grid_x[idx], yb[idx]) * 30
            sl = sl[np.isfinite(sl)]
            lo, hi = np.percentile(sl, [2.5, 97.5]) if sl.size > 10 else (np.nan, np.nan)
            add(key, method, blen, obs_slopes[b], float(lo), float(hi), note)

    all_stats = ["storm_contrast_pooled_T1", "lag7_pooled_T1"] + [f"trend_per_30d_T1_{b}" for b in BACKENDS]
    if variant == "raw":
        b0 = svq[(svq["metric"] == "T1") & (svq["series"] == "pooled")].iloc[0]
        add("storm_contrast_pooled_T1", "primary_step3_stratified_day_bootstrap", 0, float(b0["pct_diff"]), float(b0["ci_low_pct"]), float(b0["ci_high_pct"]), "step3 table_storm_vs_quiet (stratified day bootstrap, 2000 reps; not a block bootstrap)")
        bl = lagt[(lagt["metric"] == "T1") & (lagt["series"] == "pooled") & (lagt["lag_days"] == 7)].iloc[0]
        add("lag7_pooled_T1", "primary_step3_block_b7", s3.BLOCK, float(bl["pearson_r"]), float(bl["pearson_ci_low"]), float(bl["pearson_ci_high"]), "step3 table_lag_correlations (circular moving-block b=7, 2000 reps)")
        for b in BACKENDS:
            add(f"trend_per_30d_T1_{b}", "primary_step3_block_b7", s3.BLOCK, float(desc.loc[b, "t1_trend_per_30d"]), float(desc.loc[b, "t1_trend_ci_low"]), float(desc.loc[b, "t1_trend_ci_high"]), "step3 table_descriptives (circular moving-block b=7, 2000 reps)")
    for b_len in [3, 7, 14]:
        idx = s3.moving_block_indices(N, b_len, N_BOOT4, rng(300 + b_len))
        eval_idx(idx, "circular_block", all_stats, b_len, f"circular moving-block bootstrap, b={b_len} d, {N_BOOT4} reps")
    idx_st = stationary_indices(N, 7, N_BOOT4, rng(320))
    eval_idx(idx_st, "stationary_b7", all_stats, 7, f"stationary bootstrap, expected block 7 d, {N_BOOT4} reps")
    pw_note = f"Politis-White (2004, corrected 2009) CB auto length on pooled T1: b={pw_pool['b_cb_int']} d ({pw_pool['b_cb']:.2f}); SB length {pw_pool['b_sb']:.2f}, mhat={pw_pool['mhat']}, M={pw_pool['M']}, n={pw_pool['n']}"
    idx_pw = s3.moving_block_indices(N, pw_pool["b_cb_int"], N_BOOT4, rng(330))
    eval_idx(idx_pw, "politis_white_auto", ["storm_contrast_pooled_T1", "lag7_pooled_T1"], pw_pool["b_cb_int"], pw_note)
    for i, b in enumerate(BACKENDS):
        pb = pw_back[b]
        idx_b = s3.moving_block_indices(N, pb["b_cb_int"], N_BOOT4, rng(340 + i))
        note_b = f"Politis-White CB auto on {b} T1: b={pb['b_cb_int']} d ({pb['b_cb']:.2f}); SB {pb['b_sb']:.2f}, mhat={pb['mhat']}, M={pb['M']}, n={pb['n']}"
        eval_idx(idx_b, "politis_white_auto", [f"trend_per_30d_T1_{b}"], pb["b_cb_int"], note_b)
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- C5 Health Index sensitivity
def health_index_sensitivity(d: dict) -> pd.DataFrame:
    q03 = d["q03_summary"].set_index("backend_id")
    backends = list(q03.index)
    t1 = q03["avg_t1_us"].to_numpy(dtype=float)
    t2 = q03["avg_t2_us"].to_numpy(dtype=float)
    ro = q03["avg_readout_error"].to_numpy(dtype=float)
    t1i = t1 / t1.max()
    t2i = t2 / t2.max()
    roi = ro.min() / ro

    def z(x: np.ndarray) -> np.ndarray:
        sd = float(np.std(x, ddof=0))
        return (x - np.mean(x)) / sd if sd > 0 else np.zeros_like(x)

    z1, z2, zr = z(t1), z(t2), -z(ro)
    schemes = [
        ("baseline_0.4_0.3_0.3", "ratio_index", 0.4, 0.3, 0.3),
        ("equal_0.333_0.333_0.333", "ratio_index", 1 / 3, 1 / 3, 1 / 3),
        ("t1_heavy_0.6_0.2_0.2", "ratio_index", 0.6, 0.2, 0.2),
        ("readout_heavy_0.2_0.2_0.6", "ratio_index", 0.2, 0.2, 0.6),
        ("zscore_baseline_0.4_0.3_0.3", "zscore_rescaled", 0.4, 0.3, 0.3),
        ("zscore_equal_0.333_0.333_0.333", "zscore_rescaled", 1 / 3, 1 / 3, 1 / 3),
    ]
    rows = []
    for name, norm, w1, w2, w3 in schemes:
        if norm == "ratio_index":
            comp = 100 * (w1 * t1i + w2 * t2i + w3 * roi)
            raw_comp = comp / 100.0
            c1, c2, c3 = t1i, t2i, roi
        else:
            raw_comp = w1 * z1 + w2 * z2 + w3 * zr
            mn, mx = float(raw_comp.min()), float(raw_comp.max())
            comp = 100 * (raw_comp - mn) / (mx - mn) if mx > mn else np.full_like(raw_comp, 50.0)
            c1, c2, c3 = z1, z2, zr
        ranks = pd.Series(-comp).rank(method="min").astype(int).to_numpy()
        for i, b in enumerate(backends):
            rows.append(
                {
                    "scheme": name,
                    "normalisation": norm,
                    "w_t1": round(float(w1), 4),
                    "w_t2": round(float(w2), 4),
                    "w_readout": round(float(w3), 4),
                    "backend_id": b,
                    "t1_component": float(c1[i]),
                    "t2_component": float(c2[i]),
                    "readout_component": float(c3[i]),
                    "composite_raw": float(raw_comp[i]),
                    "health_index": float(comp[i]),
                    "rank": int(ranks[i]),
                }
            )
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- summary / log
def md_table(df: pd.DataFrame) -> str:
    return s3.md_table(df)


def fmt_table(df: pd.DataFrame, cols: list[str], index: bool = False) -> str:
    sub = df[cols].copy()
    return md_table(sub)


def write_summary(results: dict, elapsed: float, args) -> None:
    lines = [
        "# Step 4 analysis summary (auto-generated)",
        "",
        f"Generated: {pd.Timestamp.now():%Y-%m-%d %H:%M} | seed {SEED} | bootstrap {N_BOOT4} | permutations {N_PERM} | variants run: {', '.join(results['requested'])}",
        f"Runtime: {elapsed:.1f} s",
        "",
        "## B1. May dip: window detection and diagnostics",
        "",
        "Grid search over candidate windows (start 2026-04-25..2026-05-20, length 7..25 d, negative shift only) minimising RSS of y ~ 1 + t + 1[window] on pooled T1/T2 and each backend. Canonical window = pooled T1 result.",
        "",
        md_table(results["dip_search"]),
        "",
        "Diagnostics in the canonical window (pre28 = 28 days before window; post28 = 28 days after):",
        "",
        md_table(
            results["dip_diag"][
                [
                    "backend_id", "t1_pre28_mean", "t1_window_mean", "t1_window_change_pct",
                    "t2_window_change_pct", "readout_window_change_pct",
                    "n_days_with_data", "qubit_count_min", "qubit_count_max",
                    "calibration_count_min", "calibration_count_max",
                    "storm_days_in_window", "quiet_days_in_window",
                ]
            ]
        ),
        "",
        "### Variant comparison (trends T1 rows + storm/lag/max|r| for all variants)",
        "",
        md_table(
            results["variant_comparison"]
            .query("analysis != 'trend_per_30d' or metric == 'T1'")
            [["variant", "analysis", "metric", "series", "estimate", "ci_low", "ci_high", "p", "unit", "note"]]
            .round(4)
        ),
        "",
        "## B2. Pooled demeaned / z-score / backend fixed effects",
        "",
        md_table(
            results["demeaned_comparison"]
            .query("section in ['storm_pooled', 'backend_fe']")
            [["section", "variant", "metric", "value", "value_pct_of_raw_quiet_mean", "ci_low", "ci_high", "p", "unit", "note"]]
            .round(4)
        ),
        "",
        "Reporting composition (days by number of backends reporting):",
        "",
        md_table(results["reporting_counts"].pivot(index="band", columns="n_backends_reporting", values="n_days").reset_index()),
        "",
        "Lag-7 pooled T1 by variant:",
        "",
        md_table(results["demeaned_comparison"].query("section == 'lag7_pooled_T1'")[["variant", "value", "p", "note"]].round(4)),
        "",
        "## B3. Autocorrelation-aware p-values (storm contrasts, 16 tests)",
        "",
    ]
    st = results["storm_autocorr"]
    for v in results["requested"]:
        sub = st[st["variant"] == v]
        lines.append(
            f"- {v}: BH q<0.05 counts: perm {int((sub['bh_q_perm'] < 0.05).sum())}, circshift {int((sub['bh_q_circshift'] < 0.05).sum())}, block-perm {int((sub['bh_q_blockperm'] < 0.05).sum())}; "
            f"min p_perm={sub['perm_p'].min():.4f}, min p_circshift={sub['p_circshift'].min():.4f}, min p_blockperm={sub['p_blockperm'].min():.4f}."
        )
    if "raw" in results["requested"]:
        raw_st = st[st["variant"] == "raw"]
        lines += [
            "",
            "Raw-variant full 16-test storm family:",
            "",
            md_table(raw_st[["metric", "series", "pct_diff", "ci_low_pct", "ci_high_pct", "perm_p", "p_circshift", "p_blockperm", "bh_q_perm", "bh_q_circshift", "bh_q_blockperm"]].round(4)),
            "",
            "Pairs with nominal p<0.05 in any family (raw):",
            "",
        ]
        nom = raw_st[(raw_st["perm_p"] < 0.05) | (raw_st["p_circshift"] < 0.05) | (raw_st["p_blockperm"] < 0.05)]
        lines.append(md_table(nom[["metric", "series", "pct_diff", "perm_p", "p_circshift", "p_blockperm", "bh_q_perm", "bh_q_circshift", "bh_q_blockperm"]].round(4)) if len(nom) else "_none_")
    lines += ["", "### Lag correlations with circular-shift Kp null (72 cells per variant)", ""]
    lt = results["lag_circ"]
    for v in results["requested"]:
        sub = lt[lt["variant"] == v]
        top = sub.loc[sub["pearson_r"].abs().idxmax()]
        minp = sub.loc[sub["p_circshift"].idxmin()]
        lines.append(
            f"- {v}: q_circshift_72<0.05: {int((sub['q_circshift_72'] < 0.05).sum())} of {len(sub)}; "
            f"q_pearson<0.05: {int((sub['bh_q_pearson'] < 0.05).sum())}; strongest cell {top['metric']} {top['series']} lag {int(top['lag_days'])} r={top['pearson_r']:.3f} (p={top['pearson_p']:.4f}, p_circshift={top['p_circshift']:.4f}, q_circshift={top['q_circshift_72']:.3f}); "
            f"smallest p_circshift {minp['metric']} {minp['series']} lag {int(minp['lag_days'])} p={minp['p_circshift']:.4f} (q={minp['q_circshift_72']:.3f})."
        )
    if "raw" in results["requested"]:
        raw_lt = lt[lt["variant"] == "raw"]
        lines += ["", "Raw variant lag rows with nominal p<0.05 (Pearson or circshift):", ""]
        nom = raw_lt[(raw_lt["pearson_p"] < 0.05) | (raw_lt["p_circshift"] < 0.05)]
        lines.append(md_table(nom[["metric", "series", "lag_days", "n_pairs", "pearson_r", "pearson_ci_low", "pearson_ci_high", "pearson_p", "bh_q_pearson", "p_circshift", "q_circshift_72"]].round(4)) if len(nom) else "_none_")
    lines += [
        "",
        "## B4. Max-statistic placebo distribution (Kp circular shifts |s|>=14, 211 shifts)",
        "",
        md_table(results["placebo_summary"][["variant", "T_obs_72", "observed_cell", "n_shifts", "n_ge", "p_max_72", "T_obs_pooled_t1", "n_ge_pooled_t1", "p_max_pooled_t1", "p_max_nonwrap_72", "n_shifts_nonwrap", "T_shift30_72", "T_shift60_72", "pooled_t1_lag0_r_shift30", "pooled_t1_lag0_r_shift30_nonwrap", "pooled_t1_lag0_r_shift60", "pooled_t1_lag0_r_shift60_nonwrap", "pooled_t1_lag7_r_shift30", "pooled_t1_lag7_r_shift30_nonwrap", "pooled_t1_lag7_r_shift60", "pooled_t1_lag7_r_shift60_nonwrap", "q50_T72", "q90_T72", "q95_T72"]].round(4)),
        "",
        "## B5. Snapshot-level qubit panel (blocked)",
        "",
        "- q09_daily_qubit_means.csv is truncated at 1,000 rows; no snapshot-level analysis claimed. Export request written to deliverables/analysis/REQUEST_q09_export.md.",
        "",
        "## B6. Effect bounds (MDE, TOST)",
        "",
    ]
    eb = results["effect_bounds"]
    raw_eb = eb[eb["variant"] == "raw"]
    if len(raw_eb):
        st_raw = raw_eb[(raw_eb["family"] == "storm") & (raw_eb["series"] == "pooled")]
        lines += [
            "Pooled storm contrasts (effect % of quiet mean; 95% and 90% bootstrap CIs; SE from 95% CI; MDE at alpha=0.05/80% power; TOST equivalence vs +/-5% and +/-10%):",
            "",
            md_table(st_raw[["metric", "effect", "ci95_low", "ci95_high", "ci90_low", "ci90_high", "se", "mde", "equiv_margin1", "equiv_margin2", "n_a", "n_b"]].round(4)),
            "",
            "Pooled T1 lag correlations (TOST equivalence vs |r|<0.2):",
            "",
        ]
        lagp = raw_eb[(raw_eb["family"] == "lag") & (raw_eb["metric"] == "T1") & (raw_eb["series"] == "pooled")]
        lines.append(md_table(lagp[["lag_days", "effect", "ci95_low", "ci95_high", "ci90_low", "ci90_high", "se", "mde", "equiv_margin1", "n_a"]].round(4)) if len(lagp) else "_none_")
        strongest = raw_eb[(raw_eb["family"] == "lag")].copy()
        strongest = strongest.loc[strongest["effect"].abs().idxmax()]
        lines += [
            "",
            f"Strongest lag cell (raw): {strongest['metric']} {strongest['series']} lag {int(strongest['lag_days'])} r={strongest['effect']:.3f}, 90% CI [{strongest['ci90_low']:.3f}, {strongest['ci90_high']:.3f}], MDE={strongest['mde']:.3f}, TOST |r|<0.2: {strongest['equiv_margin1']}.",
            f"Equivalence at |r|<0.2 among 72 raw lag cells: {int(raw_eb[raw_eb['family'] == 'lag']['equiv_margin1'].sum())} of {len(raw_eb[raw_eb['family'] == 'lag'])}.",
        ]
    for v in results["requested"]:
        if v == "raw":
            continue
        sub = eb[(eb["variant"] == v) & (eb["family"] == "storm") & (eb["series"] == "pooled")]
        if len(sub):
            lines += ["", f"Pooled storm contrasts under {v}:", "", md_table(sub[["metric", "effect", "ci90_low", "ci90_high", "mde", "equiv_margin1", "equiv_margin2", "n_a", "n_b"]].round(4))]
    lines += [
        "",
        "## B7. Independent pre-trend baseline (-21..-8 days)",
        "",
        "Valid-cluster counts (raw):",
        "",
        md_table(results["event_meta"].query("variant == 'raw'")[["metric", "series", "n_onsets_total", "n_valid_clusters", "n_baseline_overlap_dip", "avg_baseline_days"]]),
        "",
    ]
    ind = results["event_ind"]
    if "raw" in results["requested"]:
        sel = ind[(ind["variant"] == "raw") & (ind["series"] == "pooled") & (ind["offset_day"].isin([-1, 0, 1, 3, 7]))]
        lines += ["Independent-baseline event study, pooled series (selected offsets):", "", md_table(sel[["metric", "offset_day", "n_events", "mean_rel_change_pct", "ci_low_pct", "ci_high_pct"]].round(3))]
        rm = results["event_meta"].query("variant == 'raw' and metric == 'T1' and series == 'pooled'")
        if len(rm):
            lines += ["", f"- {int(rm['n_baseline_overlap_dip'].iloc[0])} of {int(rm['n_valid_clusters'].iloc[0])} raw pooled baseline windows overlap the canonical May dip (June onsets); those baselines are contaminated by the dip, which inflates apparent storm-day changes. The dip_handled variant excludes dip days from both baseline and event windows."]
        prim = results["primary_event"]
        if prim is not None:
            psel = prim[(prim["series"] == "pooled") & (prim["event_set"] == "cluster_onset") & (prim["offset_day"].isin([-1, 0, 1, 3, 7]))]
            lines += ["", "Step 3 primary-baseline comparison (pooled):", "", md_table(psel[["metric", "offset_day", "n_events", "mean_rel_change_pct", "ci_low_pct", "ci_high_pct"]].round(3))]
    if "dip_handled" in results["requested"]:
        selh = ind[(ind["variant"] == "dip_handled") & (ind["series"] == "pooled") & (ind["offset_day"].isin([-1, 0, 1, 3, 7]))]
        lines += ["", "Independent-baseline event study under dip_handled, pooled series (selected offsets):", "", md_table(selh[["metric", "offset_day", "n_events", "mean_rel_change_pct", "ci_low_pct", "ci_high_pct"]].round(3))]
    lines += [
        "",
        "## B8. Block-length sensitivity",
        "",
    ]
    b8 = results["block_length_sensitivity"]
    if "raw" in results["requested"]:
        rawb = b8[b8["variant"] == "raw"].copy()
        rawb["cell"] = rawb["estimate"].round(3).astype(str) + " [" + rawb["ci_low"].round(3).astype(str) + ", " + rawb["ci_high"].round(3).astype(str) + "]"
        rawb["method_label"] = np.where(rawb["method"] == "circular_block", "circular_b" + rawb["block_length"].astype(int).astype(str), rawb["method"])
        piv = rawb.pivot_table(index="statistic", columns="method_label", values="cell", aggfunc="first")
        lines += [md_table(piv.reset_index()), ""]
        methods = rawb.groupby("method")["block_length"].unique().to_dict()
        lines.append(f"Block lengths used by method: {methods}")
        lines.append("")
        lines.append("PW notes:")
        for _, r in rawb[rawb["method"] == "politis_white_auto"].iterrows():
            lines.append(f"- {r['statistic']}: b={int(r['block_length'])}; {r['note']}")
    for v in results["requested"]:
        if v == "raw":
            continue
        sub = b8[b8["variant"] == v].copy()
        sub["cell"] = sub["estimate"].round(3).astype(str) + " [" + sub["ci_low"].round(3).astype(str) + ", " + sub["ci_high"].round(3).astype(str) + "]"
        sub["method_label"] = np.where(sub["method"] == "circular_block", "circular_b" + sub["block_length"].astype(int).astype(str), sub["method"])
        piv = sub.pivot_table(index="statistic", columns="method_label", values="cell", aggfunc="first")
        lines += ["", f"Block-length sensitivity under {v}:", "", md_table(piv.reset_index())]
    lines += [
        "",
        "## C5. Health Index sensitivity",
        "",
        md_table(results["health_index"][["scheme", "normalisation", "backend_id", "health_index", "rank", "composite_raw"]].round(3)),
        "",
        "Baseline check:",
        "",
    ]
    base_hi = results["health_index"][results["health_index"]["scheme"] == "baseline_0.4_0.3_0.3"].set_index("backend_id")["health_index"].round(1).to_dict()
    lines.append(f"- baseline (0.4/0.3/0.3, ratio index) = {base_hi} (expected fez 68.2, kingston 100.0, marrakesh 72.0)")
    lines += [
        "",
        "## Notes",
        "",
        "- Percentages for non-raw variants express native-unit differences relative to the raw-series pooled quiet mean (raw sample); for raw they equal step3's % of quiet mean.",
        "- B1 handling variants: level-shift dummy (trends only), window exclusion, 30-day centred rolling-median detrending, first differences; canonical dip window 2026-05-15..2026-06-03 from pooled T1 grid search.",
        "- B2 demeaned removes each backend's mean over covered days (z-score divides by backend SD); backend FE model y ~ storm + backend FE on storm/quiet backend-days; CI by day-level circular block bootstrap (b=7).",
        "- B3 circshift p: storm/quiet labels rolled through all 237 non-zero circular calendar shifts; block permutation: 10,000 permutations of 34 seven-day calendar blocks; q values over 16-test storm family; lag q_circshift over 72-cell family.",
        "- B4 shifts s in 14..224 (211 circular shifts, |s|>=14); non-wrapping sensitivity shifts the series without calendar wrap (overlap shrinks with s, so its max-statistic null is inflated and is reported only as a diagnostic, not for inference); observed T_obs = max |r| over 72 cells.",
        "- B6 MDE = (1.959964+0.841621)*SE with SE = (CI95_high-CI95_low)/(2*1.959964); TOST uses 90% bootstrap CI vs margins.",
        "- B7 baseline days must be known quiet/unsettled days in -21..-8 with data, excluding storm days; at least 3 baseline days per cluster. For raw, two June baseline windows overlap the May dip; see n_baseline_overlap_dip and the dip_handled variant.",
        "- B8 storm-contrast CI sensitivity uses paired day bootstrap (value + band resampled together); step3 primary storm CI is a stratified day bootstrap, shown as a separate reference row. PW automatic length = translation of reference R b.star() (flat-top kernel, corrected per Patton et al. 2009).",
        "- See CSV outputs for full tables; B5 data re-export is BLOCKED pending q09 snapshot-level export.",
        "",
    ]
    (s3.OUT / "step4_summary.md").write_text("\n".join(lines), encoding="utf-8")


def write_run_log(results: dict, d: dict, elapsed: float) -> None:
    log = [
        "Quantalytics Step 4 run log",
        f"timestamp: {pd.Timestamp.now():%Y-%m-%d %H:%M:%S}",
        f"python: {sys.version.split()[0]} ({platform.platform()})",
        f"numpy {np.__version__} | pandas {pd.__version__} | scipy {scipy.__version__}",
        f"seed: {SEED} | variants requested: {results['requested']} | bootstrap reps: {N_BOOT4} | permutations: {N_PERM}",
        f"canonical dip window: {results['dip_window'][0].date()} .. {results['dip_window'][1].date()} (detected on pooled T1; pooled T2 same window)",
        f"runtime: {elapsed:.1f} s",
        "",
        "input row counts:",
        *[f"  {k}: {len(v)}" for k, v in d.items()],
        "",
        "output files:",
        *[f"  {name}" for name in results["output_files"]],
        "",
        "methods / notes:",
        "- variants: raw; demeaned = subtract each backend's covered-day mean; dip_handled = exclude_window (2026-05-15..2026-06-03 set missing)",
        "- B1 comparison variants: original, level_shift_dummy, exclude_window, detrended (30-day centred rolling median), first_diff, demeaned, zscore",
        "- B4 circular shifts s=14..224 (211 shifts); non-wrapping alternative shift; p_max=(1+#{T_s>=T_obs})/(1+n_finite_shifts)",
        "- B6 TOST uses 90% bootstrap CI; storm 95% CIs from step3 (raw) or 5000-draw bootstrap (variants); lag 95% CIs from step3 (raw) or 5000-draw circular block bootstrap b=7 (variants)",
        "- B8 PW automatic length = translation of R b.star() reference code (Patton, Politis & White 2009 correction); stationary bootstrap = Politis & Romano (1994) with expected block 7",
        "- figures: step4_placebo_max_distribution, step4_event_independent_baseline (PDF vector + PNG 300 dpi)",
        "",
    ]
    (s3.OUT / "step4_run_log.txt").write_text("\n".join(log), encoding="utf-8")


# ----------------------------------------------------------------------------- main
def main() -> None:
    parser = argparse.ArgumentParser(description="Quantalytics Step 4 robustness analysis")
    parser.add_argument("--variant", choices=["raw", "demeaned", "dip_handled", "all"], default="all", help="daily-series variant to run through the B3/B4/B6/B7/B8 pipeline (default: all)")
    args = parser.parse_args()
    t0 = time.time()
    s3.OUT.mkdir(parents=True, exist_ok=True)
    s3.setup_mpl()

    d = s3.load_data()
    base_series = s3.build_series(d)
    env, band = get_env_band(d)
    ref_means = quiet_reference(base_series, band)

    # ---------------- B1 window detection
    dip_search = dip_search_table(base_series)
    res_pool = detect_dip_window(base_series["pooled|T1"])
    dip_window = (res_pool["window_start"], res_pool["window_end"])
    dip_diag = dip_diagnostics(d, base_series, band, dip_window)

    # ---------------- variant series
    series_map = {"original": transformed(base_series, "raw")}
    for kind in ["exclude_window", "detrended", "first_diff", "demeaned", "zscore"]:
        series_map[kind] = transformed(base_series, kind, dip_window)
    series_map["raw"] = series_map["original"]
    series_map["dip_handled"] = series_map["exclude_window"]
    requested = PIPELINE_VARIANTS if args.variant == "all" else [args.variant]

    # ---------------- B1/B2 comparison tables
    variant_comparison = variant_key_stats(series_map, band, ref_means, dip_window)
    demeaned_comp, demeaned_lags_df, demeaned_event = demeaned_comparison(d, series_map, band, ref_means)
    rep_counts = reporting_counts(d, band)

    # ---------------- step3 reference tables
    base_svq = pd.read_csv(s3.OUT / "table_storm_vs_quiet.csv")
    base_lag = pd.read_csv(s3.OUT / "table_lag_correlations.csv")
    base_desc = pd.read_csv(s3.OUT / "table_descriptives.csv").set_index("backend_id")
    base_ev = pd.read_csv(s3.OUT / "table_event_study.csv")

    # ---------------- B3
    mats = build_label_mats(band)
    storm_tables = []
    for v in requested:
        storm_tables.append(storm_autocorr_table(series_map[v], band, ref_means, v, mats, base_raw=base_svq if v == "raw" else None, seed=140))
    storm_autocorr = pd.concat(storm_tables, ignore_index=True)

    boot_idx_lag = s3.moving_block_indices(N, s3.BLOCK, N_BOOT_CMP, rng(150))
    lag_tables = []
    for v in requested:
        lag_tables.append(lag_circshift_table(series_map[v], base_series["env|kp_avg"], v, base_lag=base_lag if v == "raw" else None, boot_idx_lag=boot_idx_lag))
    lag_circ = pd.concat(lag_tables, ignore_index=True)

    # ---------------- B4
    dist_map = {}
    placebo_summary = {}
    for v in requested:
        dist, summ = placebo_distribution(series_map[v], base_series["env|kp_avg"], v)
        dist_map[v] = dist
        placebo_summary[v] = summ
    placebo_dist_all = pd.concat(list(dist_map.values()), ignore_index=True)
    placebo_sum_df = pd.DataFrame([placebo_summary[v] for v in requested])
    fig_placebo(dist_map, placebo_summary)

    # ---------------- B6
    boot_idx_b6 = s3.moving_block_indices(N, 7, N_BOOT4, rng(160))
    kp_arr = base_series["env|kp_avg"].to_numpy(dtype=float)
    Xb_b6 = {lag: lagged_kp(kp_arr, lag)[boot_idx_b6] for lag in LAGS}
    eb_tables = []
    for v in requested:
        eb_tables.append(effect_bounds(series_map[v], band, ref_means, v, base_svq if v == "raw" else None, base_lag if v == "raw" else None, boot_idx_b6, Xb_b6, base_series["env|kp_avg"]))
    effect_bounds_df = pd.concat(eb_tables, ignore_index=True)

    # ---------------- B7
    ev_ind_tables = []
    ev_meta_tables = []
    for v in requested:
        ei, em = independent_event_baseline(series_map[v], env, band, v, dip_window=dip_window)
        ev_ind_tables.append(ei)
        ev_meta_tables.append(em)
    event_ind = pd.concat(ev_ind_tables, ignore_index=True)
    event_meta = pd.concat(ev_meta_tables, ignore_index=True)
    if "raw" in requested:
        fig_independent_baseline(event_ind, event_meta, base_ev)

    # ---------------- B8
    base_tables = {"svq": base_svq, "lag": base_lag, "desc": base_desc}
    b8_tables = [block_length_sensitivity(series_map[v], band, v, base_series["env|kp_avg"], base_tables, ref_means[("T1", "pooled")]) for v in requested]
    block_len_df = pd.concat(b8_tables, ignore_index=True)

    # ---------------- C5
    hi_df = health_index_sensitivity(d)

    # ---------------- save tables
    out_files = [
        ("step4_dip_window_search.csv", dip_search),
        ("step4_dip_window_diagnostics.csv", dip_diag),
        ("step4_variant_comparison.csv", variant_comparison),
        ("step4_demeaned_comparison.csv", demeaned_comp),
        ("step4_demeaned_lags.csv", demeaned_lags_df),
        ("step4_demeaned_event.csv", demeaned_event),
        ("step4_reporting_counts.csv", rep_counts),
        ("step4_storm_autocorr_p.csv", storm_autocorr),
        ("step4_lag_circshift_p.csv", lag_circ),
        ("step4_placebo_max_distribution.csv", placebo_dist_all),
        ("step4_placebo_max_summary.csv", placebo_sum_df),
        ("step4_effect_bounds.csv", effect_bounds_df),
        ("step4_event_independent_baseline.csv", event_ind),
        ("step4_event_independent_meta.csv", event_meta),
        ("step4_block_length_sensitivity.csv", block_len_df),
        ("step4_health_index_sensitivity.csv", hi_df),
    ]
    for name, df in out_files:
        df.to_csv(s3.OUT / name, index=False, float_format="%.6g")

    results = {
        "requested": requested,
        "dip_window": dip_window,
        "dip_search": dip_search,
        "dip_diag": dip_diag,
        "variant_comparison": variant_comparison,
        "demeaned_comparison": demeaned_comp,
        "reporting_counts": rep_counts,
        "storm_autocorr": storm_autocorr,
        "lag_circ": lag_circ,
        "placebo_summary": placebo_sum_df,
        "effect_bounds": effect_bounds_df,
        "event_ind": event_ind,
        "event_meta": event_meta,
        "primary_event": base_ev,
        "block_length_sensitivity": block_len_df,
        "health_index": hi_df,
        "output_files": [n for n, _ in out_files] + ["step4_placebo_max_distribution.pdf/png", "step4_event_independent_baseline.pdf/png", "step4_summary.md", "step4_run_log.txt"],
    }
    elapsed = time.time() - t0
    write_summary(results, elapsed, args)
    write_run_log(results, d, elapsed)
    print(f"Step 4 complete in {elapsed:.1f} s (variants: {', '.join(requested)})")
    print(f"Outputs: {s3.OUT}")
    print("dip window:", dip_window[0].date(), "..", dip_window[1].date())
    print(placebo_sum_df[["variant", "T_obs_72", "p_max_72", "p_max_nonwrap_72", "T_shift30_72", "T_shift60_72"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()

