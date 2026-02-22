"""Tests for spec linting."""

import tempfile
from pathlib import Path

from decide.lint import lint_spec


def _write_spec(code: str) -> str:
    """Write a spec to a temp file and return the path."""
    f = tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False)
    f.write(code)
    f.close()
    return f.name


class TestLintSpec:
    def test_valid_spec(self):
        path = _write_spec("""
from decide import Decision, uniform
d = Decision("test")
x = d.assume("x", uniform(1, 10), unit="items", notes="test var")
d.outcome("result", x * 2)
""")
        result = lint_spec(path)
        assert result.ok
        assert len(result.errors) == 0

    def test_missing_outcome(self):
        path = _write_spec("""
from decide import Decision, uniform
d = Decision("test")
x = d.assume("x", uniform(1, 10))
""")
        result = lint_spec(path)
        assert not result.ok
        assert any("No outcomes" in e for e in result.errors)

    def test_unused_assumption_warning(self):
        path = _write_spec("""
from decide import Decision, uniform
d = Decision("test")
x = d.assume("x", uniform(1, 10), unit="u", notes="n")
y = d.assume("y", uniform(1, 10), unit="u", notes="n")
d.outcome("result", x * 2)
""")
        result = lint_spec(path)
        assert result.ok
        assert any("Unused assumption" in w and "y" in w for w in result.warnings)

    def test_missing_unit_warning(self):
        path = _write_spec("""
from decide import Decision, uniform
d = Decision("test")
x = d.assume("x", uniform(1, 10), notes="n")
d.outcome("result", x * 2)
""")
        result = lint_spec(path)
        assert any("Missing unit" in w for w in result.warnings)

    def test_missing_notes_warning(self):
        path = _write_spec("""
from decide import Decision, uniform
d = Decision("test")
x = d.assume("x", uniform(1, 10), unit="u")
d.outcome("result", x * 2)
""")
        result = lint_spec(path)
        assert any("Missing notes" in w for w in result.warnings)

    def test_file_not_found(self):
        result = lint_spec("/nonexistent/spec.py")
        assert not result.ok
        assert any("not found" in e for e in result.errors)

    def test_syntax_error(self):
        path = _write_spec("def broken(")
        result = lint_spec(path)
        assert not result.ok
        assert any("Error executing" in e for e in result.errors)

    def test_no_decision_object(self):
        path = _write_spec("x = 42")
        result = lint_spec(path)
        assert not result.ok
        assert any("No Decision" in e for e in result.errors)
