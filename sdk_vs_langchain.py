from decide import Decision, fixed, uniform, normal, triangular

d = Decision("Claude Code SDK vs LangChain harness selection")

# ---------------------------------------------------------------------------
# App complexity tier -- modelled as a uniform draw mapped to three buckets:
#   [0, 0.33) = low, [0.33, 0.73) = medium, [0.73, 1.0) = high
# ---------------------------------------------------------------------------
complexity_draw = d.assume("complexity_draw", uniform(0, 1), unit="",
    notes="Uniform draw; bucketed into low/medium/high complexity tiers")

# ---------------------------------------------------------------------------
# Developer LangChain experience -- uniform draw mapped to three buckets:
#   [0, 0.40) = low, [0.40, 0.75) = medium, [0.75, 1.0) = high
# ---------------------------------------------------------------------------
experience_draw = d.assume("experience_draw", uniform(0, 1), unit="",
    notes="Uniform draw; bucketed into low/medium/high experience tiers")

# ---------------------------------------------------------------------------
# Prototype hours saved by LangChain -- all three complexity-tier distributions
# sampled every trial; the correct tier is selected via arithmetic blending.
# ---------------------------------------------------------------------------
proto_saved_low = d.assume("proto_saved_low", triangular(2, 4, 8), unit="hours",
    notes="Prototype hours saved by LangChain -- low-complexity project")
proto_saved_med = d.assume("proto_saved_med", triangular(1, 2, 4), unit="hours",
    notes="Prototype hours saved by LangChain -- medium-complexity project")
proto_saved_high = d.assume("proto_saved_high", triangular(-2, 0, 2), unit="hours",
    notes="Prototype hours saved by LangChain -- high-complexity project (can be negative)")

# ---------------------------------------------------------------------------
# Debugging hours lost to abstraction leaks over 6 months
# ---------------------------------------------------------------------------
debug_lost_low = d.assume("debug_lost_low", triangular(0, 4, 10), unit="hours",
    notes="Debugging hours lost to LangChain leaks -- low-complexity")
debug_lost_med = d.assume("debug_lost_med", triangular(10, 20, 40), unit="hours",
    notes="Debugging hours lost to LangChain leaks -- medium-complexity")
debug_lost_high = d.assume("debug_lost_high", triangular(30, 55, 100), unit="hours",
    notes="Debugging hours lost to LangChain leaks -- high-complexity")

# ---------------------------------------------------------------------------
# LangChain version-churn hours lost (per 6 months, independent of complexity)
# ---------------------------------------------------------------------------
churn_hours = d.assume("churn_hours", triangular(5, 12, 30), unit="hours",
    notes="LangChain version-churn maintenance hours per 6-month lifecycle")

# ---------------------------------------------------------------------------
# Vendor flexibility need probability -- three project types with equal weights
# startup=0.35, enterprise=0.08, platform=0.65 => expected value = mean
# Modelled as a draw from uniform and selecting the appropriate p value.
# ---------------------------------------------------------------------------
project_type_draw = d.assume("project_type_draw", uniform(0, 1), unit="",
    notes="Uniform draw; bucketed into startup / enterprise / platform product")

# p_flexibility per project type (fixed known values)
# startup   -> 0.35
# enterprise -> 0.08
# platform  -> 0.65
# Blended using indicator arithmetic:
is_startup   = (project_type_draw < 0.3333)           # 1 if startup, else 0
is_enterprise = (project_type_draw >= 0.3333) * (project_type_draw < 0.6667)
is_platform  = (project_type_draw >= 0.6667)

p_flexibility = d.derive("p_flexibility",
    is_startup * 0.35 + is_enterprise * 0.08 + is_platform * 0.65)

# SDK lock-in rewrite cost if flexibility is needed
rewrite_hours = d.assume("rewrite_hours", triangular(40, 80, 160), unit="hours",
    notes="SDK rewrite cost if vendor flexibility is required")

# ---------------------------------------------------------------------------
# Latency overhead (ms per call)
# ---------------------------------------------------------------------------
latency_langchain = d.assume("latency_langchain", triangular(10, 35, 80), unit="ms",
    notes="Per-call latency overhead introduced by LangChain")
latency_sdk = d.assume("latency_sdk", triangular(2, 8, 15), unit="ms",
    notes="Per-call latency overhead with Claude Code SDK")

latency_delta = d.derive("latency_delta_ms", latency_langchain - latency_sdk)

# ---------------------------------------------------------------------------
# Complexity tier indicator variables (derived from complexity_draw)
# is_low, is_med, is_high are ~0 or ~1 (they are boolean expressions on nodes)
# ---------------------------------------------------------------------------
is_low  = (complexity_draw < 0.33)
is_med  = (complexity_draw >= 0.33) * (complexity_draw < 0.73)
is_high = (complexity_draw >= 0.73)

# ---------------------------------------------------------------------------
# Select the correct prototype hours saved and debugging hours lost for the trial
# ---------------------------------------------------------------------------
prototype_hours_saved = d.derive("prototype_hours_saved",
    is_low  * proto_saved_low +
    is_med  * proto_saved_med +
    is_high * proto_saved_high)

debugging_hours_lost = d.derive("debugging_hours_lost",
    is_low  * debug_lost_low +
    is_med  * debug_lost_med +
    is_high * debug_lost_high)

# ---------------------------------------------------------------------------
# Net LangChain value (hours over 6-month lifecycle)
# Positive => LangChain wins; Negative => SDK wins
# ---------------------------------------------------------------------------
net_langchain_value = d.derive("net_langchain_value",
    prototype_hours_saved
    - debugging_hours_lost
    - churn_hours
    - (p_flexibility * rewrite_hours))

# ---------------------------------------------------------------------------
# Outcomes
# ---------------------------------------------------------------------------
d.outcome("net_langchain_value", net_langchain_value)
d.outcome("prototype_hours_saved", prototype_hours_saved)
d.outcome("debugging_hours_lost", debugging_hours_lost)
d.outcome("churn_hours_lost", churn_hours)
d.outcome("flexibility_cost", p_flexibility * rewrite_hours)
d.outcome("latency_delta_ms", latency_delta)
d.outcome("latency_langchain_ms", latency_langchain)
d.outcome("latency_sdk_ms", latency_sdk)

# Tier-scoped net value (zero when trial is not in that tier)
d.outcome("net_value_low_complexity",  is_low  * net_langchain_value)
d.outcome("net_value_med_complexity",  is_med  * net_langchain_value)
d.outcome("net_value_high_complexity", is_high * net_langchain_value)

# ---------------------------------------------------------------------------
# Constraints
# ---------------------------------------------------------------------------
d.constraint("langchain_net_positive", net_langchain_value > 0, severity="warning")
d.constraint("latency_overhead_acceptable", latency_delta < 50, severity="warning")
d.constraint("rewrite_risk_manageable", p_flexibility * rewrite_hours < 60, severity="critical")
