"""Constraint checking."""

from __future__ import annotations

import numpy as np

from .results import ConstraintResult
from .variables import DerivedVariable


class Constraint:
    """A named boolean constraint with severity level."""

    def __init__(
        self,
        name: str,
        expression: DerivedVariable,
        severity: str = "warning",
    ) -> None:
        if severity not in ("warning", "critical"):
            raise ValueError(f"severity must be 'warning' or 'critical', got {severity!r}")
        self.name = name
        self.expression = expression
        self.severity = severity


def check_constraints(
    constraints: list[Constraint],
    samples: dict[str, np.ndarray],
) -> list[ConstraintResult]:
    """Evaluate all constraints and compute violation rates.

    Constraint expressions should evaluate to 1.0 (satisfied) or 0.0 (violated).
    Violation rate = fraction of trials where the constraint is NOT satisfied.
    """
    results = []
    for c in constraints:
        values = c.expression.evaluate(samples)
        violation_rate = float(1.0 - np.mean(values))
        results.append(ConstraintResult(
            name=c.name,
            severity=c.severity,
            violation_rate=violation_rate,
        ))
    return results
