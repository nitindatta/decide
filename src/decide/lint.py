"""Spec linting and validation."""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass, field
from pathlib import Path

from .decision import Decision
from .variables import DerivedVariable, Variable


@dataclass
class LintResult:
    """Result of linting a spec file."""

    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0

    def summary(self) -> str:
        lines = []
        for e in self.errors:
            lines.append(f"  ERROR: {e}")
        for w in self.warnings:
            lines.append(f"  WARNING: {w}")
        if not lines:
            lines.append("  No issues found.")
        return "\n".join(lines)


def lint_spec(spec_path: str) -> LintResult:
    """Lint a decision spec file.

    Checks:
    - File exists and is valid Python
    - Contains a Decision object
    - Has at least one outcome
    - Distribution parameters are valid (caught at construction time)
    - Warns on unused assumptions, missing units, missing notes
    """
    result = LintResult()
    path = Path(spec_path)

    if not path.exists():
        result.errors.append(f"File not found: {spec_path}")
        return result

    if not path.suffix == ".py":
        result.errors.append(f"Spec must be a .py file, got: {path.suffix}")
        return result

    # Try to import the spec
    decision = _load_decision(path, result)
    if decision is None:
        return result

    # Check: at least one outcome
    if not decision.outcomes:
        result.errors.append("No outcomes defined. Use d.outcome() to register at least one.")

    # Check: unused assumptions
    used_vars = _collect_used_variables(decision)
    for name in decision.assumptions:
        if name not in used_vars:
            result.warnings.append(f"Unused assumption: {name!r}")

    # Check: missing units
    for name, var in decision.assumptions.items():
        if var.unit is None:
            result.warnings.append(f"Missing unit on assumption: {name!r}")

    # Check: missing notes
    for name, var in decision.assumptions.items():
        if var.notes is None:
            result.warnings.append(f"Missing notes on assumption: {name!r}")

    return result


def _load_decision(path: Path, result: LintResult) -> Decision | None:
    """Import a spec file and find the Decision object."""
    module_name = f"_decide_lint_{path.stem}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        result.errors.append(f"Cannot load module from: {path}")
        return None

    module = importlib.util.module_from_spec(spec)
    try:
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
    except Exception as e:
        result.errors.append(f"Error executing spec: {type(e).__name__}: {e}")
        return None
    finally:
        sys.modules.pop(module_name, None)

    # Find Decision objects in module
    decisions = [
        v for v in vars(module).values()
        if isinstance(v, Decision)
    ]

    if not decisions:
        result.errors.append("No Decision object found in spec.")
        return None

    return decisions[0]


def _collect_used_variables(decision: Decision) -> set[str]:
    """Walk all outcome and constraint expressions to find used assumption names."""
    used: set[str] = set()
    nodes: list[DerivedVariable] = list(decision.outcomes.values())
    nodes.extend(c.expression for c in decision._constraints)
    nodes.extend(decision.derived.values())
    visited: set[int] = set()
    for node in nodes:
        _walk_node(node, used, visited)
    return used


def _walk_node(
    node: Variable | DerivedVariable,
    used: set[str],
    visited: set[int],
) -> None:
    node_id = id(node)
    if node_id in visited:
        return
    visited.add(node_id)
    if isinstance(node, Variable):
        used.add(node.name)
    elif isinstance(node, DerivedVariable):
        for operand in node.operands:
            _walk_node(operand, used, visited)
