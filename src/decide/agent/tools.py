"""Agent tool implementations -- wrap the DECIDE engine for Claude to call."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

from ..decision import Decision
from ..lint import lint_spec as _lint_spec
from ..report import render
from ..results import Results


# ── Tool: generate_spec ───────────────────────────────────────────────────────

def generate_spec(filename: str, code: str) -> dict:
    """Write a Python decision spec to disk.

    Args:
        filename: Output file path (e.g. "hire_vs_outsource.py")
        code: Complete Python spec using the DECIDE DSL

    Returns:
        {"ok": True, "path": filename} or {"ok": False, "error": ...}
    """
    try:
        path = Path(filename)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(code)
        return {"ok": True, "path": str(path.resolve())}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ── Tool: lint_spec ───────────────────────────────────────────────────────────

def lint_spec(spec_path: str) -> dict:
    """Validate a decision spec file.

    Args:
        spec_path: Path to a .py spec file

    Returns:
        {"ok": bool, "errors": [...], "warnings": [...]}
    """
    result = _lint_spec(spec_path)
    return {
        "ok": result.ok,
        "errors": result.errors,
        "warnings": result.warnings,
    }


# ── Tool: run_simulation ──────────────────────────────────────────────────────

def run_simulation(
    spec_path: str,
    n: int = 10_000,
    seed: int = 42,
    out: str | None = None,
) -> dict:
    """Execute Monte Carlo simulation on a spec file.

    Args:
        spec_path: Path to a .py spec file
        n: Number of simulation trials (default 10000)
        seed: Random seed for reproducibility (default 42)
        out: Optional path to write results JSON

    Returns:
        Full results dict or {"ok": False, "error": ...}
    """
    decision = _load_decision(spec_path)
    if isinstance(decision, dict):
        return decision  # error dict

    results = decision.run(n=n, seed=seed)

    if out:
        Path(out).write_text(results.to_json())

    return {"ok": True, "results": results.to_dict()}


# ── Tool: read_results ────────────────────────────────────────────────────────

def read_results(results_path: str) -> dict:
    """Read a results JSON file.

    Args:
        results_path: Path to results JSON file

    Returns:
        Results dict or {"ok": False, "error": ...}
    """
    path = Path(results_path)
    if not path.exists():
        return {"ok": False, "error": f"File not found: {results_path}"}
    try:
        data = json.loads(path.read_text())
        return {"ok": True, "results": data}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ── Tool: diff_specs ──────────────────────────────────────────────────────────

def diff_specs(
    spec_a: str,
    spec_b: str,
    n: int = 10_000,
    seed: int = 42,
) -> dict:
    """Run two specs and compare outcomes side by side.

    Args:
        spec_a: Path to first spec
        spec_b: Path to second spec
        n: Simulation trials
        seed: Random seed

    Returns:
        {"ok": True, "a": {...}, "b": {...}, "deltas": [...]} or error
    """
    decision_a = _load_decision(spec_a)
    if isinstance(decision_a, dict):
        return decision_a

    decision_b = _load_decision(spec_b)
    if isinstance(decision_b, dict):
        return decision_b

    results_a = decision_a.run(n=n, seed=seed)
    results_b = decision_b.run(n=n, seed=seed)

    outcomes_a = {o.name: o for o in results_a.outcomes}
    outcomes_b = {o.name: o for o in results_b.outcomes}
    all_names = list(dict.fromkeys(list(outcomes_a) + list(outcomes_b)))

    deltas = []
    for name in all_names:
        oa = outcomes_a.get(name)
        ob = outcomes_b.get(name)
        entry = {"outcome": name}
        if oa:
            entry["a"] = {
                "mean": oa.mean,
                "P10": oa.quantiles.get("P10"),
                "P50": oa.quantiles.get("P50"),
                "P90": oa.quantiles.get("P90"),
            }
        if ob:
            entry["b"] = {
                "mean": ob.mean,
                "P10": ob.quantiles.get("P10"),
                "P50": ob.quantiles.get("P50"),
                "P90": ob.quantiles.get("P90"),
            }
        if oa and ob:
            entry["delta_mean"] = ob.mean - oa.mean
            entry["delta_P50"] = (ob.quantiles.get("P50") or 0) - (oa.quantiles.get("P50") or 0)
        deltas.append(entry)

    return {
        "ok": True,
        "a": {"name": decision_a.name, "results": results_a.to_dict()},
        "b": {"name": decision_b.name, "results": results_b.to_dict()},
        "deltas": deltas,
    }


# ── Tool: edit_spec ───────────────────────────────────────────────────────────

def edit_spec(filename: str, code: str) -> dict:
    """Overwrite a spec file with updated code.

    Args:
        filename: Path to the spec file to update
        code: New complete Python spec

    Returns:
        {"ok": True} or {"ok": False, "error": ...}
    """
    return generate_spec(filename, code)


# ── Tool: explain_results ─────────────────────────────────────────────────────

def explain_results(results_path: str) -> dict:
    """Return structured results data for the agent to narrate.

    Args:
        results_path: Path to results JSON file

    Returns:
        Structured summary dict with outcomes and sensitivity
    """
    data = read_results(results_path)
    if not data.get("ok"):
        return data

    results = data["results"]
    outcomes = results.get("outcomes", [])
    sensitivity = results.get("sensitivity", [])
    constraints = results.get("constraints", [])

    # Build a narrative-friendly summary
    summary = {
        "decision": results["meta"]["decision_name"],
        "n": results["meta"]["n"],
        "outcomes": [
            {
                "name": o["name"],
                "median": o["quantiles"].get("P50"),
                "p10": o["quantiles"].get("P10"),
                "p90": o["quantiles"].get("P90"),
                "mean": o["mean"],
                "std": o["std"],
            }
            for o in outcomes
        ],
        "top_drivers": {},
        "constraints": [
            {
                "name": c["name"],
                "severity": c["severity"],
                "violation_rate_pct": round(c["violation_rate"] * 100, 1),
            }
            for c in constraints
        ],
    }

    # Top 3 drivers per outcome
    seen = set()
    for s in sensitivity:
        outcome = s["outcome"]
        if outcome not in summary["top_drivers"]:
            summary["top_drivers"][outcome] = []
        if len(summary["top_drivers"][outcome]) < 3:
            summary["top_drivers"][outcome].append({
                "assumption": s["assumption"],
                "rho": round(s["rho"], 3),
            })

    return {"ok": True, "summary": summary}


# ── Tool: calibrate ───────────────────────────────────────────────────────────

def calibrate(spec_path: str, actuals_path: str) -> dict:
    """Compare simulation predictions against actual outcomes (stub).

    Args:
        spec_path: Path to spec file
        actuals_path: Path to actuals JSON

    Returns:
        Stub response
    """
    return {
        "ok": True,
        "message": "Calibrate is not yet implemented.",
        "spec": spec_path,
        "actuals": actuals_path,
    }


# ── Shared helper ─────────────────────────────────────────────────────────────

def _load_decision(spec_path: str) -> Decision | dict:
    """Import a spec file and return the Decision object, or an error dict."""
    path = Path(spec_path)
    if not path.exists():
        return {"ok": False, "error": f"File not found: {spec_path}"}

    module_name = f"_decide_agent_{path.stem}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        return {"ok": False, "error": f"Cannot load: {path}"}

    module = importlib.util.module_from_spec(spec)
    try:
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
    finally:
        sys.modules.pop(module_name, None)

    decisions = [v for v in vars(module).values() if isinstance(v, Decision)]
    if not decisions:
        return {"ok": False, "error": "No Decision object found in spec."}

    return decisions[0]


# ── Tool registry for the agent loop ─────────────────────────────────────────

TOOL_IMPLEMENTATIONS = {
    "generate_spec": generate_spec,
    "lint_spec": lint_spec,
    "run_simulation": run_simulation,
    "read_results": read_results,
    "diff_specs": diff_specs,
    "edit_spec": edit_spec,
    "explain_results": explain_results,
    "calibrate": calibrate,
}
