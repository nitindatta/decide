from decide import Decision, fixed, uniform, normal, triangular

d = Decision("Quit Salaried Job to Freelance Full-Time")

# ── Known / fixed quantities (plain Python constants) ────────────────────────
CURRENT_COMP      = 138_000   # usd/yr  — salary $120k + benefits $18k
OVERHEAD          = 18_000    # usd/yr  — health insurance, SE-tax delta, accounting
BILLABLE_CEILING  = 1_800     # hrs/yr  — maximum billable hours

# ── Uncertain quantities ──────────────────────────────────────────────────────
utilization  = d.assume("utilization_rate",     triangular(0.30, 0.55, 0.75),
    notes="Fraction of ceiling hours that are billable")
hourly_rate  = d.assume("hourly_rate",          triangular(75, 125, 200),       unit="usd/hr",
    notes="Effective blended hourly rate at steady state")
ramp_months  = d.assume("ramp_months",          triangular(3, 9, 18),           unit="months",
    notes="Duration of ramp-up period before steady state")
ramp_monthly = d.assume("ramp_monthly_income",  triangular(1_500, 3_500, 8_000), unit="usd/mo",
    notes="Gross income per month during ramp-up")
burn_rate    = d.assume("monthly_burn_rate",    triangular(4_000, 5_500, 8_000), unit="usd/mo",
    notes="Personal monthly living expenses")
rate_growth  = d.assume("annual_rate_growth",   triangular(0.00, 0.075, 0.20),
    notes="Year-over-year effective hourly rate growth at steady state")

# ── Steady-state gross freelance revenue ─────────────────────────────────────
gross_yr1 = d.derive("gross_revenue_yr1",
    BILLABLE_CEILING * utilization * hourly_rate)

gross_yr2 = d.derive("gross_revenue_yr2",
    BILLABLE_CEILING * utilization * hourly_rate * (1 + rate_growth))

gross_yr3 = d.derive("gross_revenue_yr3",
    BILLABLE_CEILING * utilization * hourly_rate * (1 + rate_growth) * (1 + rate_growth))

# ── Net freelance income (after overhead) ─────────────────────────────────────
net_yr1 = d.derive("net_freelance_yr1", gross_yr1 - OVERHEAD)
net_yr2 = d.derive("net_freelance_yr2", gross_yr2 - OVERHEAD)
net_yr3 = d.derive("net_freelance_yr3", gross_yr3 - OVERHEAD)

# Average of steady-state years (yr2 + yr3)
net_steady_state = d.derive("net_steady_state_avg", (net_yr2 + net_yr3) / 2)

# ── Ramp-up financial deficit ─────────────────────────────────────────────────
ramp_gross_total = d.derive("ramp_gross_total",  ramp_monthly * ramp_months)
ramp_burn_total  = d.derive("ramp_burn_total",   burn_rate    * ramp_months)
# Deficit = burn minus income during ramp; positive means savings are consumed
ramp_deficit     = d.derive("ramp_deficit",      ramp_burn_total - ramp_gross_total)

# ── 3-year cumulative income comparison ──────────────────────────────────────
# Post-ramp months remaining in year 1
post_ramp_months_yr1 = d.derive("post_ramp_months_yr1", 12 - ramp_months)

# Year-1 post-ramp gross (pro-rated)
post_ramp_gross_yr1 = d.derive("post_ramp_gross_yr1",
    BILLABLE_CEILING * utilization * hourly_rate * (post_ramp_months_yr1 / 12))

# Total 3-year freelance net income
freelance_3yr = d.derive("freelance_3yr_total",
    ramp_gross_total
    + post_ramp_gross_yr1 - OVERHEAD          # yr1 net
    + gross_yr2           - OVERHEAD          # yr2 net
    + gross_yr3           - OVERHEAD          # yr3 net
)

# 3-year employed total comp
employed_3yr_total = CURRENT_COMP * 3

# Net 3-year difference (positive = freelance wins)
net_3yr_diff = d.derive("net_3yr_cumulative_diff", freelance_3yr - employed_3yr_total)

# ── Breakeven utilization given sampled hourly rate ───────────────────────────
breakeven_util = d.derive("breakeven_utilization",
    (CURRENT_COMP + OVERHEAD) / (BILLABLE_CEILING * hourly_rate))

# ── Outcomes ─────────────────────────────────────────────────────────────────
d.outcome("net_steady_state_avg",        net_steady_state)
d.outcome("ramp_deficit",                ramp_deficit)
d.outcome("net_3yr_cumulative_diff",     net_3yr_diff)
d.outcome("breakeven_utilization",       breakeven_util)
d.outcome("gross_revenue_yr1",           gross_yr1)
d.outcome("net_freelance_yr2",           net_yr2)
d.outcome("net_freelance_yr3",           net_yr3)

# ── Constraints ──────────────────────────────────────────────────────────────
d.constraint("steady_state_beats_comp",
    net_steady_state > CURRENT_COMP,
    severity="critical")

d.constraint("ramp_deficit_under_50k",
    ramp_deficit < 50_000,
    severity="warning")

d.constraint("positive_3yr_outcome",
    net_3yr_diff > 0,
    severity="warning")

d.constraint("breakeven_util_achievable",
    breakeven_util < 0.75,
    severity="critical")

# ── Run ───────────────────────────────────────────────────────────────────────
results = d.run(n=20_000, seed=42)
d.report(results)
