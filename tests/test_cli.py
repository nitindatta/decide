"""Tests for CLI commands."""

import json
import tempfile
from pathlib import Path

from typer.testing import CliRunner

from decide.cli import app

runner = CliRunner()


def _example_path(name: str) -> str:
    return str(Path(__file__).parent.parent / "examples" / name)


class TestRunCommand:
    def test_run_market_expansion(self):
        result = runner.invoke(app, ["run", _example_path("market_expansion.py"), "--seed", "42"])
        assert result.exit_code == 0
        assert "DECIDE: Expand to new market" in result.output
        assert "net_profit_year1" in result.output

    def test_run_with_json_output(self):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            out_path = f.name
        result = runner.invoke(app, [
            "run", _example_path("market_expansion.py"),
            "--seed", "42", "--out", out_path,
        ])
        assert result.exit_code == 0
        data = json.loads(Path(out_path).read_text())
        assert data["meta"]["decision_name"] == "Expand to new market"
        assert len(data["outcomes"]) > 0

    def test_run_nonexistent_file(self):
        result = runner.invoke(app, ["run", "nonexistent.py"])
        assert result.exit_code == 1


class TestLintCommand:
    def test_lint_passes(self):
        result = runner.invoke(app, ["lint", _example_path("market_expansion.py")])
        assert result.exit_code == 0
        assert "Lint passed" in result.output

    def test_lint_bad_file(self):
        result = runner.invoke(app, ["lint", "nonexistent.py"])
        assert result.exit_code == 1


class TestDiffCommand:
    def test_diff_two_specs(self):
        result = runner.invoke(app, [
            "diff",
            _example_path("hire_vs_outsource.py"),
            _example_path("build_vs_buy.py"),
            "--seed", "42",
        ])
        assert result.exit_code == 0
        assert "DECIDE Diff" in result.output
        assert "Outcome Comparison" in result.output


class TestReportCommand:
    def test_report_from_json(self):
        # First generate JSON
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            out_path = f.name
        runner.invoke(app, [
            "run", _example_path("market_expansion.py"),
            "--seed", "42", "--out", out_path,
        ])
        result = runner.invoke(app, ["report", out_path])
        assert result.exit_code == 0
        assert "net_profit_year1" in result.output


class TestCalibrateCommand:
    def test_calibrate_stub(self):
        result = runner.invoke(app, [
            "calibrate", _example_path("market_expansion.py"), "actuals.json",
        ])
        assert result.exit_code == 0
        assert "not yet implemented" in result.output
