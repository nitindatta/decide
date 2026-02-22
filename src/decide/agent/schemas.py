"""Anthropic tool schemas for DECIDE agent tools."""

TOOL_SCHEMAS = [
    {
        "name": "generate_spec",
        "description": (
            "Write a Python decision spec to disk using the DECIDE DSL. "
            "Call this to create a new spec from scratch."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "description": "Output file path, e.g. 'hire_vs_outsource.py'",
                },
                "code": {
                    "type": "string",
                    "description": "Complete Python spec using the DECIDE DSL.",
                },
            },
            "required": ["filename", "code"],
        },
    },
    {
        "name": "lint_spec",
        "description": (
            "Validate a decision spec file. Checks for errors (no outcome, bad params) "
            "and warnings (missing units, unused assumptions). Always lint before running."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "spec_path": {
                    "type": "string",
                    "description": "Path to the .py spec file to lint.",
                },
            },
            "required": ["spec_path"],
        },
    },
    {
        "name": "run_simulation",
        "description": (
            "Execute Monte Carlo simulation on a spec file. "
            "Returns outcomes (mean, P10/P50/P90), sensitivity ranking (Spearman rho), "
            "and constraint violation rates."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "spec_path": {
                    "type": "string",
                    "description": "Path to the .py spec file to simulate.",
                },
                "n": {
                    "type": "integer",
                    "description": "Number of simulation trials. Default 10000.",
                    "default": 10000,
                },
                "seed": {
                    "type": "integer",
                    "description": "Random seed for reproducibility. Default 42.",
                    "default": 42,
                },
                "out": {
                    "type": "string",
                    "description": "Optional path to write results JSON file.",
                },
            },
            "required": ["spec_path"],
        },
    },
    {
        "name": "read_results",
        "description": "Read a saved results JSON file and return its contents.",
        "input_schema": {
            "type": "object",
            "properties": {
                "results_path": {
                    "type": "string",
                    "description": "Path to the results JSON file.",
                },
            },
            "required": ["results_path"],
        },
    },
    {
        "name": "diff_specs",
        "description": (
            "Run two specs with the same seed and compare outcomes side by side. "
            "Returns per-outcome deltas between spec A and spec B."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "spec_a": {
                    "type": "string",
                    "description": "Path to the first spec file.",
                },
                "spec_b": {
                    "type": "string",
                    "description": "Path to the second spec file.",
                },
                "n": {
                    "type": "integer",
                    "description": "Number of simulation trials. Default 10000.",
                    "default": 10000,
                },
                "seed": {
                    "type": "integer",
                    "description": "Random seed. Default 42.",
                    "default": 42,
                },
            },
            "required": ["spec_a", "spec_b"],
        },
    },
    {
        "name": "edit_spec",
        "description": (
            "Overwrite a spec file with updated code. "
            "Use this to fix lint errors or adjust assumptions after user feedback."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "description": "Path to the spec file to update.",
                },
                "code": {
                    "type": "string",
                    "description": "New complete Python spec.",
                },
            },
            "required": ["filename", "code"],
        },
    },
    {
        "name": "explain_results",
        "description": (
            "Return a structured summary of results for narration. "
            "Includes median outcomes, P10/P90 range, and top sensitivity drivers."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "results_path": {
                    "type": "string",
                    "description": "Path to the results JSON file.",
                },
            },
            "required": ["results_path"],
        },
    },
    {
        "name": "calibrate",
        "description": "Compare simulation predictions against actual outcomes (stub).",
        "input_schema": {
            "type": "object",
            "properties": {
                "spec_path": {
                    "type": "string",
                    "description": "Path to the spec file.",
                },
                "actuals_path": {
                    "type": "string",
                    "description": "Path to actuals JSON file.",
                },
            },
            "required": ["spec_path", "actuals_path"],
        },
    },
]
