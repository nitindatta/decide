"""Typer CLI for DECIDE."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import typer
from rich.console import Console

from .decision import Decision
from .lint import lint_spec
from .report import render
from .results import Results

app = typer.Typer(
    name="decide",
    help="DECIDE -- Decision simulation engine.",
    no_args_is_help=True,
)
console = Console()


def _load_decision_from_spec(spec_path: str) -> Decision:
    """Import a spec file, find the Decision object, and return it."""
    path = Path(spec_path)
    if not path.exists():
        console.print(f"[red]Error:[/red] File not found: {spec_path}")
        raise typer.Exit(1)

    module_name = f"_decide_cli_{path.stem}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        console.print(f"[red]Error:[/red] Cannot load module from: {path}")
        raise typer.Exit(1)

    module = importlib.util.module_from_spec(spec)
    try:
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
    except Exception as e:
        console.print(f"[red]Error executing spec:[/red] {e}")
        raise typer.Exit(1)
    finally:
        sys.modules.pop(module_name, None)

    decisions = [v for v in vars(module).values() if isinstance(v, Decision)]
    if not decisions:
        console.print("[red]Error:[/red] No Decision object found in spec.")
        raise typer.Exit(1)

    return decisions[0]


@app.command()
def run(
    spec: str = typer.Argument(help="Path to decision spec (.py)"),
    n: int = typer.Option(10_000, "--n", help="Number of simulation trials"),
    seed: int = typer.Option(42, "--seed", help="Random seed"),
    out: str | None = typer.Option(None, "--out", help="Output file (JSON)"),
) -> None:
    """Run Monte Carlo simulation on a decision spec."""
    decision = _load_decision_from_spec(spec)
    results = decision.run(n=n, seed=seed)
    decision.report(results, format="terminal")
    if out:
        text = render(results, decision.assumptions, format="json")
        Path(out).write_text(text)
        console.print(f"Results written to {out}")


@app.command()
def lint(
    spec: str = typer.Argument(help="Path to decision spec (.py)"),
) -> None:
    """Lint and validate a decision spec."""
    result = lint_spec(spec)
    if result.ok:
        console.print(f"[green]Lint passed:[/green] {spec}")
    else:
        console.print(f"[red]Lint failed:[/red] {spec}")
    console.print(result.summary())
    if not result.ok:
        raise typer.Exit(1)


@app.command()
def report(
    results_file: str = typer.Argument(help="Path to results JSON file"),
    format: str = typer.Option("terminal", "--format", help="Output format: terminal, markdown"),
    out: str | None = typer.Option(None, "--out", help="Output file path"),
) -> None:
    """Render a results JSON file."""
    path = Path(results_file)
    if not path.exists():
        console.print(f"[red]Error:[/red] File not found: {results_file}")
        raise typer.Exit(1)

    data = json.loads(path.read_text())
    results = Results.model_validate(data)
    output = render(results, format=format, output_path=out)
    if output and not out:
        console.print(output)


@app.command()
def diff(
    spec_a: str = typer.Argument(help="Path to first spec (.py)"),
    spec_b: str = typer.Argument(help="Path to second spec (.py)"),
    n: int = typer.Option(10_000, "--n", help="Number of simulation trials"),
    seed: int = typer.Option(42, "--seed", help="Random seed"),
) -> None:
    """Compare two decision specs side by side."""
    from rich.table import Table

    decision_a = _load_decision_from_spec(spec_a)
    decision_b = _load_decision_from_spec(spec_b)

    results_a = decision_a.run(n=n, seed=seed)
    results_b = decision_b.run(n=n, seed=seed)

    console.print()
    console.print("[bold]DECIDE Diff[/bold]")
    console.print(f"  A: {decision_a.name}")
    console.print(f"  B: {decision_b.name}")
    console.print(f"  Simulations: {n:,}  Seed: {seed}")
    console.print()

    # Outcomes comparison
    table = Table(title="Outcome Comparison")
    table.add_column("Outcome", style="cyan")
    table.add_column("Spec", style="dim")
    table.add_column("Mean", justify="right")
    table.add_column("P10", justify="right")
    table.add_column("P50", justify="right")
    table.add_column("P90", justify="right")

    outcomes_a = {o.name: o for o in results_a.outcomes}
    outcomes_b = {o.name: o for o in results_b.outcomes}
    all_outcome_names = list(dict.fromkeys(list(outcomes_a) + list(outcomes_b)))

    for name in all_outcome_names:
        oa = outcomes_a.get(name)
        ob = outcomes_b.get(name)
        if oa:
            table.add_row(
                name, "A",
                f"{oa.mean:,.2f}",
                f"{oa.quantiles.get('P10', 0):,.2f}",
                f"{oa.quantiles.get('P50', 0):,.2f}",
                f"{oa.quantiles.get('P90', 0):,.2f}",
            )
        if ob:
            table.add_row(
                name if not oa else "", "B",
                f"{ob.mean:,.2f}",
                f"{ob.quantiles.get('P10', 0):,.2f}",
                f"{ob.quantiles.get('P50', 0):,.2f}",
                f"{ob.quantiles.get('P90', 0):,.2f}",
            )
        if oa and ob:
            delta_mean = ob.mean - oa.mean
            delta_p50 = ob.quantiles.get("P50", 0) - oa.quantiles.get("P50", 0)
            table.add_row(
                "", "Delta",
                f"{delta_mean:+,.2f}",
                "",
                f"{delta_p50:+,.2f}",
                "",
                style="bold",
            )

    console.print(table)
    console.print()

    # Constraint comparison
    if results_a.constraints or results_b.constraints:
        table = Table(title="Constraint Comparison")
        table.add_column("Constraint", style="cyan")
        table.add_column("Spec", style="dim")
        table.add_column("Severity")
        table.add_column("Violation Rate", justify="right")

        for c in results_a.constraints:
            table.add_row(c.name, "A", c.severity, f"{c.violation_rate * 100:.1f}%")
        for c in results_b.constraints:
            table.add_row(c.name, "B", c.severity, f"{c.violation_rate * 100:.1f}%")

        console.print(table)
        console.print()


@app.command()
def calibrate(
    spec: str = typer.Argument(help="Path to decision spec (.py)"),
    actuals: str = typer.Argument(help="Path to actuals JSON file"),
) -> None:
    """Compare simulation predictions against actual outcomes (stub)."""
    console.print("[yellow]Calibrate is not yet implemented.[/yellow]")
    console.print(f"Spec: {spec}")
    console.print(f"Actuals: {actuals}")
    raise typer.Exit(0)


# ── Agent commands ────────────────────────────────────────────────────────────

agent_app = typer.Typer(
    name="agent",
    help="Claude-powered agent for decision reasoning.",
    no_args_is_help=False,
)
app.add_typer(agent_app, name="agent")


@agent_app.callback(invoke_without_command=True)
def agent_default(
    ctx: typer.Context,
    goal: str | None = typer.Option(None, "--goal", "-g", help="Initial goal to seed the session"),
    log: Path | None = typer.Option(None, "--log", "-l", help="Write session log to this file"),
) -> None:
    """Start an interactive DECIDE agent session."""
    if ctx.invoked_subcommand is not None:
        return
    try:
        from .agent.session import run_session
        run_session(goal=goal, log_path=log)
    except RuntimeError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)


@agent_app.command("explain")
def agent_explain(
    results_file: str = typer.Argument(help="Path to results JSON file"),
) -> None:
    """Agent narrates a results file in plain language."""
    try:
        from .agent.session import explain_results_session
        explain_results_session(results_path=results_file)
    except RuntimeError as e:
        console.print(f"[red]Error:[/red] {e}")
        raise typer.Exit(1)
