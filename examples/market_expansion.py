"""Should I expand into a new market?"""

from decide import Decision, normal, triangular, uniform

d = Decision("Expand to new market")

# Assumptions
market_size = d.assume("market_size", uniform(10_000, 50_000), unit="users",
                       notes="Estimated addressable market in target region")
conversion = d.assume("conversion_rate", triangular(0.01, 0.03, 0.08),
                      notes="Expected signup-to-paid conversion rate")
price = d.assume("price", normal(mean=49, std=10), unit="usd",
                 notes="Monthly subscription price")
fixed_cost = d.assume("fixed_cost", uniform(100_000, 300_000), unit="usd",
                      notes="One-time setup and launch costs")
monthly_opex = d.assume("monthly_opex", uniform(5_000, 15_000), unit="usd",
                        notes="Ongoing monthly operating expenses")

# Derived
revenue = d.derive("revenue", market_size * conversion * price)
annual_opex = d.derive("annual_opex", monthly_opex * 12)

# Outcomes
d.outcome("net_profit_year1", revenue - fixed_cost - annual_opex)
d.outcome("revenue", revenue)

# Constraints
d.constraint("profitable", revenue > fixed_cost + annual_opex, severity="critical")
d.constraint("min_revenue", revenue > 50_000, severity="warning")

if __name__ == "__main__":
    results = d.run(n=20_000, seed=42)
    d.report(results)
