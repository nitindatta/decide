from decide import Decision, fixed, uniform, normal, triangular

d = Decision("Should I quit my job to freelance?")

# --- Known / Fixed quantities ---
current_salary_mo    = d.assume("current_salary_mo",    fixed(6667),  unit="usd", notes="Gross monthly salary ($80k/yr)")
fixed_expenses_mo    = d.assume("fixed_expenses_mo",    fixed(4000),  unit="usd", notes="Floor expenses: $3,500 base + $500 health insurance")
savings              = d.assume("savings",              fixed(30000), unit="usd", notes="Current liquid savings")
se_overhead_rate     = d.assume("se_overhead_rate",     fixed(0.30),  unit="pct", notes="Self-employment overhead: FICA + health + no paid leave")
employed_tax_rate    = d.assume("employed_tax_rate",    fixed(0.22),  unit="pct", notes="Effective income tax rate while employed")
prob_success         = d.assume("prob_success",         fixed(0.75),  unit="pct", notes="Probability freelancing reaches viable steady-state revenue")

# --- Uncertain quantities ---
ramp_first_dollar    = d.assume("ramp_first_dollar_mo",  triangular(1, 2, 6),          unit="months", notes="Months until first freelance revenue")
ramp_full_replace    = d.assume("ramp_full_replace_mo",  triangular(3, 9, 18),         unit="months", notes="Months until full income replacement")
steady_revenue_mo    = d.assume("steady_revenue_mo",     triangular(4000, 8667, 15000), unit="usd",    notes="Steady-state gross monthly freelance revenue")
revenue_cv           = d.assume("revenue_cv",            uniform(0.30, 0.50),          unit="pct",    notes="Monthly revenue coefficient of variation once running")

# --- Intermediate derivations ---

# Break-even gross needed to truly replace salary+benefits
breakeven_gross      = d.derive("breakeven_gross_mo",    current_salary_mo * (1 + se_overhead_rate))

# Steady-state NET revenue (after SE overhead deducted)
steady_net_mo        = d.derive("steady_net_mo",         steady_revenue_mo * (1 - se_overhead_rate))

# Monthly runway baseline (savings / floor expenses, ignoring any revenue)
runway_baseline_mo   = d.derive("runway_baseline_mo",    savings / fixed_expenses_mo)

# -----------------------------------------------------------------------
# 12-month simulation
#
# Strategy: walk through 12 months and accumulate freelance cash flows.
# - Months 1..ramp_first_dollar:     zero revenue, burn fixed_expenses_mo
# - Months after first dollar but before full replace: partial ramp
#     linear interpolation from 0 -> steady_revenue_mo
# - Months at or after full replace: steady_revenue_mo (with SE overhead)
# - Success gate: prob_success = 0.75 toggles whether full ramp is reached;
#     if "failed" (25%), revenue never exceeds 0 (failure path)
#
# We approximate the success gate with a Bernoulli draw encoded as:
#   success_gate = 1  when a uniform(0,1) < prob_success, else 0
# -----------------------------------------------------------------------

# Bernoulli success gate via a uniform draw
success_u            = d.assume("success_gate_u", uniform(0, 1), notes="Uniform draw for Bernoulli success gate")
success_gate         = d.derive("success_gate",   success_u < prob_success)   # 1 (True) or 0 (False)

# For the month-by-month walk we use a fixed simulation length
sim_months           = 12

# Build per-month gross revenue list
# ramp_first_dollar and ramp_full_replace are continuous -- use them directly.
month_revenues = []
for m in range(1, sim_months + 1):
    # In failure path, revenue is always 0.
    # In success path: 0 until ramp_first_dollar, then linearly ramps to
    # steady_revenue_mo by ramp_full_replace, then holds steady.
    ramp_duration      = ramp_full_replace - ramp_first_dollar   # could be 0 if equal
    months_since_first = m - ramp_first_dollar                   # negative => before first dollar
    ramp_fraction      = months_since_first / (ramp_duration + 1e-9)  # guard div/0

    # clamp fraction to [0, 1]
    ramp_fraction_clamped = (
        (ramp_fraction * (ramp_fraction > 0)) * (1 - (ramp_fraction > 1))
        + (ramp_fraction > 1)
    )

    gross_if_success   = steady_revenue_mo * ramp_fraction_clamped
    gross_this_month   = gross_if_success * success_gate

    month_revenues.append(gross_this_month)

