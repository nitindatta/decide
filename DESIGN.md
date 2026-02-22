# DESIGN.md
## DECIDE -- Architecture and Design

---

## 1. System Architecture

```mermaid
graph TB
    subgraph UserLayer["User Layer"]
        USER_NL["Natural Language<br/>'Should I hire or outsource?'"]
        USER_CLI["Direct CLI<br/>decide run spec.py"]
        USER_CODE["Hand-written Spec<br/>Python DSL"]
    end

    subgraph AgentLayer["Agent Layer (Claude Agent SDK)"]
        AGENT["Agent<br/>(Claude + Tools)"]
        AGENT_REASON["Reasoning<br/>- Ask clarifying questions<br/>- Generate specs<br/>- Iterate on errors<br/>- Explain results"]
    end

    subgraph Tools["Agent Tools (boundary)"]
        T_GEN["generate_spec"]
        T_LINT["lint_spec"]
        T_RUN["run_simulation"]
        T_READ["read_results"]
        T_DIFF["diff_specs"]
        T_EDIT["edit_spec"]
        T_EXPLAIN["explain_results"]
        T_CAL["calibrate"]
    end

    subgraph Engine["Deterministic Engine (no LLM)"]
        DSL["DSL Layer<br/>Decision, Variable,<br/>DerivedVariable"]
        GRAPH["Computation Graph<br/>(operator overloading)"]
        SAMPLER["Sampler<br/>numpy.random.default_rng(seed)<br/>vectorized arrays"]
        EVALUATOR["Graph Evaluator<br/>topological sort"]
        METRICS["Metrics<br/>mean, std, quantiles,<br/>Spearman sensitivity"]
        CONSTRAINTS["Constraint Checker<br/>violation rates"]
    end

    subgraph Output["Output"]
        TERMINAL["Terminal Report"]
        JSON_OUT["results.json"]
        MARKDOWN["report.md"]
        NARRATIVE["Agent Explanation"]
    end

    USER_NL --> AGENT
    USER_CLI --> DSL
    USER_CODE --> DSL

    AGENT --> AGENT_REASON
    AGENT_REASON --> T_GEN
    AGENT_REASON --> T_LINT
    AGENT_REASON --> T_RUN
    AGENT_REASON --> T_READ
    AGENT_REASON --> T_DIFF
    AGENT_REASON --> T_EDIT
    AGENT_REASON --> T_EXPLAIN
    AGENT_REASON --> T_CAL

    T_GEN -->|"writes .py file"| DSL
    T_LINT --> DSL
    T_RUN --> DSL
    T_DIFF --> DSL
    T_CAL --> DSL

    DSL --> GRAPH
    GRAPH --> SAMPLER
    SAMPLER --> EVALUATOR
    EVALUATOR --> METRICS
    EVALUATOR --> CONSTRAINTS

    METRICS --> TERMINAL
    METRICS --> JSON_OUT
    METRICS --> MARKDOWN
    T_READ --> JSON_OUT
    T_EXPLAIN --> NARRATIVE
```

---

## 2. Agent Tool Boundary

The agent interacts with the engine only through tools.
This diagram shows what crosses the boundary and what does not.

