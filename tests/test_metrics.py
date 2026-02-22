"""Tests for metrics computation."""

import numpy as np

from decide.metrics import compute_quantiles, compute_sensitivity, compute_stats


class TestComputeStats:
    def test_basic_stats(self):
        arr = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        stats = compute_stats(arr)
        assert stats["mean"] == 3.0
        assert stats["min"] == 1.0
        assert stats["max"] == 5.0
        assert stats["std"] > 0


class TestComputeQuantiles:
    def test_default_quantiles(self):
        arr = np.arange(1, 101, dtype=float)  # 1 to 100
        q = compute_quantiles(arr)
        assert "P10" in q
        assert "P50" in q
        assert "P90" in q
        assert q["P50"] == 50.5  # median of 1..100

    def test_custom_quantiles(self):
        arr = np.arange(1, 101, dtype=float)
        q = compute_quantiles(arr, quantiles=[0.25, 0.75])
        assert "P25" in q
        assert "P75" in q


class TestComputeSensitivity:
    def test_perfect_positive_correlation(self):
        x = np.arange(1000, dtype=float)
        outcome = x * 2 + 1  # perfect linear relationship
        sens = compute_sensitivity({"x": x}, outcome)
        assert len(sens) == 1
        assert sens[0][0] == "x"
        assert abs(sens[0][1] - 1.0) < 0.01

    def test_sorted_by_abs_rho(self):
        rng = np.random.default_rng(42)
        n = 10_000
        big = rng.uniform(0, 1000, n)
        small = rng.uniform(0, 1, n)
        outcome = big + small
        sens = compute_sensitivity({"big": big, "small": small}, outcome)
        assert sens[0][0] == "big"
        assert abs(sens[0][1]) > abs(sens[1][1])
