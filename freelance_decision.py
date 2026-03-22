from decide import Decision, fixed, uniform, normal, triangular

d = Decision("quit job to freelance full-time")

# --- Uncertain assumptions ---
ramp_months_raw       = d.assume("ramp_months",            triangular(3, 9, 24),         unit="months",  notes="time until freelance income >= 70% of prior salary")
utilization_rate      = d.assume("utilization_rate",       triangular(0.40, 0.55, 0.75), unit="pct",    notes="steady-state fraction of hours that are billable")
hourly_rate           = d.assume("hourly_rate",            triangular(100, 150, 250),    unit="usd",    notes="achievable hourly rate")
insurance             = d.assume("insurance",              uniform(400, 700),             unit="usd/mo", notes="monthly health insurance cost")
savings_months_runway = d.assume("savings_months_runway",  triangular(6, 12, 24),         unit="months", notes="months of expenses covered by savings")
client_loss_event     = d.assume("client_loss_event",      uniform(0, 1),                 unit="binary", notes="uniform draw; < 0.30 => client lost (Bernoulli p=0.30)")
client_loss_income_hit = d.assume("client_loss_income_hit", uniform(0.40, 0.70),          unit="pct",   notes="fraction income drops if top client is lost")
ramp_income_frac      = d.assume("ramp_income_frac",       uniform(0.2, 0.5),             unit="pct",   notes="fraction of prior salary earned during ramp")

# --- Fixed quantities ---
weekly_hours             = d.assume("weekly_hours",             fixed(45),   unit="hours/wk")
tools_accounting         = d.assume("tools_accounting",         fixed(300),  unit="usd/mo")
prior_salary_monthly     = d.assume("prior_salary_monthly",     fixed(8333), unit="usd/mo")
prior_total_comp_monthly = d.assume("prior_total_comp_monthly", fixed(9583), unit="usd/mo")
monthly_expenses         = d.assume("monthly_expenses",         fixed(5000), unit="usd/mo")

# --- Derived quantities (no unit/notes kwargs) ---

gross_monthly_revenue = d.derive(
    "gross_monthly_revenue",
    hourly_rate * weekly_hours * utilization_rate * 52 / 12
)

self_emp_tax_premium = d.derive(
    "self_emp_tax_premium",
    gross_monthly_revenue * 0.0765
)

overhead_monthly = d.derive(
    "overhead_monthly",
    self_emp_tax_premium + insurance + tools_accounting
)

net_monthly_freelance = d.derive(
    "net_monthly_freelance",
    gross_monthly_revenue - overhead_monthly
)

# Clamp ramp_months to max 12 for year-1 calculation:
#   clamped = ramp * (ramp < 12)  +  12 * (ramp >= 12)
ramp_months_clamped = d.derive(
    "ramp_months_clamped",
    (ramp_months_raw * (ramp_months_raw < 12)) + (12 * (ramp_months_raw >= 12))
)

# Bernoulli p=0.30: client_loss_event (uniform 0-1) < 0.30 => 1 (loss occurs)
client_loss_flag = d.derive(
    "client_loss_flag",
    client_loss_event < 0.30
)

# Monthly income during ramp
ramp_income = d.derive(
    "ramp_income",
    prior_salary_monthly * ramp_income_frac
)

# Post-ramp income adjusted for client-loss hit (2 months / 12 weighted impact)
post_ramp_income_adj = d.derive(
    "post_ramp_income_adj",
    net_monthly_freelance * (1 - client_loss_flag * client_loss_income_hit * 2 / 12)
)

# Year-1 cumulative net income minus expenses over 12 months
year1_cumulative_net = d.derive(
    "year1_cumulative_net",
    ramp_months_clamped * (ramp_income - monthly_expenses)
    + (12 - ramp_months_clamped) * (post_ramp_income_adj - monthly_expenses)
)

# Total savings buffer
runway_buffer = d.derive(
    "runway_buffer",
    savings_months_runway * monthly_expenses
)

# Survived year 1: cumulative net > -runway
survived_year1 = d.derive(
    "survived_year1",
    year1_cumulative_net > (runway_buffer * -1)
)

# Year-3 net income after 20% rate growth
year3_net_monthly = d.derive(
    "year3_net_monthly",
    net_monthly_freelance * 1.20
)

# Better off at 3 years vs prior total comp
better_off_at_3yr = d.derive(
    "better_off_at_3yr",
    year3_net_monthly > prior_total_comp_monthly
)

# --- Outcomes ---
d.outcome("net_monthly_freelance", net_monthly_freelance)
d.outcome("year1_cumulative_net",  year1_cumulative_net)
d.outcome("survived_year1",        survived_year1)
d.outcome("better_off_at_3yr",     better_off_at_3yr)
d.outcome("ramp_months",           ramp_months_raw)
d.outcome("utilization_rate",      utilization_rate)
d.outcome("savings_months_runway", savings_months_runway)

# --- Constraints ---
d.constraint("survives_year1",       survived_year1 > 0,        severity="critical")
d.constraint("positive_net_monthly", net_monthly_freelance > 0, severity="critical")
d.constraint("better_at_3yr",        better_off_at_3yr > 0,     severity="warning")

# --- Run ---
results = d.run(n=10_000, seed=42)
d.report(results)
