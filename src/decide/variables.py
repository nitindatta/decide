"""Variable and DerivedVariable -- computation graph via operator overloading."""

from __future__ import annotations

from typing import Union

import numpy as np

from .distributions import Distribution

Operand = Union["Variable", "DerivedVariable", int, float]


def _wrap(value: Operand) -> Variable | DerivedVariable:
    """Wrap scalars as constant Variables."""
    if isinstance(value, (Variable, DerivedVariable)):
        return value
    if isinstance(value, (int, float)):
        from .distributions import Fixed
        return Variable(f"_const_{value}", Fixed(value))
    raise TypeError(f"Cannot use {type(value).__name__} in expressions")


class Variable:
    """A named assumption with a distribution. Supports operator overloading."""

    def __init__(
        self,
        name: str,
        distribution: Distribution,
        unit: str | None = None,
        notes: str | None = None,
    ) -> None:
        self.name = name
        self.distribution = distribution
        self.unit = unit
        self.notes = notes

    def __repr__(self) -> str:
        return f"Variable({self.name!r}, {self.distribution.describe()})"

    # Arithmetic operators -- each returns a DerivedVariable

    def __add__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("add", [self, _wrap(other)])

    def __radd__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("add", [_wrap(other), self])

    def __sub__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("sub", [self, _wrap(other)])

    def __rsub__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("sub", [_wrap(other), self])

    def __mul__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("mul", [self, _wrap(other)])

    def __rmul__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("mul", [_wrap(other), self])

    def __truediv__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("div", [self, _wrap(other)])

    def __rtruediv__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("div", [_wrap(other), self])

    def __pow__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("pow", [self, _wrap(other)])

    def __rpow__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("pow", [_wrap(other), self])

    def __neg__(self) -> DerivedVariable:
        return DerivedVariable("neg", [self])

    def __abs__(self) -> DerivedVariable:
        return DerivedVariable("abs", [self])

    # Comparison operators

    def __gt__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("gt", [self, _wrap(other)])

    def __lt__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("lt", [self, _wrap(other)])

    def __ge__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("ge", [self, _wrap(other)])

    def __le__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("le", [self, _wrap(other)])


class DerivedVariable:
    """A node in the computation graph, produced by operations on Variables."""

    def __init__(
        self,
        operation: str,
        operands: list[Variable | DerivedVariable],
        name: str | None = None,
    ) -> None:
        self.operation = operation
        self.operands = operands
        self.name = name

    def __repr__(self) -> str:
        label = self.name or f"<{self.operation}>"
        return f"DerivedVariable({label!r})"

    def evaluate(self, samples: dict[str, np.ndarray]) -> np.ndarray:
        """Recursively evaluate this node given sampled assumption values."""
        vals = []
        for op in self.operands:
            if isinstance(op, Variable):
                vals.append(samples[op.name])
            elif isinstance(op, DerivedVariable):
                if op.name and op.name in samples:
                    vals.append(samples[op.name])
                else:
                    vals.append(op.evaluate(samples))
            else:
                raise TypeError(f"Unexpected operand type: {type(op)}")

        ops = {
            "add": lambda a, b: a + b,
            "sub": lambda a, b: a - b,
            "mul": lambda a, b: a * b,
            "div": lambda a, b: a / b,
            "pow": lambda a, b: a ** b,
            "neg": lambda a: -a,
            "abs": lambda a: np.abs(a),
            "gt": lambda a, b: (a > b).astype(float),
            "lt": lambda a, b: (a < b).astype(float),
            "ge": lambda a, b: (a >= b).astype(float),
            "le": lambda a, b: (a <= b).astype(float),
        }

        fn = ops.get(self.operation)
        if fn is None:
            raise ValueError(f"Unknown operation: {self.operation}")
        return fn(*vals)

    # Arithmetic operators -- chain computation graph

    def __add__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("add", [self, _wrap(other)])

    def __radd__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("add", [_wrap(other), self])

    def __sub__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("sub", [self, _wrap(other)])

    def __rsub__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("sub", [_wrap(other), self])

    def __mul__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("mul", [self, _wrap(other)])

    def __rmul__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("mul", [_wrap(other), self])

    def __truediv__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("div", [self, _wrap(other)])

    def __rtruediv__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("div", [_wrap(other), self])

    def __pow__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("pow", [self, _wrap(other)])

    def __rpow__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("pow", [_wrap(other), self])

    def __neg__(self) -> DerivedVariable:
        return DerivedVariable("neg", [self])

    def __abs__(self) -> DerivedVariable:
        return DerivedVariable("abs", [self])

    # Comparison operators

    def __gt__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("gt", [self, _wrap(other)])

    def __lt__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("lt", [self, _wrap(other)])

    def __ge__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("ge", [self, _wrap(other)])

    def __le__(self, other: Operand) -> DerivedVariable:
        return DerivedVariable("le", [self, _wrap(other)])
