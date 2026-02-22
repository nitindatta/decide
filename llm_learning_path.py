from decide import Decision, fixed, uniform, normal, triangular

d = Decision("llm-learning-path")

# --- Shared inputs ---

# 15 hrs/week is your estimate; real life varies
hours_per_week = d.assume("hours_per_week", normal(15, 3), unit="hrs",
    notes="Weekly hours available for learning/building; std=3 accounts for real-life variance")

# Fixed 8-week window (2 months)
hours_available = d.derive("hours_available", hours_per_week * 8)

# Once productive, how long to ship one working product MVP
# "Something like open claw" = moderate complexity: agent/pipeline, not a simple API wrapper
hours_per_product = d.assume("hours_per_product", triangular(60, 100, 160), unit="hrs",
    notes="Hours to ship a moderately complex AI product (agent, pipeline, data-ingestion+LLM)")

# --- Path A: Learn LLM from scratch ---
# Covers: linear algebra, neural nets, backprop, transformer architecture, training loops
# Even with Python fluency, this is a long ramp before you can ship anything useful
hours_to_productive_scratch = d.assume(
    "hours_to_productive_scratch",
    triangular(300, 500, 800),
    unit="hrs",
    notes="Hours of study before you can build a working AI app via from-scratch LLM knowledge"
)

remaining_scratch = d.derive("remaining_scratch", hours_available - hours_to_productive_scratch)

# Products built = remaining hours / hours-per-product, floored to 0 if negative
products_scratch = d.derive(
    "products_scratch",
    (remaining_scratch / hours_per_product) * (remaining_scratch > 0)
)

# --- Path B: API / Frameworks approach ---
# Covers: LLM API calls, prompt engineering, basic RAG, LangChain, deployment
# Data engineer with Python is very close to productive here
hours_to_productive_api = d.assume(
    "hours_to_productive_api",
    triangular(10, 20, 40),
    unit="hrs",
    notes="Ramp time compressed: already understands LLM capabilities, just needs SDK/API mechanics"
)

remaining_api = d.derive("remaining_api", hours_available - hours_to_productive_api)

products_api = d.derive(
    "products_api",
    (remaining_api / hours_per_product) * (remaining_api > 0)
)

# --- Outcomes ---
d.outcome("products_shipped_scratch", products_scratch)
d.outcome("products_shipped_api", products_api)

# --- Constraints ---
d.constraint("scratch_ships_anything_in_2mo", products_scratch > 0, severity="critical")
d.constraint("api_ships_anything_in_2mo", products_api > 0, severity="warning")

# Run
results = d.run(n=20_000, seed=42)
d.report(results)
