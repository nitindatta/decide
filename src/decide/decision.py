"""Decision class -- the main DSL entry point."""

from __future__ import annotations

from .constraints import Constraint
from .distributions import Distribution
from .engine import simulate
from .report import render
from .results import Results
from .variables import DerivedVariable, Variable


class Decision:
    """A decision to simulate.

    Usage:
        d = Decision("Expand to new market")
        size = d.assume("market_size", uniform(10_000, 50_000), unit="users")
        rate = d.assume("conversion_rate", triangular(0.01, 0.03, 0.08))
        revenue = d.derive("revenue", size * rate * 49)
        d.outcome("net_profit", revenue - 100_000)
        d.constraint("profitable", revenue > 100_000, severity="critical")
        results = d.run(n=20_000, seed=42)
        d.report(results)
    """

    def __init__(self, name: str) -> None:
        self.name = name
        self.assumptions: dict[str, Variable] = {}
        self.derived: dict[str, DerivedVariable] = {}
        self.outcomes: dict[str, DerivedVariable] = {}
        self._constraints: list[Constraint] = []

    def assume(
        self,
        name: str,
        distribution: Distribution,
        unit: str | None = None,
        notes: str | None = None,
    ) -> Variable:
        """Declare an assumption with a probability distribution."""
        if name in self.assumptions:
            raise ValueError(f"Assumption {name!r} already defined")
        var = Variable(name, distribution, unit=unit, notes=notes)
        self.assumptions[name] = var
        return var

    def derive(self, name: str, expr: Variable | DerivedVariable) -> DerivedVariable:
        """Name an intermediate computed variable."""
        expr = self._ensure_derived(expr)
        expr.name = name
        self.derived[name] = expr
        return expr

    def outcome(self, name: str, expr: Variable | DerivedVariable) -> None:
        """Register an outcome to track."""
        expr = self._ensure_derived(expr)
        expr.name = name
        self.outcomes[name] = expr

    def constraint(
        self,
        name: str,
        expr: Variable | DerivedVariable,
        severity: str = "warning",
    ) -> None:
        """Register a constraint to check."""
        expr = self._ensure_derived(expr)
        self._constraints.append(Constraint(name, expr, severity))

    def run(self, n: int = 10_000, seed: int = 42) -> Results:
        """Run Monte Carlo simulation and return results."""
        # Collect all assumptions including internal constants from the graph
        all_assumptions = dict(self.assumptions)
        self._collect_constants(all_assumptions)
        return simulate(self.name, all_assumptions, self.outcomes, self._constraints, n, seed)

    def report(self, results: Results, format: str = "terminal") -> str | None:
        """Render results. Returns string for json/markdown, prints for terminal."""
        return render(results, self.assumptions, format)

    @staticmethod
    def _ensure_derived(expr: Variable | DerivedVariable) -> DerivedVariable:
        """Wrap a raw Variable in an identity DerivedVariable if needed."""
        if isinstance(expr, DerivedVariable):
            return expr
        if isinstance(expr, Variable):
            from .distributions import Fixed
            return DerivedVariable("add", [expr, Variable("_const_0", Fixed(0))])
        raise TypeError(f"Expected Variable or DerivedVariable, got {type(expr).__name__}")

    def _collect_constants(self, assumptions: dict[str, Variable]) -> None:
        """Walk the computation graph and collect any constant Variables."""
        visited: set[int] = set()
        nodes = list(self.outcomes.values()) + list(self.derived.values())
        nodes.extend(c.expression for c in self._constraints)
        for node in nodes:
            self._walk(node, assumptions, visited)

    def _walk(
        self,
        node: Variable | DerivedVariable,
        assumptions: dict[str, Variable],
        visited: set[int],
    ) -> None:
        node_id = id(node)
        if node_id in visited:
            return
        visited.add(node_id)
        if isinstance(node, Variable):
            if node.name not in assumptions:
                assumptions[node.name] = node
        elif isinstance(node, DerivedVariable):
            for operand in node.operands:
                self._walk(operand, assumptions, visited)
