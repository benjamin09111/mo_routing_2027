"""Precomputed MATLAB results for the comparison module (no recomputation).

Tables are built by data/build_offline_data.py from the .mat / .csv files of
the MATLAB stages 1 to 4. This module filters them and computes means with 95% confidence
intervals and paired differences (same topologies and flows for every method).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

DATA = Path(__file__).resolve().parents[1] / "data" / "offline"

METRICS = {
    "sched": "Schedulability ratio",
    "omega": "Overlaps Ω",
    "hops": "Mean hops per route",
    "conflict": "Conflict demand (slots)",
    "contention": "Contention demand (slots)",
}


def load() -> dict:
    return {
        "single": pd.read_parquet(DATA / "single_gateway.parquet"),
        "milp": pd.read_parquet(DATA / "milp.parquet"),
        "multi": pd.read_parquet(DATA / "multigateway.parquet"),
        "meta": json.loads((DATA / "metadata.json").read_text(encoding="utf-8")),
    }


def trial_set(count: int, exclude_tuning: bool) -> list[int]:
    """Topologies 1..count, optionally without 1-10 (used to tune MO-ACS)."""
    return [t for t in range(1, count + 1) if not (exclude_tuning and t <= 10)]


def _ci(x: np.ndarray) -> tuple[float, float, float]:
    x = np.asarray(x, dtype=float)
    m = float(x.mean())
    if x.size < 2 or x.std(ddof=1) == 0:
        return m, m, m
    h = float(stats.t.ppf(0.975, x.size - 1) * x.std(ddof=1) / np.sqrt(x.size))
    return m, m - h, m + h


def aggregate(df: pd.DataFrame, facet: str, metric: str) -> pd.DataFrame:
    """Mean and 95% CI of a metric per (facet, n, algorithm)."""
    rows = []
    for (f, n, a), g in df.groupby([facet, "n", "algorithm"]):
        m, lo, hi = _ci(g[metric].to_numpy())
        rows.append({facet: f, "n": n, "algorithm": a, "mean": m, "lo": lo, "hi": hi, "count": len(g)})
    return pd.DataFrame(rows)


def paired_difference(df: pd.DataFrame, facet: str, metric: str, a: str, b: str) -> pd.DataFrame:
    """Mean paired difference A - B with 95% CI per (facet, n)."""
    keys = [facet, "n", "trial"]
    pa = df[df.algorithm == a].set_index(keys)[metric]
    pb = df[df.algorithm == b].set_index(keys)[metric]
    diff = (pa - pb).dropna().reset_index()
    rows = []
    for (f, n), g in diff.groupby([facet, "n"]):
        m, lo, hi = _ci(g[metric].to_numpy())
        rows.append({facet: f, "n": n, "mean": m, "lo": lo, "hi": hi, "count": len(g),
                     "significant": not (lo <= 0 <= hi)})
    return pd.DataFrame(rows)


def milp_rows(milp: pd.DataFrame, trials: list[int], variant: str = "budget") -> pd.DataFrame:
    """Exact optimum rows in the same long format (algorithm = 'MILP')."""
    d = milp[(milp.variant == variant) & (milp.trial.isin(trials))].copy()
    d["algorithm"] = "MILP"
    return d[["lambda", "n", "trial", "algorithm", "omega", "hops", "sched"]]
