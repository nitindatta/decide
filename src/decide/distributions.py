"""Distribution classes for Monte Carlo sampling."""

from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np
from numpy.random import Generator


class Distribution(ABC):
    """Base class for probability distributions."""

    @abstractmethod
    def sample(self, rng: Generator, n: int) -> np.ndarray:
        """Draw n samples using the given RNG."""

    @abstractmethod
    def describe(self) -> str:
        """Human-readable description."""


class Fixed(Distribution):
    """Constant value (no uncertainty)."""

    def __init__(self, value: float) -> None:
        self.value = float(value)

    def sample(self, rng: Generator, n: int) -> np.ndarray:
        return np.full(n, self.value)

    def describe(self) -> str:
        return f"fixed({self.value})"


class Uniform(Distribution):
    """Uniform distribution over [low, high]."""

    def __init__(self, low: float, high: float) -> None:
        if low >= high:
            raise ValueError(f"Uniform requires low < high, got low={low}, high={high}")
        self.low = float(low)
        self.high = float(high)

    def sample(self, rng: Generator, n: int) -> np.ndarray:
        return rng.uniform(self.low, self.high, n)

    def describe(self) -> str:
        return f"uniform({self.low}, {self.high})"


class Normal(Distribution):
    """Normal (Gaussian) distribution."""

    def __init__(self, mean: float, std: float) -> None:
        if std <= 0:
            raise ValueError(f"Normal requires std > 0, got std={std}")
        self.mean = float(mean)
        self.std = float(std)

    def sample(self, rng: Generator, n: int) -> np.ndarray:
        return rng.normal(self.mean, self.std, n)

    def describe(self) -> str:
        return f"normal({self.mean}, {self.std})"


class Triangular(Distribution):
    """Triangular distribution over [low, high] with peak at mode."""

    def __init__(self, low: float, mode: float, high: float) -> None:
        if not (low <= mode <= high):
            raise ValueError(
                f"Triangular requires low <= mode <= high, got low={low}, mode={mode}, high={high}"
            )
        if low == high:
            raise ValueError(f"Triangular requires low < high, got low={low}, high={high}")
        self.low = float(low)
        self.mode = float(mode)
        self.high = float(high)

    def sample(self, rng: Generator, n: int) -> np.ndarray:
        return rng.triangular(self.low, self.mode, self.high, n)

    def describe(self) -> str:
        return f"triangular({self.low}, {self.mode}, {self.high})"


# Helper functions (public API)

def fixed(value: float) -> Fixed:
    """Create a fixed (constant) distribution."""
    return Fixed(value)


def uniform(low: float, high: float) -> Uniform:
    """Create a uniform distribution over [low, high]."""
    return Uniform(low, high)


def normal(mean: float, std: float) -> Normal:
    """Create a normal distribution with given mean and std."""
    return Normal(mean, std)


def triangular(low: float, mode: float, high: float) -> Triangular:
    """Create a triangular distribution over [low, high] with peak at mode."""
    return Triangular(low, mode, high)
