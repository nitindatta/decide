"""Output rendering: terminal (Rich), JSON, Markdown."""

from __future__ import annotations

import json
from pathlib import Path

from rich.console import Console
from rich.table import Table

from .results import Results
from .variables import Variable


def render(
    results: Results,
    assumptions: dict[str, Variable] | None = None,
    format: str = "terminal",
    output_path: str | None = None,
) -> str | None:
    """Render results in the specified format.

    Args:
        results: Simulation results.
        assumptions: Original assumption variables (for descriptions).
        format: "terminal", "json", or "markdown".
        output_path: File path for json/markdown output.

    Returns:
        Rendered string for json/markdown, None for terminal.
    """
    if format == "terminal":
        _render_terminal(results, assumptions)
        return None
    elif format == "json":
        text = results.to_json(indent=2)
        if output_path:
            Path(output_path).write_text(text)
        return text
    elif format == "markdown":
        text = _render_markdown(results, assumptions)
        if output_path:
            Path(output_path).write_text(text)
        return text
    else:
        raise ValueError(f"Unknown format: {format!r}")


def _fmt(value: float) -> str:
    """Format a number for display: use K/M suffixes for large values."""
    abs_v = abs(value)
    if abs_v >= 1_000_000:
        return f"{value / 1_000_000:,.1f}M"
    if abs_v >= 1_000:
        return f"{value / 1_000:,.1f}K"
    if abs_v >= 1:
        return f"{value:,.2f}"
    if abs_v >= 0.001:
        return f"{value:.4f}"
    return f"{value:.2e}"


def _render_terminal(results: Results, assumptions: dict[str, Variable] | None) -> None:
    console = Console()
    console.print()
    console.print(f"[bold]DECIDE: {results.meta.decision_name}[/bold]")
    console.print(f"Simulations: {results.meta.n:,}  Seed: {results.meta.seed}")
    console.print()

    # Assumptions table
    if assumptions:
        table = Table(title="Assumptions")
        table.add_column("Name", style="cyan")
        table.add_column("Distribution")
        table.add_column("Unit")
        for name, var in assumptions.items():
            table.add_row(name, var.distribution.describe(), var.unit or "-")
        console.print(table)
        console.print()

    # Outcomes table
    table = Table(title="Outcomes")
    table.add_column("Outcome", style="cyan", no_wrap=True)
    table.add_column("Mean", justify="right", no_wrap=True)
    table.add_column("Std", justify="right", no_wrap=True)
    table.add_column("P10", justify="right", no_wrap=True)
    table.add_column("P50", justify="right", no_wrap=True)
    table.add_column("P90", justify="right", no_wrap=True)
    for o in results.outcomes:
        table.add_row(
            o.name,
            _fmt(o.mean),
            _fmt(o.std),
            _fmt(o.quantiles.get("P10", 0)),
            _fmt(o.quantiles.get("P50", 0)),
            _fmt(o.quantiles.get("P90", 0)),
        )
    console.print(table)
    console.print()

    # Sensitivity table (group by outcome)
    if results.sensitivity:
        seen_outcomes: set[str] = set()
        for entry in results.sensitivity:
            if entry.outcome not in seen_outcomes:
                seen_outcomes.add(entry.outcome)
                table = Table(title=f"Sensitivity: {entry.outcome}")
                table.add_column("Assumption", style="cyan")
                table.add_column("Spearman rho", justify="right")
                table.add_column("Impact", justify="right")
                entries = [e for e in results.sensitivity if e.outcome == entry.outcome]
                for e in entries:
                    bar_len = int(abs(e.rho) * 20)
                    bar = "#" * bar_len
                    table.add_row(e.assumption, f"{e.rho:+.4f}", bar)
                console.print(table)
                console.print()

    # Constraints table
    if results.constraints:
        table = Table(title="Constraints")
        table.add_column("Constraint", style="cyan")
        table.add_column("Severity")
        table.add_column("Violation Rate", justify="right")
        table.add_column("Status")
        for c in results.constraints:
            pct = f"{c.violation_rate * 100:.1f}%"
            status = "[green]OK[/green]" if c.violation_rate == 0 else (
                "[red]VIOLATED[/red]" if c.severity == "critical" and c.violation_rate > 0
                else "[yellow]WARNING[/yellow]"
            )
            table.add_row(c.name, c.severity, pct, status)
        console.print(table)
        console.print()


def _render_markdown(results: Results, assumptions: dict[str, Variable] | None) -> str:
    lines = []
    lines.append(f"# DECIDE: {results.meta.decision_name}")
    lines.append(f"\nSimulations: {results.meta.n:,} | Seed: {results.meta.seed}")

    if assumptions:
        lines.append("\n## Assumptions\n")
        lines.append("| Name | Distribution | Unit |")
        lines.append("|------|-------------|------|")
        for name, var in assumptions.items():
            lines.append(f"| {name} | {var.distribution.describe()} | {var.unit or '-'} |")

    lines.append("\n## Outcomes\n")
    lines.append("| Outcome | Mean | Std | P10 | P50 | P90 |")
    lines.append("|---------|------|-----|-----|-----|-----|")
    for o in results.outcomes:
        lines.append(
            f"| {o.name} | {o.mean:,.2f} | {o.std:,.2f} | "
            f"{o.quantiles.get('P10', 0):,.2f} | {o.quantiles.get('P50', 0):,.2f} | "
            f"{o.quantiles.get('P90', 0):,.2f} |"
        )

    if results.sensitivity:
        lines.append("\n## Sensitivity\n")
        lines.append("| Assumption | Outcome | Spearman rho |")
        lines.append("|-----------|---------|-------------|")
        for e in results.sensitivity:
            lines.append(f"| {e.assumption} | {e.outcome} | {e.rho:+.4f} |")

    if results.constraints:
        lines.append("\n## Constraints\n")
        lines.append("| Constraint | Severity | Violation Rate |")
        lines.append("|-----------|----------|---------------|")
        for c in results.constraints:
            lines.append(f"| {c.name} | {c.severity} | {c.violation_rate * 100:.1f}% |")

    lines.append("")
    return "\n".join(lines)
