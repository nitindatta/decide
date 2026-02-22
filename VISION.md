# VISION.md
## DECIDE -- Decision Simulation Engine

---

## 1. Core Idea

DECIDE is a decision simulation engine.

It helps model any decision under uncertainty using structured simulation.

Business decisions. Career decisions. Technical trade-offs. Investment choices.
Resource allocation. Hiring plans. Market entry. Build vs buy.

It does not predict the future.
It simulates possible futures based on declared assumptions.

---

## 2. The Problem

Most decisions are made using:

- Single-point estimates
- Hidden assumptions
- Optimistic projections
- No uncertainty modeling
- No sensitivity tracking
- LLM prose that sounds confident but is not reproducible, auditable, or falsifiable

This creates false confidence.

DECIDE forces:

- Explicit assumptions with distribution ranges
- Reproducible simulations (seeded, deterministic)
- Quantile-based outcomes (P10/P50/P90)
- Sensitivity ranking (what actually matters)
- Diffable, versionable decision specs

Clarity over confidence.

---

## 3. Why Not Just Ask an LLM

When someone asks an LLM "should I do X or Y," the answer is:

- Based on compressed training data, not your specific numbers
- Not reproducible -- ask again, get a different answer
- Not auditable -- no one can inspect what assumptions drove the conclusion
- Not comparable -- you cannot diff two LLM responses structurally
- Not falsifiable -- no declared assumption you can check against reality

People are making real decisions based on vibes wrapped in articulate prose.

DECIDE says: if you are going to decide under uncertainty, at least be explicit about what you are uncertain about.

---

## 4. UX Philosophy: Code-Driven, Not Config-Driven

Decision specs are Python scripts, not YAML/JSON config files.

Rationale:
- Config files with embedded expressions are a half-baked programming language
- YAML with "market_size * conversion_rate * price" is code pretending to be config
- Building a safe AST evaluator to parse config expressions means building a language
- Python already exists

The Python spec IS the artifact. Version it, diff it, review it, share it.

---

## 5. Agent as Primary Interface

The primary interface to DECIDE is an agent powered by Claude Agent SDK.

The agent:
- Is a reasoning partner for decisions, not just a CLI wrapper
- Has tools that map to DECIDE engine commands (run, lint, diff, etc.)
- Can generate specs, validate them, run simulations, and explain results
- Asks clarifying questions, iterates on specs, reasons about sensitivity
- Orchestrates the workflow -- the engine does the math

The user describes what they are deciding. The agent structures it, simulates it, and explains what matters.

Additional interfaces:
- Direct CLI commands (for power users and automation)
- Direct Python DSL (write specs by hand)
- Later: Web UI

---

## 6. What DECIDE Is NOT

- Not a forecasting ML predictor
- Not a BI dashboard
- Not a DAG orchestration framework
- Not a workflow automation system
- Not a SaaS replacement
- Not an LLM wrapper that generates answers

It is a structured uncertainty engine with an agent reasoning layer.

---

## 7. Architecture Principle

Deterministic Engine + Agent Reasoning Layer

Engine (never uses LLM):
- Simulation (Monte Carlo, vectorized NumPy, seeded)
- Distribution sampling
- Computation graph evaluation
- Sensitivity analysis (Spearman correlation)
- Constraint checking
- Linting and validation
- Reproducible outputs

Agent (Claude Agent SDK):
- Spec generation from natural language
- Spec iteration (lint, fix, re-lint)
- Result interpretation and explanation
- Guided wizard flows
- Scenario comparison reasoning
- Clarifying questions

The agent reasons. The engine computes. The boundary is enforced by tools -- the agent can only interact with the engine through defined tool interfaces. Every number comes from NumPy, never from the LLM.

---

## 8. Core Capabilities (v0)

- Monte Carlo simulation (vectorized NumPy)
- Python DSL for spec authoring
- Quantile summary (P10/P50/P90)
- Sensitivity ranking (Spearman correlation)
- Scenario comparison (diff)
- Linting and validation
- Agent-driven wizard mode
- Agent-driven compile mode (NL to spec)
- Agent-driven result explanation
- Calibration stub (compare predictions vs actuals)

---

## 9. Domain Agnostic

The engine does not care what domain it simulates. The math is identical whether the decision is:

- Should I hire 3 or 5 engineers
- Should I lease or buy warehouse space
- Should I take this job offer or stay
- Should I expand to a new market
- Should I self-host or go managed
- How many sprints will this project take

Domain-specific knowledge lives in templates and agent prompts, not in the engine.

Estimation, risk modeling, portfolio analysis, capacity planning -- these are verticals that plug into the same engine. The agent gains domain skills. The engine stays unchanged.

---

## 10. Success Criteria (First 90 Days)

- Clean Python DSL
- Working CLI + agent interface
- Deterministic simulation engine
- Agent-driven wizard prototype
- Agent-driven compile prototype
- Three example decision specs (different domains)
- Public repo with documentation

---

## 11. Core Insight

Business logic is compressible.
User interfaces are commoditized.
LLM responses are fluent but not formal.

Uncertainty modeling and reproducible decision reasoning are not.

DECIDE exists to make uncertainty explicit, reproducible, and falsifiable.
The agent makes it accessible. The engine makes it trustworthy.
