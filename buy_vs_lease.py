from decide import Decision, fixed, uniform, normal, triangular

d = Decision("Buy vs Lease Car - 3 Year Horizon")

# --- Uncertain assumptions ---

vehicle_price = d.assume("vehicle_price", triangular(35000, 40000, 45000), unit="usd", notes="mid-range new car MSRP")
depreciation_yr1_pct = d.assume("depreciation_yr1_pct", triangular(0.15, 0.20, 0.25), unit="pct", notes="fraction of price lost in year 1")
depreciation_yr23_pct = d.assume("depreciation_yr23_pct", triangular(0.08, 0.11, 0.15), unit="pct", notes="per-year depreciation for years 2-3")
loan_apr = d.assume("loan_apr", triangular(0.055, 0.070, 0.085), unit="pct", notes="annual percentage rate, prime borrower")
money_factor = d.assume("money_factor", triangular(0.0010, 0.0020, 0.0035), unit="decimal", notes="lease interest equivalent")
residual_pct = d.assume("residual_pct", triangular(0.45, 0.52, 0.60), unit="pct", notes="residual value as fraction of MSRP")
annual_miles = d.assume("annual_miles", triangular(10000, 13000, 18000), unit="miles", notes="miles driven per year")
opportunity_rate = d.assume("opportunity_rate", triangular(0.04, 0.055, 0.09), unit="pct", notes="annual return on capital not deployed")
down_payment_buy = d.assume("down_payment_buy", triangular(2000, 3500, 6000), unit="usd", notes="down payment on purchase")
lease_acq_fee = d.assume("lease_acq_fee", triangular(600, 750, 900), unit="usd", notes="lease acquisition fee")
lease_disposition_fee = d.assume("lease_disposition_fee", triangular(300, 400, 500), unit="usd", notes="lease disposition fee at end")
sales_tax_rate = d.assume("sales_tax_rate", triangular(0.06, 0.08, 0.10), unit="pct", notes="sales tax rate; varies by state")

# --- Fixed constants ---
lease_miles_cap = 12000          # standard annual cap
overage_rate = 0.20              # per mile over cap
down_payment_lease = 0           # best-practice: $0 down on lease

# ============================================================
# BUY PATH
# ============================================================

# Loan amount and monthly rate
loan_amount = d.derive("loan_amount", vehicle_price - down_payment_buy)
monthly_rate = d.derive("monthly_rate", loan_apr / 12)

# 60-month loan monthly payment using standard amortization formula:
#   pmt = P * r / (1 - (1+r)^-n)
# We build the denominator carefully to avoid node issues.
# (1 + monthly_rate)^60 computed as a derived node, then invert.
factor_60 = d.derive("factor_60", (1 + monthly_rate) ** 60)
monthly_payment_buy = d.derive(
    "monthly_payment_buy",
    loan_amount * monthly_rate * factor_60 / (factor_60 - 1)
)

# Total cash paid in first 36 months (down + 36 monthly payments)
total_paid_buy_36mo = d.derive("total_paid_buy_36mo", down_payment_buy + monthly_payment_buy * 36)

# Remaining principal after 36 payments on a 60-month loan.
# Standard formula: P_remaining = P * ((1+r)^n - (1+r)^k) / ((1+r)^n - 1)
#   where n=60, k=36
# Equivalently: P * ((1+r)^n - (1+r)^k) / ((1+r)^n - 1)
factor_36 = d.derive("factor_36", (1 + monthly_rate) ** 36)
remaining_principal_36mo = d.derive(
    "remaining_principal_36mo",
    loan_amount * (factor_60 - factor_36) / (factor_60 - 1)
)

# Market value at 36 months after depreciation
market_value_at_36mo = d.derive(
    "market_value_at_36mo",
    vehicle_price * (1 - depreciation_yr1_pct) * (1 - depreciation_yr23_pct) ** 2
)

# Tax paid at time of purchase (lump sum)
tax_on_purchase = d.derive("tax_on_purchase", vehicle_price * sales_tax_rate)

# Opportunity cost: return foregone on down payment over 3 years
opportunity_cost_buy = d.derive(
    "opportunity_cost_buy",
    down_payment_buy * ((1 + opportunity_rate) ** 3 - 1)
)

# Net cost of buying: cash out - proceeds from sale + tax + opp cost
net_cost_buy = d.derive(
    "net_cost_buy",
    total_paid_buy_36mo - market_value_at_36mo + tax_on_purchase + opportunity_cost_buy
)

# ============================================================
# LEASE PATH
# ============================================================

# Monthly depreciation component
lease_monthly_depreciation = d.derive(
    "lease_monthly_depreciation",
    (vehicle_price - vehicle_price * residual_pct) / 36
)

# Monthly finance charge component
lease_monthly_finance = d.derive(
    "lease_monthly_finance",
    (vehicle_price + vehicle_price * residual_pct) * money_factor
)

# Pre-tax monthly payment
lease_payment_pretax = d.derive(
    "lease_payment_pretax",
    lease_monthly_depreciation + lease_monthly_finance
)

# After-tax monthly payment (tax applies to each monthly payment only)
lease_payment = d.derive(
    "lease_payment",
    lease_payment_pretax * (1 + sales_tax_rate)
)

# Total lease payments over 36 months
total_lease_payments = d.derive("total_lease_payments", lease_payment * 36)

# Excess miles over cap (3-year total)
# MAX(0, (annual_miles - lease_miles_cap) * 3)
# Approximated via: excess = (annual_miles - 12000) * 3, clamped to 0
raw_excess = d.derive("raw_excess", (annual_miles - lease_miles_cap) * 3)
# DECIDE doesn't have a built-in max() node, so use the identity:
# max(0, x) = (x + abs(x)) / 2  -- works for continuous distributions
excess_miles = d.derive("excess_miles", (raw_excess + (raw_excess ** 2) ** 0.5) / 2)

overage_charges = d.derive("overage_charges", excess_miles * overage_rate)

# Net cost of leasing
net_cost_lease = d.derive(
    "net_cost_lease",
    down_payment_lease + lease_acq_fee + total_lease_payments + overage_charges + lease_disposition_fee
)

# ============================================================
# OUTPUT METRICS
# ============================================================

# cost_difference > 0 means leasing is cheaper; < 0 means buying is cheaper
cost_difference = d.derive("cost_difference", net_cost_buy - net_cost_lease)

# ============================================================
# OUTCOMES
# ============================================================

d.outcome("net_cost_buy", net_cost_buy)
d.outcome("net_cost_lease", net_cost_lease)
d.outcome("cost_difference", cost_difference)

# ============================================================
# CONSTRAINTS
# ============================================================

d.constraint("buy_cost_reasonable", net_cost_buy < 60000, severity="warning")
d.constraint("lease_cost_reasonable", net_cost_lease < 40000, severity="warning")
d.constraint("positive_equity_at_sale", market_value_at_36mo > remaining_principal_36mo, severity="warning")
