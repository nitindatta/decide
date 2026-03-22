from decide import Decision, fixed, uniform, normal, triangular

d = Decision("Buy vs Lease Car - 3 Year Horizon with Tax Treatment Scenarios")

# ============================================================
# BASE ASSUMPTIONS (carried forward from prior simulation)
# ============================================================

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

# Scenario 2: W-2 allowance tax rate
marginal_rate_s2 = d.assume("marginal_rate_s2", triangular(0.22, 0.28, 0.37), unit="pct", notes="combined marginal tax rate for W-2 earner")

# Scenario 3: Self-employed / 1099 assumptions (PERT approximated via triangular)
business_use_pct = d.assume("business_use_pct", triangular(0.40, 0.60, 0.85), unit="pct", notes="PERT(0.40, 0.60, 0.85) business use percentage")
marginal_rate_s3 = d.assume("marginal_rate_s3", triangular(0.22, 0.30, 0.40), unit="pct", notes="PERT(0.22, 0.30, 0.40) combined federal + state marginal rate")

# ============================================================
# FIXED CONSTANTS
# ============================================================

lease_miles_cap = 12000          # standard annual cap
overage_rate = 0.20              # per mile over cap
down_payment_lease = 0           # best-practice: $0 down on lease
lease_inclusion_amount = 350     # IRS table, approximate for ~$40K vehicle
irs_allowance_rate = 0.70        # standard IRS mileage rate ($/mile, approximate)
allowance_miles = 13000          # miles used for allowance calc (mode of annual_miles dist)

# ============================================================
# BUY PATH - BASE FINANCIAL MODEL
# ============================================================

loan_amount = d.derive("loan_amount", vehicle_price - down_payment_buy)
monthly_rate = d.derive("monthly_rate", loan_apr / 12)

# 60-month loan amortization
factor_60 = d.derive("factor_60", (1 + monthly_rate) ** 60)
monthly_payment_buy = d.derive(
    "monthly_payment_buy",
    loan_amount * monthly_rate * factor_60 / (factor_60 - 1)
)

# Total cash paid in first 36 months (down + 36 monthly payments)
total_paid_buy_36mo = d.derive("total_paid_buy_36mo", down_payment_buy + monthly_payment_buy * 36)

# Remaining principal after 36 payments
factor_36 = d.derive("factor_36", (1 + monthly_rate) ** 36)
remaining_principal_36mo = d.derive(
    "remaining_principal_36mo",
    loan_amount * (factor_60 - factor_36) / (factor_60 - 1)
)

# Principal repaid in first 36 months
principal_repaid_36mo = d.derive("principal_repaid_36mo", loan_amount - remaining_principal_36mo)

# Interest paid over 36 months = total payments (excl. down) minus principal repaid
interest_paid_36mo = d.derive(
    "interest_paid_36mo",
    monthly_payment_buy * 36 - principal_repaid_36mo
)

# Market value at 36 months
market_value_at_36mo = d.derive(
    "market_value_at_36mo",
    vehicle_price * (1 - depreciation_yr1_pct) * (1 - depreciation_yr23_pct) ** 2
)

# Tax paid at time of purchase
tax_on_purchase = d.derive("tax_on_purchase", vehicle_price * sales_tax_rate)

# Opportunity cost on down payment over 3 years
opportunity_cost_buy = d.derive(
    "opportunity_cost_buy",
    down_payment_buy * ((1 + opportunity_rate) ** 3 - 1)
)

# Net cost of buying (pre-tax-adjustment)
net_cost_buy = d.derive(
    "net_cost_buy",
    total_paid_buy_36mo - market_value_at_36mo + tax_on_purchase + opportunity_cost_buy
)

# ============================================================
# LEASE PATH - BASE FINANCIAL MODEL
# ============================================================

lease_monthly_depreciation = d.derive(
    "lease_monthly_depreciation",
    (vehicle_price - vehicle_price * residual_pct) / 36
)

lease_monthly_finance = d.derive(
    "lease_monthly_finance",
    (vehicle_price + vehicle_price * residual_pct) * money_factor
)

lease_payment_pretax = d.derive(
    "lease_payment_pretax",
    lease_monthly_depreciation + lease_monthly_finance
)

lease_payment = d.derive(
    "lease_payment",
    lease_payment_pretax * (1 + sales_tax_rate)
)

total_lease_payments = d.derive("total_lease_payments", lease_payment * 36)

