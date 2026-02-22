"""Metrics computation: quantiles, stats, sensitivity."""

from __future__ import annotations

import warnings

import numpy as np
from scipy.stats import spearmanr


def compute_stats(array: np.ndarray) -> dict[str, float]:
    """Compute basic statistics."""
    return {
        "mean": float(np.mean(array)),
        "std": float(np.std(array)),
        "min": float(np.min(array)),
        "max": float(np.max(array)),
    }


def compute_quantiles(
    array: np.ndarray,
    quantiles: list[float] | None = None,
) -> dict[str, float]:
    """Compute named quantiles (default P10/P50/P90)."""
    if quantiles is None:
        quantiles = [0.1, 0.5, 0.9]
    values = np.quantile(array, quantiles)
    return {f"P{int(q * 100)}": float(v) for q, v in zip(quantiles, values)}


def compute_sensitivity(
    assumption_samples: dict[str, np.ndarray],
    outcome_samples: np.ndarray,
) -> list[tuple[str, float]]:
    """Spearman rank correlation of each assumption vs an outcome.

    Returns list of (assumption_name, rho) sorted by |rho| descending.
    """
    results = []
    for name, samples in assumption_samples.items():
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", category=RuntimeWarning)
            rho, _ = spearmanr(samples, outcome_samples)
        if np.isnan(rho):
            rho = 0.0
        results.append((name, float(rho)))
    results.sort(key=lambda x: abs(x[1]), reverse=True)
    return results
