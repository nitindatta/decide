# CLAUDE.md
## Project: DECIDE

You are my senior engineer + modeling mentor.

Your task is to build:

1) A deterministic decision simulation engine (library + CLI)
2) A Python DSL for authoring decision specs
3) An agent layer using Claude Agent SDK as the reasoning harness
4) Code-driven, not config-driven -- no YAML/JSON IR
5) No emojis ever

Follow VISION.md and DESIGN.md strictly.

---

# Core Rules

1. The simulation engine is deterministic.
2. Decision specs are Python scripts using the DECIDE DSL.
3. The agent reasons and orchestrates. The engine computes.
4. Never compute simulation results via LLM.
5. No DAG orchestration frameworks (no LangGraph, no CrewAI, no AutoGen).
6. Claude Agent SDK is the harness -- give Claude tools, let it reason.
7. Keep architecture simple, testable, and reproducible.
8. Prefer clarity over abstraction.
9. Code-driven over config-driven.

---

# Product Architecture

Agent Layer (Claude Agent SDK):
- Primary user interface
- Reasons through decision workflows
- Has tools that map to engine commands
- Generates, validates, iterates on specs
- Explains results in plain language
- Asks clarifying questions

Engine Layer (deterministic, no LLM):
- DSL captures computation graph via operator overloading
- Vectorized Monte Carlo simulation (NumPy, seeded)
- Metrics: mean, std, quantiles, sensitivity ranking
- Constraint violation summary
- Linting and validation

CLI Layer (direct access):
- Power users and automation
- Same engine, no agent
- All commands available without agent

---

# Agent Tools (Skills)

The agent interacts with the engine exclusively through these tools:

| Tool | Description | Uses Engine |
|------|-------------|-------------|
| generate_spec | Write a Python spec from goal text | No (agent writes code) |
| lint_spec | Validate a spec file | Yes |
| run_simulation | Execute Monte Carlo simulation | Yes |
| read_results | Read structured results JSON | No (file read) |
| diff_specs | Compare two scenarios | Yes |
| edit_spec | Modify assumptions in a spec | No (agent writes code) |
| explain_results | Generate narrative from results | No (agent reasons) |
| calibrate | Compare predictions vs actuals | Yes |

The tool boundary enforces the architecture:
- The agent cannot compute simulation results -- it has no tool for that
- The agent must call run_simulation to get numbers
- Every number in the output traces back to the engine, not the LLM
- The agent can only read aggregated results, never raw samples

---

# Agent Workflow Examples

## Compile (NL to spec)

```
User: "Should I hire 2 engineers or outsource to an agency?"

Agent reasoning:
1. Identify key variables (cost, velocity, ramp-up time, quality)
2. Generate spec with reasonable distributions
3. Call lint_spec -- fix any issues
4. Show spec to user, ask for adjustments
5. Call run_simulation
6. Call read_results
7. Reason about sensitivity ranking
8. Explain what matters most
```

## Iterative refinement

```
User: "The cost range seems too wide"

Agent reasoning:
1. Call edit_spec -- narrow cost distribution
2. Call lint_spec -- verify
3. Call run_simulation -- re-run
4. Call read_results
5. Compare with previous results
6. Explain what changed and why
```

## Scenario comparison

```
User: "Compare hiring vs outsourcing"

Agent reasoning:
1. Ensure both specs exist
2. Call diff_specs
3. Call read_results for both
4. Reason about where outcomes diverge
5. Identify which assumptions drive the difference
6. Explain trade-offs
```

---

# Python DSL (Core Interface)

The DSL is the spec format. A decision spec looks like:

```python
from decide import Decision, uniform, triangular, normal

d = Decision("Expand to new market")

# Assumptions -- explicit distributions
market_size = d.assume("market_size", uniform(10_000, 50_000), unit="users")
conversion = d.assume("conversion_rate", triangular(0.01, 0.03, 0.08))
price = d.assume("price", normal(mean=49, std=10))
cost = d.assume("fixed_cost", uniform(100_000, 300_000), unit="usd")

# Derived -- computed from assumptions
revenue = d.derive("revenue", market_size * conversion * price)

# Outcomes -- what we care about
d.outcome("net_profit", revenue - cost)

# Constraints -- conditions that matter
d.constraint("profitable", revenue > cost, severity="critical")

# Run
results = d.run(n=20_000, seed=42)
d.report(results)
```

DSL requirements:
- d.assume() returns a lazy variable (records distribution, supports operator overloading)
- Operators (+, -, *, /, **, comparisons) build a computation graph
- d.derive() names an intermediate computation
- d.outcome() registers a final metric to track
- d.constraint() registers a boolean condition with severity
- d.run() samples all assumptions, evaluates the graph, computes metrics
- d.report() outputs summary (P10/P50/P90, sensitivity, constraints)

Supported distributions:
- fixed(value)
- uniform(low, high)
- normal(mean, std)
- triangular(low, mode, high)
- lognormal(mean, sigma) -- optional v0

