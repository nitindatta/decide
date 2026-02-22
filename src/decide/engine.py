"""Simulation engine -- sampling, graph evaluation, metrics."""

from __future__ import annotations

import numpy as np

from .constraints import Constraint, check_constraints
from .metrics import compute_quantiles, compute_sensitivity, compute_stats
from .results import (
    OutcomeResult,
    Results,
    SensitivityEntry,
    SimulationMeta,
)
from .variables import DerivedVariable, Variable


def simulate(
    name: str,
    assumptions: dict[str, Variable],
    outcomes: dict[str, DerivedVariable],
    constraints: list[Constraint],
    n: int = 10_000,
    seed: int = 42,
) -> Results:
    """Run Monte Carlo simulation.

    1. Create seeded RNG
    2. Sample all assumptions as arrays of shape (n,)
    3. Evaluate derived/outcome expressions
    4. Compute metrics per outcome
    5. Check constraints
    6. Return Results
    """
    rng = np.random.default_rng(seed)

    # Walk the graph to collect any constant Variables not in assumptions
    all_assumptions = dict(assumptions)
    visited: set[int] = set()
    for expr in outcomes.values():
        _collect_variables(expr, all_assumptions, visited)
    for c in constraints:
        _collect_variables(c.expression, all_assumptions, visited)

    # Sample all assumptions
    samples: dict[str, np.ndarray] = {}
    for var_name, var in all_assumptions.items():
        samples[var_name] = var.distribution.sample(rng, n)

    # Filter to only real assumptions (not internal constants)
    assumption_samples = {
        k: v for k, v in samples.items() if not k.startswith("_const_")
    }

    # Evaluate outcomes and compute metrics
    outcome_results = []
    sensitivity_entries = []

    for outcome_name, expr in outcomes.items():
        outcome_values = expr.evaluate(samples)
        samples[outcome_name] = outcome_values

        stats = compute_stats(outcome_values)
        quantiles = compute_quantiles(outcome_values)

        outcome_results.append(OutcomeResult(
            name=outcome_name,
            mean=stats["mean"],
            std=stats["std"],
            min=stats["min"],
            max=stats["max"],
            quantiles=quantiles,
        ))

        # Sensitivity for this outcome
        sens = compute_sensitivity(assumption_samples, outcome_values)
        for assumption_name, rho in sens:
            sensitivity_entries.append(SensitivityEntry(
                assumption=assumption_name,
                outcome=outcome_name,
                rho=rho,
            ))

    # Check constraints
    constraint_results = check_constraints(constraints, samples)

    return Results(
        meta=SimulationMeta(decision_name=name, n=n, seed=seed),
        outcomes=outcome_results,
        sensitivity=sensitivity_entries,
        constraints=constraint_results,
    )


def _collect_variables(
    node: Variable | DerivedVariable,
    assumptions: dict[str, Variable],
    visited: set[int],
) -> None:
    """Walk the computation graph and collect any Variable nodes not yet in assumptions."""
    node_id = id(node)
    if node_id in visited:
        return
    visited.add(node_id)
    if isinstance(node, Variable):
        if node.name not in assumptions:
            assumptions[node.name] = node
    elif isinstance(node, DerivedVariable):
        for operand in node.operands:
            _collect_variables(operand, assumptions, visited)
