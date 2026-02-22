"""Tests for agent tool schemas."""

from decide.agent.schemas import TOOL_SCHEMAS


class TestToolSchemas:
    def test_all_tools_have_schemas(self):
        expected = {
            "generate_spec", "lint_spec", "run_simulation", "read_results",
            "diff_specs", "edit_spec", "explain_results", "calibrate",
        }
        names = {s["name"] for s in TOOL_SCHEMAS}
        assert names == expected

    def test_each_schema_has_required_fields(self):
        for schema in TOOL_SCHEMAS:
            assert "name" in schema, f"Missing 'name' in {schema}"
            assert "description" in schema, f"Missing 'description' in {schema['name']}"
            assert "input_schema" in schema, f"Missing 'input_schema' in {schema['name']}"
            assert schema["input_schema"]["type"] == "object"
            assert "properties" in schema["input_schema"]

    def test_required_params_are_declared(self):
        for schema in TOOL_SCHEMAS:
            props = schema["input_schema"].get("properties", {})
            required = schema["input_schema"].get("required", [])
            for param in required:
                assert param in props, (
                    f"Required param '{param}' not in properties of '{schema['name']}'"
                )

    def test_generate_spec_requires_filename_and_code(self):
        schema = next(s for s in TOOL_SCHEMAS if s["name"] == "generate_spec")
        assert "filename" in schema["input_schema"]["required"]
        assert "code" in schema["input_schema"]["required"]

    def test_run_simulation_requires_spec_path(self):
        schema = next(s for s in TOOL_SCHEMAS if s["name"] == "run_simulation")
        assert "spec_path" in schema["input_schema"]["required"]

    def test_diff_specs_requires_both_paths(self):
        schema = next(s for s in TOOL_SCHEMAS if s["name"] == "diff_specs")
        assert "spec_a" in schema["input_schema"]["required"]
        assert "spec_b" in schema["input_schema"]["required"]

    def test_optional_params_not_in_required(self):
        schema = next(s for s in TOOL_SCHEMAS if s["name"] == "run_simulation")
        required = schema["input_schema"].get("required", [])
        assert "n" not in required
        assert "seed" not in required
        assert "out" not in required
