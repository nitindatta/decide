from decide import Decision, fixed, uniform, normal, triangular

d = Decision("Career AI Transition: Quit Now vs Upskill vs Hybrid")

# --- Shared uncertain quantities ---
starting_salary    = d.assume("starting_salary",    triangular(130000, 145000, 180000), unit="usd/yr")
ai_raise_rate      = d.assume("ai_raise_rate",      uniform(0.05, 0.15),               unit="pct/yr")
fallback_salary    = d.assume("fallback_salary",    triangular(75000, 82000, 90000),    unit="usd/yr")
current_raise_rate = d.assume("current_raise_rate", uniform(0.02, 0.05),               unit="pct/yr")
burn_rate          = d.assume("burn_rate",          triangular(3500, 4500, 5500),       unit="usd/mo")

# PATH A assumptions
time_to_ready_A  = d.assume("time_to_ready_A",  triangular(3,  5,  8),  unit="months")
search_duration_A = d.assume("search_duration_A", triangular(1,  3,  6),  unit="months")
bernoulli_A      = d.assume("bernoulli_A",       uniform(0, 1),          unit="probability")

# PATH B assumptions
time_to_ready_B   = d.assume("time_to_ready_B",  triangular(10, 15, 24), unit="months")
search_duration_B = d.assume("search_duration_B", triangular(2,  4,  8),  unit="months")
bernoulli_B       = d.assume("bernoulli_B",       uniform(0, 1),          unit="probability")

# PATH C assumptions
time_to_ready_C   = d.assume("time_to_ready_C",  triangular(2,  4,  6),  unit="months")
search_duration_C = d.assume("search_duration_C", triangular(1,  3,  5),  unit="months")
bernoulli_C       = d.assume("bernoulli_C",       uniform(0, 1),          unit="probability")

# --- Derived: totals and success flags ---
total_time_A = d.derive("total_time_A", time_to_ready_A + search_duration_A)
total_time_B = d.derive("total_time_B", time_to_ready_B + search_duration_B)
total_time_after_quit_C = d.derive("total_time_after_quit_C", time_to_ready_C + search_duration_C)

# Success: Bernoulli threshold AND time constraint
# success_A = bernoulli < 0.68 AND total_time <= 12
success_A_raw = d.derive("success_A_raw", (bernoulli_A < 0.68) * (total_time_A <= 12))
success_B_raw = d.derive("success_B_raw", (bernoulli_B < 0.65) * (total_time_B <= 60))
success_C_raw = d.derive("success_C_raw", (bernoulli_C < 0.72) * (total_time_after_quit_C <= 12))

# Savings / ruin flags
savings_ruin_A = d.derive("savings_ruin_A", total_time_A > 12)
savings_ruin_C = d.derive("savings_ruin_C", total_time_after_quit_C > 12)

# --- Earnings computations (month-by-month sums) ---
# We encode these as derived scalar expressions using closed-form geometric series logic.
# monthly_income compounding annually: in month m (1-indexed),
# the annualised salary in year y (0-indexed) = base * (1+rate)^y, so monthly = base*(1+rate)^floor((m-1)/12)/12

# Helper: we compute earnings as a sum over 60 months using Python list comprehensions,
# building node expressions that DECIDE can evaluate per sample.

MONTHS = 60
CURRENT_SALARY = 90000  # known constant

# PATH A earnings
def build_earnings_A(tth, suc, sal, ai_r, fall, cur_r):
    """
    Returns a single expression for total 60-month earnings under Path A.
    tth = total_time_to_hire (node)
    suc = success flag (node, 0 or 1)
    """
    monthly_earn = []
    for m in range(1, MONTHS + 1):
        yr = (m - 1) // 12  # 0-indexed year
        # income if success: 0 during gap, then starting_salary compounding
        # income if failure: 0 during gap, then fallback compounding
        # In month m:
        #   if m <= min(tth, 12): 0
        #   elif success: starting_salary*(1+ai_r)^yr / 12
        #   else: fallback*(1+cur_r)^yr / 12

        in_gap = (m <= 12) * (m <= tth)           # 1 if in gap (capped at 12)
        ai_monthly  = sal  * ((1 + ai_r)  ** yr) / 12
        fall_monthly = fall * ((1 + cur_r) ** yr) / 12

        earn_m = (1 - in_gap) * (suc * ai_monthly + (1 - suc) * fall_monthly)
        monthly_earn.append(earn_m)
    return sum(monthly_earn)