```mermaid
graph LR
    subgraph AgentSide["Agent Side (LLM reasoning)"]
        REASON["Reasoning"]
        CODE_GEN["Code Generation"]
        NARRATION["Narration"]
        QUESTIONS["Clarifying Questions"]
    end

    subgraph Boundary["Tool Boundary"]
        direction TB
        T1["generate_spec<br/>agent writes .py"]
        T2["lint_spec<br/>engine validates"]
        T3["run_simulation<br/>engine computes"]
        T4["read_results<br/>reads JSON"]
        T5["diff_specs<br/>engine compares"]
        T6["edit_spec<br/>agent modifies .py"]
        T7["explain_results<br/>agent narrates"]
        T8["calibrate<br/>engine checks"]
    end

    subgraph EngineSide["Engine Side (deterministic)"]
        SIM["Monte Carlo<br/>Simulation"]
        LINT["Validation<br/>+ Linting"]
        SENS["Sensitivity<br/>Analysis"]
        DIFF_E["Scenario<br/>Comparison"]
        CAL_E["Calibration<br/>Check"]
    end

    REASON --> T1
    REASON --> T2
    REASON --> T3
    REASON --> T4
    REASON --> T5
    REASON --> T6
    REASON --> T7
    REASON --> T8
    CODE_GEN --> T1
    CODE_GEN --> T6
    NARRATION --> T7

    T2 --> LINT
    T3 --> SIM
    T3 --> SENS
    T5 --> DIFF_E
    T8 --> CAL_E

    style Boundary fill:#333,color:#fff
```

Key rule: No arrows from AgentSide directly to EngineSide. Everything goes through Tools.

---

## 3. Agent Session Flow

What happens during `decide agent --goal "Should I hire or outsource?"`:

```mermaid
sequenceDiagram
    participant User
    participant Agent as Agent (Claude)
    participant Tools as Agent Tools
    participant Engine as DECIDE Engine
    participant FS as File System

    User->>Agent: "Should I hire 2 engineers<br/>or outsource to an agency?"

    Note over Agent: Reasoning: identify key variables<br/>cost, velocity, ramp-up, quality

    Agent->>User: "What is your monthly budget range?<br/>How long is the engagement?"

    User->>Agent: "150-250k total, 6 months"

    Note over Agent: Reasoning: generate spec with<br/>distributions based on user input

    Agent->>Tools: generate_spec(goal, context)
    Tools->>FS: Write hire_vs_outsource.py
    FS-->>Tools: OK
    Tools-->>Agent: Spec written

    Agent->>Tools: lint_spec("hire_vs_outsource.py")
    Tools->>Engine: Validate spec
    Engine-->>Tools: 1 warning: missing unit on "velocity"
    Tools-->>Agent: Lint results

    Agent->>Tools: edit_spec("hire_vs_outsource.py", fix)
    Tools->>FS: Update file
    Tools-->>Agent: Fixed

    Agent->>User: "Here are the assumptions I used:<br/>[shows assumption table]<br/>Want to adjust anything?"

    User->>Agent: "Looks good, run it"

    Agent->>Tools: run_simulation("hire_vs_outsource.py", n=20000, seed=42)
    Tools->>Engine: Execute Monte Carlo
    Engine-->>Tools: Results
    Tools->>FS: Write results.json
    Tools-->>Agent: Simulation complete

    Agent->>Tools: read_results("results.json")
    Tools->>FS: Read JSON
    FS-->>Tools: Structured results
    Tools-->>Agent: Results data

    Note over Agent: Reasoning: interpret sensitivity,<br/>identify key drivers, form explanation

    Agent->>User: "Hiring has P50 cost of $180k vs $220k outsource.<br/>But the key driver is ramp-up time --<br/>sensitivity shows it accounts for 64% of variance.<br/>If ramp-up exceeds 6 weeks, outsourcing wins."
```

---

## 4. Engine Execution Flow

What happens inside `d.run(n=20000, seed=42)`:

