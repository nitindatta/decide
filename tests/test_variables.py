"""Tests for Variable and DerivedVariable operator overloading."""

import numpy as np

from decide.distributions import Fixed, Uniform
from decide.variables import DerivedVariable, Variable


def _make_var(name, value):
    return Variable(name, Fixed(value))


class TestOperatorOverloading:
    def test_add(self):
        a = _make_var("a", 10)
        b = _make_var("b", 20)
        expr = a + b
        assert isinstance(expr, DerivedVariable)
        result = expr.evaluate({"a": np.array([10.0]), "b": np.array([20.0])})
        assert result[0] == 30.0

    def test_sub(self):
        a = _make_var("a", 10)
        b = _make_var("b", 3)
        result = (a - b).evaluate({"a": np.array([10.0]), "b": np.array([3.0])})
        assert result[0] == 7.0

    def test_mul(self):
        a = _make_var("a", 5)
        b = _make_var("b", 4)
        result = (a * b).evaluate({"a": np.array([5.0]), "b": np.array([4.0])})
        assert result[0] == 20.0

    def test_div(self):
        a = _make_var("a", 20)
        b = _make_var("b", 4)
        result = (a / b).evaluate({"a": np.array([20.0]), "b": np.array([4.0])})
        assert result[0] == 5.0

    def test_pow(self):
        a = _make_var("a", 3)
        result = (a ** 2).evaluate({"a": np.array([3.0]), "_const_2": np.array([2.0])})
        assert result[0] == 9.0

    def test_neg(self):
        a = _make_var("a", 5)
        result = (-a).evaluate({"a": np.array([5.0])})
        assert result[0] == -5.0

    def test_abs(self):
        a = _make_var("a", -7)
        result = abs(a).evaluate({"a": np.array([-7.0])})
        assert result[0] == 7.0

    def test_gt(self):
        a = _make_var("a", 10)
        b = _make_var("b", 5)
        result = (a > b).evaluate({"a": np.array([10.0]), "b": np.array([5.0])})
        assert result[0] == 1.0

    def test_lt(self):
        a = _make_var("a", 3)
        b = _make_var("b", 5)
        result = (a < b).evaluate({"a": np.array([3.0]), "b": np.array([5.0])})
        assert result[0] == 1.0

    def test_ge(self):
        a = _make_var("a", 5)
        b = _make_var("b", 5)
        result = (a >= b).evaluate({"a": np.array([5.0]), "b": np.array([5.0])})
        assert result[0] == 1.0

    def test_le(self):
        a = _make_var("a", 5)
        b = _make_var("b", 5)
        result = (a <= b).evaluate({"a": np.array([5.0]), "b": np.array([5.0])})
        assert result[0] == 1.0


class TestScalarOperands:
    def test_add_scalar(self):
        a = _make_var("a", 10)
        expr = a + 5
        result = expr.evaluate({"a": np.array([10.0]), "_const_5": np.array([5.0])})
        assert result[0] == 15.0

    def test_radd_scalar(self):
        a = _make_var("a", 10)
        expr = 5 + a
        result = expr.evaluate({"a": np.array([10.0]), "_const_5": np.array([5.0])})
        assert result[0] == 15.0

    def test_mul_scalar(self):
        a = _make_var("a", 7)
        expr = a * 3
        result = expr.evaluate({"a": np.array([7.0]), "_const_3": np.array([3.0])})
        assert result[0] == 21.0

    def test_rsub_scalar(self):
        a = _make_var("a", 3)
        expr = 10 - a
        result = expr.evaluate({"a": np.array([3.0]), "_const_10": np.array([10.0])})
        assert result[0] == 7.0


class TestChaining:
    def test_complex_expression(self):
        a = _make_var("a", 10)
        b = _make_var("b", 5)
        c = _make_var("c", 2)
        expr = (a + b) * c
        samples = {
            "a": np.array([10.0]),
            "b": np.array([5.0]),
            "c": np.array([2.0]),
        }
        result = expr.evaluate(samples)
        assert result[0] == 30.0

    def test_sum_via_radd(self):
        """sum() calls __radd__ with initial 0."""
        vars_ = [_make_var(f"v{i}", float(i)) for i in range(1, 4)]
        expr = sum(vars_)
        samples = {
            "v1": np.array([1.0]),
            "v2": np.array([2.0]),
            "v3": np.array([3.0]),
            "_const_0": np.array([0.0]),
        }
        result = expr.evaluate(samples)
        assert result[0] == 6.0


class TestDerivedVariableChaining:
    def test_derived_add(self):
        a = _make_var("a", 10)
        b = _make_var("b", 5)
        d1 = a + b
        d2 = d1 + a
        result = d2.evaluate({"a": np.array([10.0]), "b": np.array([5.0])})
        assert result[0] == 25.0

    def test_derived_comparison(self):
        a = _make_var("a", 10)
        b = _make_var("b", 5)
        d1 = a + b
        result = (d1 > 12).evaluate({
            "a": np.array([10.0]),
            "b": np.array([5.0]),
            "_const_12": np.array([12.0]),
        })
        assert result[0] == 1.0