# Net per month = gross * (1 - se_overhead) - fixed_expenses
month_nets = [gr * (1 - se_overhead_rate) - fixed_expenses_mo for gr in month_revenues]

# Cumulative freelance net position over 12 months (starting from savings)
cumulative_freelance = savings + sum(month_nets)

# --- Runway: savings remaining after ramp-up burn ---
# During ramp_first_dollar months there is zero revenue, burning fixed_expenses/mo.
ramp_burn          = d.derive("ramp_burn_total",    fixed_expenses_mo * ramp_first_dollar)
savings_after_ramp = d.derive("savings_after_ramp", savings - ramp_burn)

# Flag: does savings run out before income replacement? (savings_after_ramp < 0 is proxy)
savings_exhausted  = d.derive("savings_exhausted_flag", savings_after_ramp < 0)

# --- Employed baseline at 12 months ---
employed_12mo_gross = d.derive("employed_12mo_gross",
                                current_salary_mo * sim_months)
employed_12mo_net   = d.derive("employed_12mo_net",
                                employed_12mo_gross * (1 - employed_tax_rate)
                                - fixed_expenses_mo * sim_months)

# --- Freelance 12-month cumulative net position ---
freelance_12mo_position = d.derive("freelance_12mo_position", cumulative_freelance)

# --- Delta: freelance vs employed (positive => freelancing won financially) ---
# Employed baseline starting position is also savings (same starting point).
delta_12mo = d.derive("delta_12mo_vs_employed",
                       freelance_12mo_position - (savings + employed_12mo_net))

# --- Break-even month approximation ---
# Monthly employed net income (pre-expense, for comparison)
employed_net_mo    = d.derive("employed_net_mo", current_salary_mo * (1 - employed_tax_rate))

# Monthly surplus freelance generates vs employed once at steady state
monthly_surplus    = d.derive("monthly_surplus_over_employed",
                               steady_net_mo - employed_net_mo)

# Total cost of the ramp (expenses during ramp, no revenue)
ramp_total_cost    = d.derive("ramp_total_cost", fixed_expenses_mo * ramp_full_replace)

# Guard against zero / negative surplus (break-even is never in that case -> large sentinel)
safe_surplus       = d.derive("safe_surplus",
                               monthly_surplus + (monthly_surplus <= 0) * 1e6)

# Estimated break-even month = end of ramp + months to recoup ramp losses
breakeven_month    = d.derive("breakeven_month_estimate",
                               ramp_full_replace + ramp_total_cost / safe_surplus)

# --- Outcomes ---
d.outcome("freelance_12mo_position",  freelance_12mo_position)
d.outcome("delta_12mo_vs_employed",   delta_12mo)
d.outcome("runway_baseline_months",   runway_baseline_mo)
d.outcome("savings_after_ramp",       savings_after_ramp)
d.outcome("breakeven_month_estimate", breakeven_month)
d.outcome("steady_net_mo",            steady_net_mo)
d.outcome("ramp_full_replace_mo",     ramp_full_replace)

# --- Constraints ---
d.constraint("savings_survive_ramp",  savings_after_ramp > 0,            severity="critical")
d.constraint("freelance_beats_job",   delta_12mo > 0,                    severity="warning")
d.constraint("steady_state_viable",   steady_net_mo > fixed_expenses_mo, severity="critical")
d.constraint("breakeven_within_2yr",  breakeven_month < 24,              severity="warning")

# --- Run ---
results = d.run(n=10_000, seed=42)
d.report(results)