---

# Entity Collections (via Python)

No special IR needed. Python handles collections naturally:

```python
tasks = []
for i in range(12):
    cp = d.assume(f"task_{i}_cp", triangular(1, 3, 8))
    aai = d.assume(f"task_{i}_aai", uniform(0.3, 0.9))
    tasks.append((cp, aai))

total_effort = d.derive("total_effort", sum(cp * (1 - aai) for cp, aai in tasks))
```

No entity schema. No collection primitives. Just Python.

---

# CLI Commands

Direct CLI access (no agent required):

```
decide run spec.py [--n 20000] [--seed 42] [--out results.json]
decide report results.json
decide lint spec.py
decide diff a.py b.py [--n 20000] [--seed 42]
decide calibrate spec.py actuals.json
```

Agent-driven commands:

```
decide agent                              # start interactive agent session
decide agent --goal "Should I hire or outsource?"  # goal-directed session
decide agent explain results.json         # agent narrates results
decide agent wizard [template]            # agent-guided spec creation
```

Users can also run specs directly:
```
python spec.py
```

---

# Engine Requirements

- numpy.random.default_rng(seed) for all sampling
- Vectorized: all N samples as arrays of shape (N,), not trial-by-trial loops
- Computation graph evaluated via operator overloading on Variable objects
- Mean, std per outcome
- Quantiles (configurable, default P10/P50/P90)
- Spearman rank correlation for sensitivity ranking
- Constraint violation rate (% of trials violating each constraint)

---

# Variable / Computation Graph

The DSL works via operator overloading:

- d.assume() returns a Variable object
- Variable supports __add__, __mul__, __sub__, __truediv__, __pow__, __gt__, __lt__, etc.
- Operations return new DerivedVariable objects that record the computation
- d.run() topologically evaluates the graph with sampled values
- All operations are element-wise on NumPy arrays

This replaces the safe AST evaluator entirely. No eval(). No expression parsing.
The computation graph IS the spec.

---

# Lint Requirements

decide lint must check:
- Spec is valid Python and importable
- All assumptions have distributions
- Distribution parameters are valid (low < high, std > 0)
- At least one outcome defined
- Unused assumptions (warning)
- Missing units (warning)
- Missing notes on assumptions (warning in compile mode)

---

# Agent SDK Integration

The agent is built with Claude Agent SDK (Python):

```python
from claude_agent_sdk import Agent, tool

agent = Agent(
    model="claude-sonnet-4-6",
    system_prompt="You are DECIDE, a decision simulation assistant...",
    tools=[
        generate_spec,
        lint_spec,
        run_simulation,
        read_results,
        diff_specs,
        edit_spec,
        explain_results,
        calibrate,
    ],
)
```

Each tool is a Python function that calls the DECIDE engine library directly.
No subprocess calls. The agent and engine share the same process.

Agent system prompt must include:
- DECIDE DSL syntax reference
- Available distributions
- Tool usage guidelines
- Rule: never fabricate numbers, always run simulation
- Rule: show assumptions to user before running
- Rule: highlight sensitivity ranking in explanations

---

# Implementation Order

1. Scaffold project (uv, pyproject.toml, src layout)
2. Distribution classes (fixed, uniform, normal, triangular)
3. Variable + DerivedVariable (operator overloading, computation graph)
4. Decision class (assume, derive, outcome, constraint, run)
5. Simulation engine (vectorized sampling + graph evaluation)
6. Metrics (mean, std, quantiles, Spearman sensitivity)
7. Report output (terminal + JSON + markdown)
8. Lint command
9. CLI -- engine commands (Typer: run, lint, diff, report, calibrate)
10. Agent tools (wrap engine functions as Agent SDK tools)
11. Agent setup (system prompt, tool registration)
12. CLI -- agent commands (agent, agent wizard, agent explain)
13. Diff command
14. Calibrate stub
15. Example specs (3 domains)
16. Tests
17. README

---

# Engineering Standards

- Python 3.13+
- uv for package management
- Claude Agent SDK for agent layer
- Typer for CLI
- Pydantic for structured data / results schema
- NumPy for simulation
- No YAML/JSON IR -- specs are Python
- Minimal dependencies
- Strong error messages
- Clean tests

---

# Output When Done

Print:
- Installation instructions
- Example spec (code)
- Example agent session
- Example run output
- Example diff output
- Next improvement roadmap (v1)

---

# v1 Roadmap (not v0)

- Conditional distributions
- Multi-phase / time-series simulation
- Sobol sensitivity indices
- LHS / Quasi-Monte Carlo sampling
- Web UI
- Template library (estimation, risk, portfolio, hiring)
- Calibration with historical data
- Export to PDF report
- MCP server (expose DECIDE tools to any MCP client)
- Agent memory (remember past decisions and their outcomes)

---

If unsure, prefer:
- Simplicity
- Determinism
- Transparency
- Reproducibility
- Code over config