# PATH B earnings
def build_earnings_B(tth, suc, sal, ai_r, cur_r):
    monthly_earn = []
    for m in range(1, MONTHS + 1):
        yr = (m - 1) // 12
        # While upskilling (months 1..min(tth,60)): current_salary compounding
        # If success and past tth: starting_salary compounding
        # If failure: always current_salary compounding

        still_current = m <= tth   # 1 if still at current job or searching
        ai_monthly   = sal           * ((1 + ai_r)  ** yr) / 12
        cur_monthly  = CURRENT_SALARY * ((1 + cur_r) ** yr) / 12

        earn_m = still_current * cur_monthly + (1 - still_current) * (
            suc * ai_monthly + (1 - suc) * cur_monthly
        )
        monthly_earn.append(earn_m)
    return sum(monthly_earn)

# PATH C earnings
def build_earnings_C(tth_after_quit, suc, sal, ai_r, fall, cur_r):
    SIDE_PHASE = 7  # months at current salary before quitting
    monthly_earn = []
    for m in range(1, MONTHS + 1):
        yr = (m - 1) // 12
        ai_monthly   = sal           * ((1 + ai_r)  ** yr) / 12
        cur_monthly  = CURRENT_SALARY * ((1 + cur_r) ** yr) / 12
        fall_monthly = fall           * ((1 + cur_r) ** yr) / 12

        # Months 1-7: current salary
        in_side_phase = m <= SIDE_PHASE
        # Months 8 to 7+tth_after_quit: $0
        in_gap = (m > SIDE_PHASE) * (m <= SIDE_PHASE + tth_after_quit)
        # After gap: success -> ai salary, failure -> fallback
        post_gap = (m > SIDE_PHASE + tth_after_quit)

        earn_m = (
            in_side_phase * cur_monthly
            + in_gap * 0
            + post_gap * (suc * ai_monthly + (1 - suc) * fall_monthly)
        )
        monthly_earn.append(earn_m)
    return sum(monthly_earn)

earnings_A_expr = build_earnings_A(total_time_A, success_A_raw, starting_salary, ai_raise_rate, fallback_salary, current_raise_rate)
earnings_B_expr = build_earnings_B(total_time_B, success_B_raw, starting_salary, ai_raise_rate, current_raise_rate)
earnings_C_expr = build_earnings_C(total_time_after_quit_C, success_C_raw, starting_salary, ai_raise_rate, fallback_salary, current_raise_rate)

earnings_A = d.derive("earnings_A", earnings_A_expr)
earnings_B = d.derive("earnings_B", earnings_B_expr)
earnings_C = d.derive("earnings_C", earnings_C_expr)

A_minus_B = d.derive("A_minus_B", earnings_A - earnings_B)
C_minus_B = d.derive("C_minus_B", earnings_C - earnings_B)
A_minus_C = d.derive("A_minus_C", earnings_A - earnings_C)

# --- Outcomes ---
d.outcome("earnings_A", earnings_A)
d.outcome("earnings_B", earnings_B)
d.outcome("earnings_C", earnings_C)
d.outcome("A_minus_B",  A_minus_B)
d.outcome("C_minus_B",  C_minus_B)
d.outcome("A_minus_C",  A_minus_C)
d.outcome("savings_ruin_A", savings_ruin_A)
d.outcome("savings_ruin_C", savings_ruin_C)

# --- Constraints ---
d.constraint("path_A_solvent",    savings_ruin_A < 0.5,  severity="warning")
d.constraint("path_C_solvent",    savings_ruin_C < 0.5,  severity="warning")
d.constraint("A_beats_B_median",  A_minus_B > 0,         severity="warning")
d.constraint("C_beats_B_median",  C_minus_B > 0,         severity="warning")
