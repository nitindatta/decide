"""Should I build an internal tool or buy a SaaS solution?"""

from decide import Decision, normal, triangular, uniform

d = Decision("Build internal tool")

# Assumptions
dev_weeks = d.assume("dev_weeks", triangular(8, 14, 24), unit="weeks",
                     notes="Engineering time to build in-house")
dev_cost_per_week = d.assume("dev_cost_per_week", uniform(3_000, 6_000), unit="usd",
                             notes="Fully loaded weekly engineering cost")
maintenance_pct = d.assume("annual_maintenance_pct", uniform(0.15, 0.30),
                           notes="Annual maintenance as fraction of build cost")
saas_monthly = d.assume("saas_monthly_cost", uniform(500, 2_000), unit="usd",
                        notes="Monthly SaaS subscription fee")
saas_setup = d.assume("saas_setup_cost", uniform(2_000, 10_000), unit="usd",
                      notes="One-time SaaS integration/migration cost")
time_horizon = d.assume("time_horizon_years", triangular(2, 3, 5), unit="years",
                        notes="How long we expect to use this tool")
productivity_gain = d.assume("custom_productivity_multiplier", normal(mean=1.2, std=0.15),
                             notes="Productivity advantage of custom-built vs SaaS")

# Derived
build_cost = d.derive("build_cost", dev_weeks * dev_cost_per_week)
annual_maintenance = d.derive("annual_maintenance", build_cost * maintenance_pct)
total_build_cost = d.derive("total_build_cost",
                            build_cost + annual_maintenance * time_horizon)
total_saas_cost = d.derive("total_saas_cost",
                           saas_setup + saas_monthly * 12 * time_horizon)

# Outcomes
d.outcome("build_total", total_build_cost)
d.outcome("saas_total", total_saas_cost)
d.outcome("cost_difference", total_build_cost - total_saas_cost)
d.outcome("productivity_gain", productivity_gain)

# Constraints
d.constraint("build_under_200k", total_build_cost < 200_000, severity="warning")
d.constraint("saas_cheaper", total_saas_cost < total_build_cost, severity="warning")

if __name__ == "__main__":
    results = d.run(n=20_000, seed=42)
    d.report(results)
