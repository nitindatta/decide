"""Tests for distributions."""

import numpy as np
import pytest

from decide.distributions import Fixed, Normal, Triangular, Uniform, fixed, normal, triangular, uniform


class TestFixed:
    def test_sample_returns_constant(self):
        d = Fixed(42.0)
        rng = np.random.default_rng(0)
        samples = d.sample(rng, 1000)
        assert samples.shape == (1000,)
        assert np.all(samples == 42.0)

    def test_describe(self):
        assert Fixed(5.0).describe() == "fixed(5.0)"


class TestUniform:
    def test_sample_in_range(self):
        d = Uniform(10.0, 20.0)
        rng = np.random.default_rng(0)
        samples = d.sample(rng, 10_000)
        assert samples.min() >= 10.0
        assert samples.max() <= 20.0

    def test_mean_is_midpoint(self):
        d = Uniform(0.0, 100.0)
        rng = np.random.default_rng(42)
        samples = d.sample(rng, 50_000)
        assert abs(np.mean(samples) - 50.0) < 1.0

    def test_invalid_params(self):
        with pytest.raises(ValueError, match="low < high"):
            Uniform(10, 10)
        with pytest.raises(ValueError, match="low < high"):
            Uniform(20, 10)

    def test_describe(self):
        assert Uniform(1.0, 2.0).describe() == "uniform(1.0, 2.0)"


class TestNormal:
    def test_sample_mean_and_std(self):
        d = Normal(100.0, 15.0)
        rng = np.random.default_rng(42)
        samples = d.sample(rng, 50_000)
        assert abs(np.mean(samples) - 100.0) < 0.5
        assert abs(np.std(samples) - 15.0) < 0.5

    def test_invalid_std(self):
        with pytest.raises(ValueError, match="std > 0"):
            Normal(0, 0)
        with pytest.raises(ValueError, match="std > 0"):
            Normal(0, -1)

    def test_describe(self):
        assert Normal(0.0, 1.0).describe() == "normal(0.0, 1.0)"


class TestTriangular:
    def test_sample_in_range(self):
        d = Triangular(1.0, 5.0, 10.0)
        rng = np.random.default_rng(42)
        samples = d.sample(rng, 10_000)
        assert samples.min() >= 1.0
        assert samples.max() <= 10.0

    def test_mode_is_peak(self):
        d = Triangular(0.0, 8.0, 10.0)
        rng = np.random.default_rng(42)
        samples = d.sample(rng, 50_000)
        # Median should be close to mode for right-skewed triangular
        assert np.median(samples) > 5.0

    def test_invalid_params(self):
        with pytest.raises(ValueError, match="low <= mode <= high"):
            Triangular(5, 3, 10)
        with pytest.raises(ValueError, match="low < high"):
            Triangular(5, 5, 5)

    def test_describe(self):
        assert Triangular(1.0, 2.0, 3.0).describe() == "triangular(1.0, 2.0, 3.0)"


class TestHelperFunctions:
    def test_fixed(self):
        d = fixed(7)
        assert isinstance(d, Fixed)
        assert d.value == 7.0

    def test_uniform(self):
        d = uniform(1, 10)
        assert isinstance(d, Uniform)

    def test_normal(self):
        d = normal(0, 1)
        assert isinstance(d, Normal)

    def test_triangular(self):
        d = triangular(1, 2, 3)
        assert isinstance(d, Triangular)
