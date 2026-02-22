"""Tests for the simulation engine."""

import numpy as np
import pytest

from decide.constraints import Constraint
from decide.distributions import Fixed, Uniform
from decide.engine import simulate
from decide.variables import DerivedVariable, Variable


class TestSimulate:
    def test_basic_simulation(self):
        assumptions = {
            "a": Variable("a", Fixed(10)),
            "b": Variable("b", Fixed(5)),
        }
        a = assumptions["a"]
        b = assumptions["b"]
        outcomes = {"sum": a + b}
        results = simulate("test", assumptions, outcomes, [], n=100, seed=42)
        assert results.meta.decision_name == "test"
        assert results.meta.n == 100
        assert results.meta.seed == 42
        assert results.outcomes[0].mean == pytest.approx(15.0)

    def test_vectorized_output_shape(self):
        assumptions = {
            "x": Variable("x", Uniform(0, 100)),
        }
        x = assumptions["x"]
        outcomes = {"doubled": x * 2}
        results = simulate("test", assumptions, outcomes, [], n=5000, seed=42)
        assert results.outcomes[0].name == "doubled"
        # Mean of uniform(0,100)*2 should be ~100
        assert abs(results.outcomes[0].mean - 100.0) < 5.0

    def test_constraint_results(self):
        assumptions = {
            "x": Variable("x", Uniform(0, 100)),
        }
        x = assumptions["x"]
        outcomes = {"val": x + 0}  # need a DerivedVariable
        const_50 = Variable("_const_50", Fixed(50))
        assumptions["_const_50"] = const_50
        constraint = Constraint("above_50", x > const_50, severity="warning")
        results = simulate("test", assumptions, outcomes, [constraint], n=10_000, seed=42)
        # ~50% should violate (x <= 50)
        assert abs(results.constraints[0].violation_rate - 0.5) < 0.05

    def test_multiple_outcomes(self):
        assumptions = {
            "a": Variable("a", Fixed(10)),
            "b": Variable("b", Fixed(20)),
        }
        a = assumptions["a"]
        b = assumptions["b"]
        outcomes = {
            "sum": a + b,
            "diff": b - a,
        }
        results = simulate("test", assumptions, outcomes, [], n=100, seed=42)
        assert len(results.outcomes) == 2
        assert results.outcomes[0].mean == pytest.approx(30.0)
        assert results.outcomes[1].mean == pytest.approx(10.0)

    def test_sensitivity_entries(self):
        assumptions = {
            "a": Variable("a", Uniform(0, 100)),
            "b": Variable("b", Uniform(0, 1)),
        }
        a = assumptions["a"]
        b = assumptions["b"]
        outcomes = {"result": a + b}
        results = simulate("test", assumptions, outcomes, [], n=10_000, seed=42)
        # Should have 2 sensitivity entries for the one outcome
        sens = [s for s in results.sensitivity if s.outcome == "result"]
        assert len(sens) == 2
