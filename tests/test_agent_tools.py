"""Tests for agent tool implementations."""

import json
import tempfile
from pathlib import Path

import pytest

from decide.agent.tools import (
    TOOL_IMPLEMENTATIONS,
    calibrate,
    diff_specs,
    edit_spec,
    explain_results,
    generate_spec,
    lint_spec,
    read_results,
    run_simulation,
)

EXAMPLES = Path(__file__).parent.parent / "examples"
MARKET_SPEC = str(EXAMPLES / "market_expansion.py")
HIRE_SPEC = str(EXAMPLES / "hire_vs_outsource.py")
BUILD_SPEC = str(EXAMPLES / "build_vs_buy.py")


# ── generate_spec ─────────────────────────────────────────────────────────────

class TestGenerateSpec:
    def test_writes_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = f"{tmpdir}/test.py"
            result = generate_spec(path, "x = 1")
            assert result["ok"] is True
            assert Path(path).read_text() == "x = 1"

    def test_creates_parent_dirs(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = f"{tmpdir}/nested/dir/spec.py"
            result = generate_spec(path, "x = 1")
            assert result["ok"] is True
            assert Path(path).exists()

    def test_returns_resolved_path(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = f"{tmpdir}/spec.py"
            result = generate_spec(path, "")
            assert "path" in result


# ── lint_spec ─────────────────────────────────────────────────────────────────

class TestLintSpecTool:
    def test_valid_spec_passes(self):
        result = lint_spec(MARKET_SPEC)
        assert result["ok"] is True
        assert isinstance(result["errors"], list)
        assert isinstance(result["warnings"], list)

    def test_invalid_file_fails(self):
        result = lint_spec("/nonexistent/spec.py")
        assert result["ok"] is False
        assert len(result["errors"]) > 0

    def test_broken_spec_fails(self):
        with tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False) as f:
            f.write("def broken(")
            path = f.name
        result = lint_spec(path)
        assert result["ok"] is False


# ── run_simulation ────────────────────────────────────────────────────────────

class TestRunSimulation:
    def test_runs_and_returns_results(self):
        result = run_simulation(MARKET_SPEC, n=1000, seed=42)
        assert result["ok"] is True
        assert "results" in result
        assert "outcomes" in result["results"]
        assert len(result["results"]["outcomes"]) > 0

    def test_deterministic(self):
        r1 = run_simulation(MARKET_SPEC, n=1000, seed=42)
        r2 = run_simulation(MARKET_SPEC, n=1000, seed=42)
        assert r1["results"]["outcomes"][0]["mean"] == r2["results"]["outcomes"][0]["mean"]

    def test_writes_json_file(self):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            out_path = f.name
        result = run_simulation(MARKET_SPEC, n=500, seed=42, out=out_path)
        assert result["ok"] is True
        data = json.loads(Path(out_path).read_text())
        assert "outcomes" in data

    def test_nonexistent_spec_fails(self):
        result = run_simulation("/no/such/file.py")
        assert result["ok"] is False
        assert "error" in result


# ── read_results ──────────────────────────────────────────────────────────────

class TestReadResults:
    def test_reads_valid_json(self):
        with tempfile.NamedTemporaryFile(suffix=".json", mode="w", delete=False) as f:
            # Write a valid results file first
            sim = run_simulation(MARKET_SPEC, n=500, seed=42, out=f.name)
            path = f.name
        result = read_results(path)
        assert result["ok"] is True
        assert "results" in result

    def test_nonexistent_file_fails(self):
        result = read_results("/no/such/results.json")
        assert result["ok"] is False
        assert "error" in result


# ── diff_specs ────────────────────────────────────────────────────────────────

class TestDiffSpecs:
    def test_diffs_two_specs(self):
        result = diff_specs(HIRE_SPEC, BUILD_SPEC, n=500, seed=42)
        assert result["ok"] is True
        assert "a" in result
        assert "b" in result
        assert "deltas" in result
        assert len(result["deltas"]) > 0

    def test_delta_has_both_sides(self):
        result = diff_specs(HIRE_SPEC, BUILD_SPEC, n=500, seed=42)
        # Each delta entry has outcome name and at least one side
        for delta in result["deltas"]:
            assert "outcome" in delta
            assert "a" in delta or "b" in delta

    def test_nonexistent_spec_fails(self):
        result = diff_specs("/no/such.py", BUILD_SPEC)
        assert result["ok"] is False


# ── edit_spec ─────────────────────────────────────────────────────────────────

class TestEditSpec:
    def test_overwrites_file(self):
        with tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False) as f:
            f.write("original")
            path = f.name
        result = edit_spec(path, "updated")
        assert result["ok"] is True
        assert Path(path).read_text() == "updated"


# ── explain_results ───────────────────────────────────────────────────────────

class TestExplainResults:
    def test_returns_summary(self):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            run_simulation(MARKET_SPEC, n=1000, seed=42, out=f.name)
            path = f.name
        result = explain_results(path)
        assert result["ok"] is True
        assert "summary" in result
        s = result["summary"]
        assert "decision" in s
        assert "outcomes" in s
        assert "top_drivers" in s
        assert "constraints" in s

    def test_outcome_has_quantiles(self):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            run_simulation(MARKET_SPEC, n=1000, seed=42, out=f.name)
            path = f.name
        result = explain_results(path)
        outcome = result["summary"]["outcomes"][0]
        assert "median" in outcome
        assert "p10" in outcome
        assert "p90" in outcome

    def test_top_drivers_per_outcome(self):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            run_simulation(MARKET_SPEC, n=1000, seed=42, out=f.name)
            path = f.name
        result = explain_results(path)
        drivers = result["summary"]["top_drivers"]
        assert len(drivers) > 0
        for outcome_name, entries in drivers.items():
            assert len(entries) <= 3
            for e in entries:
                assert "assumption" in e
                assert "rho" in e

    def test_nonexistent_file_fails(self):
        result = explain_results("/no/such/results.json")
        assert result["ok"] is False


# ── calibrate ─────────────────────────────────────────────────────────────────

class TestCalibrate:
    def test_returns_stub(self):
        result = calibrate(MARKET_SPEC, "actuals.json")
        assert result["ok"] is True
        assert "not yet implemented" in result["message"]


# ── tool registry ─────────────────────────────────────────────────────────────

class TestToolRegistry:
    def test_all_tools_registered(self):
        expected = {
            "generate_spec", "lint_spec", "run_simulation", "read_results",
            "diff_specs", "edit_spec", "explain_results", "calibrate",
        }
        assert set(TOOL_IMPLEMENTATIONS.keys()) == expected

    def test_all_tools_callable(self):
        for name, fn in TOOL_IMPLEMENTATIONS.items():
            assert callable(fn), f"{name} is not callable"
