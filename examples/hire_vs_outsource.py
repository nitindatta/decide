"""Should I hire engineers or outsource to an agency?"""

from decide import Decision, normal, triangular, uniform

d = Decision("Hire engineers")

# Assumptions
salary = d.assume("engineer_salary", uniform(120_000, 180_000), unit="usd/yr",
                  notes="Fully loaded annual cost per engineer")
num_engineers = d.assume("num_engineers", triangular(2, 2, 3),
                         notes="How many engineers to hire")
ramp_weeks = d.assume("ramp_up_weeks", triangular(2, 4, 8), unit="weeks",
                      notes="Time before new hires reach full productivity")
velocity = d.assume("story_points_per_week", normal(mean=12, std=3), unit="pts/wk",
                    notes="Team velocity once fully ramped")
duration_months = d.assume("project_duration", triangular(4, 6, 9), unit="months",
                           notes="Total project length")

# Derived
total_salary = d.derive("total_salary", salary * num_engineers * (duration_months / 12))
productive_weeks = d.derive("productive_weeks",
                            (duration_months * 4.33) - (ramp_weeks * num_engineers))
total_output = d.derive("total_output", productive_weeks * velocity)

# Outcomes
d.outcome("total_cost", total_salary)
d.outcome("total_output", total_output)
d.outcome("cost_per_point", total_salary / total_output)

# Constraints
d.constraint("budget_ok", total_salary < 500_000, severity="critical")
d.constraint("min_output", total_output > 200, severity="warning")

if __name__ == "__main__":
    results = d.run(n=20_000, seed=42)
    d.report(results)
