"""Height discrepancy numbers: product minus reference."""
import numpy as np
import pandas as pd


def discrepancy_stats(prod_h, ref_h):
    """ME, MAE, RMSE, NMAD, median, slope and R² for one set of buildings."""
    prod_h = np.asarray(prod_h, float)
    ref_h = np.asarray(ref_h, float)
    ok = np.isfinite(prod_h) & np.isfinite(ref_h)
    prod_h, ref_h = prod_h[ok], ref_h[ok]
    d = prod_h - ref_h
    n = len(d)
    if n < 3:
        return pd.Series({"n": n})
    med = np.median(d)
    slope, intercept = np.polyfit(ref_h, prod_h, 1)
    r = np.corrcoef(ref_h, prod_h)[0, 1]
    return pd.Series({
        "n": n,
        "me": d.mean(),
        "median": med,
        "mae": np.abs(d).mean(),
        "rmse": np.sqrt((d ** 2).mean()),
        "nmad": 1.4826 * np.median(np.abs(d - med)),
        "slope": slope,
        "intercept": intercept,
        "r2": r ** 2,
    })


def block_bootstrap_ci(d, blocks, stat=np.mean, n_boot=1000, seed=0):
    """95% interval for a statistic, resampling whole spatial blocks.

    Nearby buildings are alike, so we resample blocks, not single buildings.
    """
    d = np.asarray(d, float)
    blocks = np.asarray(blocks)
    groups = [d[blocks == b] for b in np.unique(blocks)]
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        pick = rng.integers(0, len(groups), len(groups))
        vals.append(stat(np.concatenate([groups[i] for i in pick])))
    return np.percentile(vals, [2.5, 97.5])


def block_id(x, y, size_m):
    """Name of the square block (size_m metres) each point falls into."""
    return (np.floor(np.asarray(x) / size_m).astype(int).astype(str) + "_"
            + np.floor(np.asarray(y) / size_m).astype(int).astype(str))