# Overage miles: max(0, (annual_miles - 12000) * 3)
# Using identity: max(0, x) = (x + abs(x)) / 2
raw_excess = d.derive("raw_excess", (annual_miles - lease_miles_cap) * 3)
excess_miles = d.derive("excess_miles", (raw_excess + (raw_excess ** 2) ** 0.5) / 2)
overage_charges = d.derive("overage_charges", excess_miles * overage_rate)

# Net cost of leasing (pre-tax-adjustment)
net_cost_lease = d.derive(
    "net_cost_lease",
    down_payment_lease + lease_acq_fee + total_lease_payments + overage_charges + lease_disposition_fee
)

# ============================================================
# SCENARIO 1 -- Accountable Plan (tax-neutral)
# No deductions, no taxable allowance. Identical to base model.
# ============================================================

tax_savings_buy_s1 = d.derive("tax_savings_buy_s1", vehicle_price * 0)   # zero
tax_savings_lease_s1 = d.derive("tax_savings_lease_s1", vehicle_price * 0)  # zero

net_cost_buy_s1 = d.derive("net_cost_buy_taxadj_s1", net_cost_buy - tax_savings_buy_s1)
net_cost_lease_s1 = d.derive("net_cost_lease_taxadj_s1", net_cost_lease - tax_savings_lease_s1)
cost_diff_s1 = d.derive("cost_difference_taxadj_s1", net_cost_buy_s1 - net_cost_lease_s1)

# ============================================================
# SCENARIO 2 -- Flat Car Allowance (taxable W-2, TCJA, no deduction)
# allowance = 13000 * 0.70 = $9,100/yr added to W-2
# net tax cost of allowance = allowance * marginal_rate
# No personal deduction on buy or lease path.
# The allowance is INCOME, so it INCREASES net cost (you pay tax on it).
# We model it as: effective cost = base cost + tax_on_allowance - 0 deduction
# tax_savings are negative here (it's actually a tax cost), so we express:
#   net_cost_buy_taxadj = net_cost_buy + tax_cost_of_allowance
#   net_cost_lease_taxadj = net_cost_lease + tax_cost_of_allowance
# Because the allowance is the same for both paths, it shifts both equally
# but we report them separately for transparency.
# ============================================================

annual_allowance = allowance_miles * irs_allowance_rate   # 13000 * 0.70 = 9100
tax_cost_allowance_3yr = d.derive(
    "tax_cost_allowance_3yr",
    annual_allowance * 3 * marginal_rate_s2
)

# For S2: deduction = 0 for both buy and lease. Tax savings = 0 minus the allowance tax cost.
# The spec says "tax_savings_buy/lease_3yr" are reported; here they represent negative savings.
tax_savings_buy_s2 = d.derive("tax_savings_buy_s2", tax_cost_allowance_3yr * 0)   # no deduction
tax_savings_lease_s2 = d.derive("tax_savings_lease_s2", tax_cost_allowance_3yr * 0)  # no deduction

# Adjusted net costs include the extra tax burden from the allowance (hits both paths equally)
net_cost_buy_s2 = d.derive("net_cost_buy_taxadj_s2", net_cost_buy + tax_cost_allowance_3yr)
net_cost_lease_s2 = d.derive("net_cost_lease_taxadj_s2", net_cost_lease + tax_cost_allowance_3yr)
cost_diff_s2 = d.derive("cost_difference_taxadj_s2", net_cost_buy_s2 - net_cost_lease_s2)

# ============================================================
# SCENARIO 3 -- Self-Employed / 1099 (fully deductible, luxury auto limits)
# ============================================================

# Lease deduction per year
lease_payment_annual = d.derive("lease_payment_annual", lease_payment * 12)
lease_deduction_annual = d.derive(
    "lease_deduction_annual",
    (lease_payment_annual - lease_inclusion_amount) * business_use_pct
)
tax_savings_lease_s3 = d.derive(
    "tax_savings_lease_3yr",
    lease_deduction_annual * 3 * marginal_rate_s3
)

# Buy deductions with IRS luxury auto caps
# min(a, b) = (a + b - abs(a - b)) / 2
# abs(x) = (x**2)**0.5

# Year 1: min(vehicle_price * 0.20, 12400) * business_use_pct
yr1_raw_a = d.derive("yr1_raw_a", vehicle_price * 0.20)
yr1_raw_b = 12400
yr1_diff = d.derive("yr1_diff", yr1_raw_a - yr1_raw_b)
yr1_abs_diff = d.derive("yr1_abs_diff", (yr1_diff ** 2) ** 0.5)
yr1_min = d.derive("yr1_min", (yr1_raw_a + yr1_raw_b - yr1_abs_diff) / 2)
yr1_depreciation_deductible = d.derive("yr1_depreciation_deductible", yr1_min * business_use_pct)

