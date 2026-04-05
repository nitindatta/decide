"""
Freelance decision simulation: Should a knowledge worker quit their job to freelance full-time?
Uses numpy Monte Carlo, 10,000 iterations, seed=42.
"""

import json
import numpy as np

rng = np.random.default_rng(42)
N = 10_000

# Fixed parameters
MONTHLY_BURN = 4500.0
STARTING_CASH = 27_000.0
BENEFITS_DELTA_MONTHLY = 1000.0
OVERHEAD_MONTHLY = 417.0
TAX_PREMIUM = 0.06
SALARY_TAKEHOME_MONTHLY = 5600.0
SALARY_TAKEHOME_ANNUAL = 67_200.0

# --- Draw all uncertain variables ---

def triangular_samples(low, mode, high, n):
    """Draw n samples from a triangular distribution."""
    c = (mode - low) / (high - low)
    return rng.triangular(low, mode, high, size=n)

month1_revenue = triangular_samples(0, 1500, 6000, N)
ramp_rate = triangular_samples(0.10, 0.18, 0.35, N)
volatility_cv = triangular_samples(0.10, 0.22, 0.40, N)
# time_to_first_client is informational; we use it to zero out early months below
time_to_first_client_weeks = triangular_samples(2, 6, 16, N)
stabilization_month = triangular_samples(6, 11, 20, N).astype(int)
stabilization_month = np.clip(stabilization_month, 1, 35)

# Year-3 income multiple vs salary (used to anchor post-stabilization mean)
year3_multiple = triangular_samples(0.8, 1.4, 3.5, N)
year3_gross_target = year3_multiple * SALARY_TAKEHOME_ANNUAL  # annualized net target → gross target proxy

# --- Simulate 36 months for each iteration ---

survived_12m = np.zeros(N, dtype=bool)
survived_36m = np.zeros(N, dtype=bool)
months_to_match = np.full(N, np.nan)
year1_net_income = np.zeros(N)
year3_net_income = np.zeros(N)
cash_at_month_12 = np.zeros(N)

for i in range(N):
    r0 = month1_revenue[i]
    rr = ramp_rate[i]
    cv = volatility_cv[i]
    stab_m = stabilization_month[i]          # month index (1-based) when ramp ends
    ttfc_months = time_to_first_client_weeks[i] / 4.0  # convert weeks → months

    # Post-stabilization mean gross revenue (monthly)
    stab_gross_monthly = year3_gross_target[i] / 12.0

    cash = STARTING_CASH
    net_incomes = []
    gross_revenues = []
    busted = False

    for m in range(1, 37):  # months 1 through 36
        # --- Gross revenue this month ---
        if m <= ttfc_months:
            # No revenue yet; still searching for first client
            gross = 0.0
        elif m <= stab_m:
            # Ramp phase
            base = r0 * (1.0 + rr) ** (m - 1)
            noise = rng.normal(0.0, cv * max(base, 0.0))
            gross = max(base + noise, 0.0)
        else:
            # Stabilized phase: mean anchored to year-3 target, with CV volatility
            base = stab_gross_monthly
            noise = rng.normal(0.0, cv * base)
            gross = max(base + noise, 0.0)

        gross_revenues.append(gross)

        # --- Net income this month ---
        net = gross * (1.0 - TAX_PREMIUM) - BENEFITS_DELTA_MONTHLY - OVERHEAD_MONTHLY
        net_incomes.append(net)

        # --- Cash position ---
        cash = cash + net - MONTHLY_BURN
        if cash < 0.0:
            cash = 0.0
            if not busted:
                busted = True
                bust_month = m

        if m == 12:
            cash_at_month_12[i] = cash

    # survived checks
    survived_12m[i] = not busted or bust_month > 12
    survived_36m[i] = not busted

    # year1 and year3 net income
    year1_net_income[i] = sum(net_incomes[0:12])
    year3_net_income[i] = sum(net_incomes[24:36])

    # months_to_match_salary: first month where 3-month rolling avg net >= 5600
    for m_idx in range(2, 36):  # need at least 3 months
        window = net_incomes[m_idx - 2: m_idx + 1]
        if np.mean(window) >= SALARY_TAKEHOME_MONTHLY:
            months_to_match[i] = m_idx + 1  # 1-based month number
            break

# --- Aggregate results ---

net_income_vs_salary_year3 = year3_net_income / SALARY_TAKEHOME_ANNUAL

quit_recommended = survived_36m & (net_income_vs_salary_year3 >= 1.0)

p_survive_12m = float(np.mean(survived_12m))
p_survive_36m = float(np.mean(survived_36m))

# p_match within 18m: months_to_match <= 18 and not NaN
p_match_18m = float(np.mean(months_to_match <= 18))
p_match_36m = float(np.mean(months_to_match <= 36))

p_quit_recommended = float(np.mean(quit_recommended))

valid_match = months_to_match[~np.isnan(months_to_match)]
median_months = float(np.median(valid_match)) if len(valid_match) > 0 else None

results = {
    "n_iterations": N,
    "p_survive_12m": round(p_survive_12m, 4),
    "p_survive_36m": round(p_survive_36m, 4),
    "p_match_salary_within_18m": round(p_match_18m, 4),
    "p_match_salary_within_36m": round(p_match_36m, 4),
    "p_quit_recommended": round(p_quit_recommended, 4),
    "median_months_to_match_salary": round(median_months, 1) if median_months is not None else None,
    "year1_net_income_p10": round(float(np.percentile(year1_net_income, 10)), 2),
    "year1_net_income_p50": round(float(np.percentile(year1_net_income, 50)), 2),
    "year1_net_income_p90": round(float(np.percentile(year1_net_income, 90)), 2),
    "year3_net_income_p10": round(float(np.percentile(year3_net_income, 10)), 2),
    "year3_net_income_p50": round(float(np.percentile(year3_net_income, 50)), 2),
    "year3_net_income_p90": round(float(np.percentile(year3_net_income, 90)), 2),
    "cash_at_12m_p10": round(float(np.percentile(cash_at_month_12, 10)), 2),
    "cash_at_12m_p50": round(float(np.percentile(cash_at_month_12, 50)), 2),
    "cash_at_12m_p90": round(float(np.percentile(cash_at_month_12, 90)), 2),
    "salary_equiv_annual": SALARY_TAKEHOME_ANNUAL,
    "starting_runway_months": 6,
    "assumptions": {
        "monthly_burn": MONTHLY_BURN,
        "starting_cash": STARTING_CASH,
        "benefits_delta_monthly": BENEFITS_DELTA_MONTHLY,
        "overhead_monthly": OVERHEAD_MONTHLY,
        "tax_premium": TAX_PREMIUM,
    },
}

out_path = "/home/droid/work/dec/freelance_decision_results.json"
with open(out_path, "w") as f:
    json.dump(results, f, indent=2)

print(f"Saved results to {out_path}")
print(json.dumps(results, indent=2))