```mermaid
sequenceDiagram
    participant Spec as Python Spec
    participant Decision
    participant Sampler
    participant Graph as Computation Graph
    participant Metrics

    Spec->>Decision: d = Decision("name")

    loop For each assumption
        Spec->>Decision: d.assume("var", distribution)
        Decision-->>Spec: Variable object (lazy)
    end

    loop For each derived/outcome
        Spec->>Decision: d.derive("name", expr) / d.outcome("name", expr)
        Note right of Decision: Operator overloading<br/>captures computation graph
    end

    Spec->>Decision: d.run(n=20000, seed=42)

    Decision->>Sampler: Create RNG: default_rng(42)
    Decision->>Sampler: Sample all assumptions
    Sampler-->>Decision: dict of arrays, each shape (20000,)

    Decision->>Graph: Topological sort of all variables
    Graph-->>Decision: Evaluation order

    loop For each node in topological order
        Decision->>Graph: Evaluate node with sampled arrays
        Note right of Graph: Element-wise NumPy ops<br/>result shape: (20000,)
    end

    Decision->>Metrics: Compute per outcome: mean, std
    Decision->>Metrics: Compute quantiles (P10, P50, P90)
    Decision->>Metrics: Spearman rank correlation<br/>(each assumption vs each outcome)
    Metrics-->>Decision: Sensitivity ranking by |rho|
    Decision->>Metrics: Evaluate constraints across all trials
    Metrics-->>Decision: Violation rate per constraint

    Decision-->>Spec: Results object
```

---

## 5. DSL Computation Graph Example

```mermaid
graph LR
    subgraph Assumptions["Assumptions (sampled)"]
        A1["market_size<br/>uniform(10k, 50k)<br/>shape: (N,)"]
        A2["conversion_rate<br/>triangular(0.01, 0.03, 0.08)<br/>shape: (N,)"]
        A3["price<br/>normal(49, 10)<br/>shape: (N,)"]
        A4["fixed_cost<br/>uniform(100k, 300k)<br/>shape: (N,)"]
    end

    subgraph Derived["Derived"]
        D1["revenue<br/>= market_size * conversion_rate * price"]
    end

    subgraph Outcomes["Outcomes"]
        O1["net_profit<br/>= revenue - fixed_cost"]
    end

    subgraph Constraints["Constraints"]
        C1["profitable<br/>= revenue > fixed_cost<br/>severity: critical"]
    end

    A1 --> D1
    A2 --> D1
    A3 --> D1
    D1 --> O1
    A4 --> O1
    D1 --> C1
    A4 --> C1

    subgraph Results["Results"]
        R1["mean, std"]
        R2["P10, P50, P90"]
        R3["sensitivity: ranked by |rho|"]
        R4["constraint violations: % rate"]
    end

    O1 --> R1
    O1 --> R2
    O1 --> R3
    C1 --> R4
```

---

## 6. CLI Command Map

```mermaid
flowchart TD
    USER((User))

    subgraph EngineCommands["Engine Commands (no LLM)"]
        RUN["decide run spec.py<br/>--n 20000 --seed 42"]
        LINT["decide lint spec.py"]
        DIFF["decide diff a.py b.py"]
        REPORT["decide report results.json"]
        CALIB["decide calibrate<br/>spec.py actuals.json"]
    end

    subgraph AgentCommands["Agent Commands (Claude Agent SDK)"]
        AG["decide agent<br/>(interactive session)"]
        AG_GOAL["decide agent<br/>--goal 'question'"]
        AG_EXP["decide agent explain<br/>results.json"]
        AG_WIZ["decide agent wizard<br/>[template]"]
    end

    USER --> EngineCommands
    USER --> AgentCommands

    RUN -->|"Monte Carlo"| RES["results.json"]
    LINT -->|"validate"| LINT_OUT["warnings / errors"]
    DIFF -->|"compare"| DIFF_OUT["side-by-side delta"]
    REPORT -->|"format"| REP_OUT["terminal / markdown"]
    CALIB -->|"check"| CAL_OUT["calibration report"]

    AG -->|"agent reasons,<br/>calls tools"| RES
    AG_GOAL -->|"agent reasons,<br/>calls tools"| RES
    AG_EXP -->|"agent narrates"| NARR_OUT["explanation"]
    AG_WIZ -->|"agent guides,<br/>writes spec"| SPEC_OUT["spec.py"]

    style RUN fill:#2d5016,color:#fff
    style LINT fill:#2d5016,color:#fff
    style DIFF fill:#2d5016,color:#fff
    style REPORT fill:#2d5016,color:#fff
    style CALIB fill:#2d5016,color:#fff
    style AG fill:#1a3a5c,color:#fff
    style AG_GOAL fill:#1a3a5c,color:#fff
    style AG_EXP fill:#1a3a5c,color:#fff
    style AG_WIZ fill:#1a3a5c,color:#fff
```

