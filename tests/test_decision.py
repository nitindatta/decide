"""Tests for Decision class."""

import pytest

from decide import Decision, fixed, normal, triangular, uniform


class TestDecisionBasics:
    def test_create_decision(self):
        d = Decision("test")
        assert d.name == "test"
        assert len(d.assumptions) == 0
        assert len(d.outcomes) == 0

    def test_assume_returns_variable(self):
        d = Decision("test")
        v = d.assume("x", uniform(1, 10), unit="items")
        assert v.name == "x"
        assert v.unit == "items"

    def test_duplicate_assumption_raises(self):
        d = Decision("test")
        d.assume("x", uniform(1, 10))
        with pytest.raises(ValueError, match="already defined"):
            d.assume("x", uniform(1, 10))

    def test_outcome_with_variable(self):
        """outcome() should accept a raw Variable."""
        d = Decision("test")
        x = d.assume("x", uniform(1, 10))
        d.outcome("result", x)
        assert "result" in d.outcomes


class TestDecisionRun:
    def test_simple_run(self):
        d = Decision("test")
        a = d.assume("a", fixed(10))
        b = d.assume("b", fixed(5))
        d.outcome("sum", a + b)
        results = d.run(n=100, seed=42)
        assert len(results.outcomes) == 1
        assert results.outcomes[0].name == "sum"
        assert results.outcomes[0].mean == pytest.approx(15.0)

    def test_determinism(self):
        """Same seed produces identical results."""
        def make_decision():
            d = Decision("test")
            x = d.assume("x", uniform(0, 100))
            y = d.assume("y", normal(50, 10))
            d.outcome("total", x + y)
            return d

        r1 = make_decision().run(n=1000, seed=42)
        r2 = make_decision().run(n=1000, seed=42)
        assert r1.outcomes[0].mean == r2.outcomes[0].mean
        assert r1.outcomes[0].std == r2.outcomes[0].std
        assert r1.outcomes[0].quantiles == r2.outcomes[0].quantiles

    def test_different_seeds_differ(self):
        def make_decision():
            d = Decision("test")
            x = d.assume("x", uniform(0, 100))
            d.outcome("val", x * 2)
            return d

        r1 = make_decision().run(n=1000, seed=1)
        r2 = make_decision().run(n=1000, seed=2)
        assert r1.outcomes[0].mean != r2.outcomes[0].mean

    def test_constraint_tracking(self):
        d = Decision("test")
        a = d.assume("a", fixed(10))
        b = d.assume("b", fixed(5))
        d.outcome("sum", a + b)
        d.constraint("positive", a > b, severity="critical")
        results = d.run(n=100, seed=42)
        assert len(results.constraints) == 1
        assert results.constraints[0].violation_rate == 0.0  # always satisfied

    def test_sensitivity_ranking(self):
        d = Decision("test")
        big = d.assume("big_driver", uniform(0, 1000))
        small = d.assume("small_driver", uniform(0, 1))
        d.outcome("result", big + small)
        results = d.run(n=10_000, seed=42)
        # big_driver should rank higher in sensitivity
        sens = [s for s in results.sensitivity if s.outcome == "result"]
        assert abs(sens[0].rho) > abs(sens[1].rho)
        assert sens[0].assumption == "big_driver"

    def test_derive(self):
        d = Decision("test")
        a = d.assume("a", fixed(10))
        b = d.assume("b", fixed(3))
        intermediate = d.derive("product", a * b)
        d.outcome("final", intermediate + 1)
        results = d.run(n=100, seed=42)
        assert results.outcomes[0].mean == pytest.approx(31.0)


class TestDecisionReport:
    def test_report_json(self):
        d = Decision("test")
        a = d.assume("a", fixed(10))
        d.outcome("val", a + 0)
        results = d.run(n=100, seed=42)
        json_str = d.report(results, format="json")
        assert '"decision_name": "test"' in json_str

    def test_report_markdown(self):
        d = Decision("test")
        a = d.assume("a", fixed(10))
        d.outcome("val", a + 0)
        results = d.run(n=100, seed=42)
        md = d.report(results, format="markdown")
        assert "# DECIDE: test" in md
        assert "| val |" in md