# Year 2: min(vehicle_price * 0.32, 19800) * business_use_pct
yr2_raw_a = d.derive("yr2_raw_a", vehicle_price * 0.32)
yr2_raw_b = 19800
yr2_diff = d.derive("yr2_diff", yr2_raw_a - yr2_raw_b)
yr2_abs_diff = d.derive("yr2_abs_diff", (yr2_diff ** 2) ** 0.5)
yr2_min = d.derive("yr2_min", (yr2_raw_a + yr2_raw_b - yr2_abs_diff) / 2)
yr2_depreciation_deductible = d.derive("yr2_depreciation_deductible", yr2_min * business_use_pct)

# Year 3: min(vehicle_price * 0.192, 11800) * business_use_pct
yr3_raw_a = d.derive("yr3_raw_a", vehicle_price * 0.192)
yr3_raw_b = 11800
yr3_diff = d.derive("yr3_diff", yr3_raw_a - yr3_raw_b)
yr3_abs_diff = d.derive("yr3_abs_diff", (yr3_diff ** 2) ** 0.5)
yr3_min = d.derive("yr3_min", (yr3_raw_a + yr3_raw_b - yr3_abs_diff) / 2)
yr3_depreciation_deductible = d.derive("yr3_depreciation_deductible", yr3_min * business_use_pct)

# Interest deductible over 36 months
interest_deductible_3yr = d.derive("interest_deductible_3yr", interest_paid_36mo * business_use_pct)

# Total buy deductions
total_buy_deduction_s3 = d.derive(
    "total_buy_deduction_s3",
    yr1_depreciation_deductible + yr2_depreciation_deductible + yr3_depreciation_deductible + interest_deductible_3yr
)

tax_savings_buy_s3 = d.derive(
    "tax_savings_buy_3yr",
    total_buy_deduction_s3 * marginal_rate_s3
)

net_cost_buy_s3 = d.derive("net_cost_buy_taxadj_s3", net_cost_buy - tax_savings_buy_s3)
net_cost_lease_s3 = d.derive("net_cost_lease_taxadj_s3", net_cost_lease - tax_savings_lease_s3)
cost_diff_s3 = d.derive("cost_difference_taxadj_s3", net_cost_buy_s3 - net_cost_lease_s3)

# ============================================================
# OUTCOMES
# ============================================================

# --- Scenario 1 ---
d.outcome("s1_net_cost_buy_taxadj", net_cost_buy_s1)
d.outcome("s1_net_cost_lease_taxadj", net_cost_lease_s1)
d.outcome("s1_cost_difference_taxadj", cost_diff_s1)
d.outcome("s1_tax_savings_buy_3yr", tax_savings_buy_s1)
d.outcome("s1_tax_savings_lease_3yr", tax_savings_lease_s1)

# --- Scenario 2 ---
d.outcome("s2_net_cost_buy_taxadj", net_cost_buy_s2)
d.outcome("s2_net_cost_lease_taxadj", net_cost_lease_s2)
d.outcome("s2_cost_difference_taxadj", cost_diff_s2)
d.outcome("s2_tax_savings_buy_3yr", tax_savings_buy_s2)
d.outcome("s2_tax_savings_lease_3yr", tax_savings_lease_s2)
d.outcome("s2_tax_cost_allowance_3yr", tax_cost_allowance_3yr)

# --- Scenario 3 ---
d.outcome("s3_net_cost_buy_taxadj", net_cost_buy_s3)
d.outcome("s3_net_cost_lease_taxadj", net_cost_lease_s3)
d.outcome("s3_cost_difference_taxadj", cost_diff_s3)
d.outcome("s3_tax_savings_buy_3yr", tax_savings_buy_s3)
d.outcome("s3_tax_savings_lease_3yr", tax_savings_lease_s3)

# --- Base (for reference) ---
d.outcome("base_net_cost_buy", net_cost_buy)
d.outcome("base_net_cost_lease", net_cost_lease)
d.outcome("base_cost_difference", net_cost_buy - net_cost_lease)

# ============================================================
# CONSTRAINTS
# ============================================================

d.constraint("s1_buy_cost_reasonable", net_cost_buy_s1 < 60000, severity="warning")
d.constraint("s1_lease_cost_reasonable", net_cost_lease_s1 < 40000, severity="warning")
d.constraint("s3_lease_deduction_positive", lease_deduction_annual > 0, severity="warning")
d.constraint("s3_buy_deduction_positive", total_buy_deduction_s3 > 0, severity="warning")
d.constraint("positive_equity_at_sale", market_value_at_36mo > remaining_principal_36mo, severity="warning")