Green = deterministic engine (runs offline). Blue = agent-driven (requires Claude API).

---

## 7. Variable Class Hierarchy

```mermaid
classDiagram
    class Distribution {
        <<abstract>>
        +sample(rng, n) ndarray
        +describe() str
    }

    class Fixed {
        +value: float
        +sample(rng, n) ndarray
    }

    class Uniform {
        +low: float
        +high: float
        +sample(rng, n) ndarray
    }

    class Normal {
        +mean: float
        +std: float
        +sample(rng, n) ndarray
    }

    class Triangular {
        +low: float
        +mode: float
        +high: float
        +sample(rng, n) ndarray
    }

    Distribution <|-- Fixed
    Distribution <|-- Uniform
    Distribution <|-- Normal
    Distribution <|-- Triangular

    class Variable {
        +name: str
        +distribution: Distribution
        +unit: str | None
        +notes: str | None
        +__add__(other) DerivedVariable
        +__mul__(other) DerivedVariable
        +__sub__(other) DerivedVariable
        +__truediv__(other) DerivedVariable
        +__pow__(other) DerivedVariable
        +__gt__(other) DerivedVariable
        +__lt__(other) DerivedVariable
    }

    class DerivedVariable {
        +name: str | None
        +operation: str
        +operands: list
        +evaluate(samples: dict) ndarray
    }

    class Decision {
        +name: str
        +assumptions: dict~str, Variable~
        +derived: dict~str, DerivedVariable~
        +outcomes: dict~str, DerivedVariable~
        +constraints: list~Constraint~
        +assume(name, dist, unit, notes) Variable
        +derive(name, expr) DerivedVariable
        +outcome(name, expr) void
        +constraint(name, expr, severity) void
        +run(n, seed) Results
        +report(results) void
    }

    class Constraint {
        +name: str
        +expression: DerivedVariable
        +severity: str
    }

    class Results {
        +meta: dict
        +samples: dict~str, ndarray~
        +outcomes: dict~str, OutcomeResult~
        +sensitivity: dict~str, list~
        +constraints: dict~str, ConstraintResult~
        +to_json() str
        +to_markdown() str
    }

    class OutcomeResult {
        +mean: float
        +std: float
        +quantiles: dict~float, float~
    }

    class ConstraintResult {
        +name: str
        +severity: str
        +violation_rate: float
    }

    Decision --> Variable : creates
    Decision --> DerivedVariable : tracks
    Decision --> Constraint : registers
    Decision --> Results : produces
    Variable --> Distribution : has
    Variable --> DerivedVariable : produces via ops
    Results --> OutcomeResult : contains
    Results --> ConstraintResult : contains
```

---

## 8. Agent SDK Integration

```mermaid
graph TB
    subgraph AgentSetup["Agent Setup"]
        MODEL["Claude Model<br/>(claude-sonnet-4-6)"]
        SYSTEM["System Prompt<br/>- DSL syntax reference<br/>- Distribution catalog<br/>- Tool usage rules<br/>- Never fabricate numbers<br/>- Show assumptions first<br/>- Highlight sensitivity"]
        TOOLS_REG["Registered Tools<br/>generate_spec, lint_spec,<br/>run_simulation, read_results,<br/>diff_specs, edit_spec,<br/>explain_results, calibrate"]
    end

    subgraph AgentLoop["Agent Reasoning Loop"]
        RECV["Receive user message"]
        THINK["Reason about next step"]
        CALL["Call tool"]
        OBSERVE["Observe tool result"]
        RESPOND["Respond to user"]
    end

    subgraph ToolImpl["Tool Implementations"]
        IMPL_GEN["generate_spec<br/>Write Python file using DSL"]
        IMPL_LINT["lint_spec<br/>Import + validate spec"]
        IMPL_RUN["run_simulation<br/>Call Decision.run()"]
        IMPL_READ["read_results<br/>Parse results.json"]
        IMPL_DIFF["diff_specs<br/>Run both + compare"]
        IMPL_EDIT["edit_spec<br/>Modify Python file"]
        IMPL_EXP["explain_results<br/>Return structured data<br/>for agent to narrate"]
        IMPL_CAL["calibrate<br/>Compare vs actuals"]
    end

    MODEL --> AgentLoop
    SYSTEM --> AgentLoop
    TOOLS_REG --> AgentLoop

    RECV --> THINK
    THINK --> CALL
    CALL --> OBSERVE
    OBSERVE --> THINK
    THINK --> RESPOND

    CALL --> ToolImpl
    ToolImpl --> OBSERVE
```

---

## 9. Data Flow Summary

```mermaid
flowchart LR
    subgraph Input
        NL["Natural Language<br/>(via agent)"]
        WIZ["Wizard<br/>(agent-guided)"]
        HAND["Hand-written<br/>Python DSL"]
    end

    subgraph Spec["Python Spec (.py)"]
        ASSUMPTIONS["Assumptions<br/>(distributions)"]
        DERIVED["Derived Variables<br/>(expressions)"]
        OUTCOMES["Outcomes<br/>(what to measure)"]
        CONSTR["Constraints<br/>(what must hold)"]
    end

    subgraph Engine["Deterministic Engine"]
        SAMPLE["Sample N trials<br/>(seeded RNG)"]
        EVAL["Evaluate computation<br/>graph (NumPy)"]
        CALC["Compute metrics<br/>(quantiles, sensitivity)"]
    end

    subgraph Output
        JSON["results.json"]
        REPORT["report.md"]
        TERM["Terminal summary"]
    end

    subgraph AgentOutput["Agent Output"]
        EXPL["Explanation<br/>(agent narrates<br/>from structured results)"]
    end

    NL -->|"agent generates"| Spec
    WIZ -->|"agent writes"| Spec
    HAND --> Spec

    ASSUMPTIONS --> SAMPLE
    SAMPLE --> EVAL
    DERIVED --> EVAL
    OUTCOMES --> EVAL
    EVAL --> CALC
    CONSTR --> CALC

    CALC --> JSON
    CALC --> REPORT
    CALC --> TERM
    JSON -->|"agent reads"| EXPL
```

---

## 10. Diff Flow

```mermaid
sequenceDiagram
    participant User
    participant AgentOrCLI as Agent / CLI
    participant EngineA as Engine (Spec A)
    participant EngineB as Engine (Spec B)
    participant Compare

    User->>AgentOrCLI: Compare hiring vs outsourcing

    par Run both specs with same seed
        AgentOrCLI->>EngineA: run(hire.py, n=20000, seed=42)
        EngineA-->>AgentOrCLI: Results A
    and
        AgentOrCLI->>EngineB: run(outsource.py, n=20000, seed=42)
        EngineB-->>AgentOrCLI: Results B
    end

    AgentOrCLI->>Compare: Compute deltas per outcome
    Compare-->>AgentOrCLI: Delta table

    Note over AgentOrCLI: Outcome     | Hire P50 | Outsource P50 | Delta
    Note over AgentOrCLI: cost        | $180k    | $220k         | +$40k
    Note over AgentOrCLI: velocity    | 142 pts  | 98 pts        | -44 pts
    Note over AgentOrCLI: risk        | 12%      | 31%           | +19%

    alt Agent mode
        AgentOrCLI->>User: Narrated comparison with reasoning
    else CLI mode
        AgentOrCLI->>User: Raw delta table
    end
```
