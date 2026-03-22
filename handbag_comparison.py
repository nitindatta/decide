from decide import Decision, fixed, uniform, normal, triangular

d = Decision("Gucci vs Louis Vuitton Handbag Purchase")

# --- Purchase Price (same range for both brands) ---
purchase_price = d.assume("purchase_price", uniform(800, 2000), unit="usd",
                          notes="Mid-range luxury price band, both brands")

# --- Style Mix: 0=trendy, 1=classic (Bernoulli-like via uniform 0-1 threshold) ---
# We model the 50/50 classic/trendy split as a continuous blend weight
# classic_weight = 1 means pure classic, 0 means pure trendy
classic_weight = d.assume("classic_weight", uniform(0, 1),
                          notes="0=fully trendy, 1=fully classic (50/50 split on average)")

# --- LV Resale Retention ---
# classic: 60-85%, trendy: 35-55% — weighted blend by classic_weight
lv_retention_classic = d.assume("lv_retention_classic", uniform(0.60, 0.85),
                                unit="pct", notes="LV classic model resale retention")
lv_retention_trendy  = d.assume("lv_retention_trendy",  uniform(0.35, 0.55),
                                unit="pct", notes="LV trendy model resale retention")

# --- Gucci Resale Retention ---
gucci_retention_classic = d.assume("gucci_retention_classic", uniform(0.40, 0.65),
                                   unit="pct", notes="Gucci classic model resale retention")
gucci_retention_trendy  = d.assume("gucci_retention_trendy",  uniform(0.20, 0.45),
                                   unit="pct", notes="Gucci trendy model resale retention")

# --- Style Longevity Score (1-10) ---
lv_longevity_classic    = d.assume("lv_longevity_classic",    uniform(7, 10),
                                   unit="score", notes="LV classic style longevity 1-10")
lv_longevity_trendy     = d.assume("lv_longevity_trendy",     uniform(3, 6),
                                   unit="score", notes="LV trendy style longevity 1-10")
gucci_longevity_classic = d.assume("gucci_longevity_classic", uniform(6, 9),
                                   unit="score", notes="Gucci classic style longevity 1-10")
gucci_longevity_trendy  = d.assume("gucci_longevity_trendy",  uniform(2, 5),
                                   unit="score", notes="Gucci trendy style longevity 1-10")

# --- Brand Prestige Trajectory (multiplier over 5 years) ---
# LV: stable +/-10%  => normal centered at 1.0, std 0.05 (so ~95% within +/-10%)
# Gucci: volatile +/-25% => normal centered at 1.0, std 0.125
lv_prestige_mult    = d.assume("lv_prestige_mult",    normal(1.0, 0.05),
                               unit="multiplier", notes="LV brand prestige trajectory (+/-10%)")
gucci_prestige_mult = d.assume("gucci_prestige_mult", normal(1.0, 0.125),
                               unit="multiplier", notes="Gucci brand prestige trajectory (+/-25%)")

# --- Craftsmanship Satisfaction (0-1 scale, drawn from distributions) ---
# LV: high canvas durability, weaker leather => moderate-high, less variance
lv_craft    = d.assume("lv_craft",    normal(0.75, 0.07),
                       unit="score", notes="LV craftsmanship satisfaction 0-1")
# Gucci: variable leather quality => wider variance, lower mean
gucci_craft = d.assume("gucci_craft", normal(0.65, 0.12),
                       unit="score", notes="Gucci craftsmanship satisfaction 0-1")

# -----------------------------------------------------------------------
# DERIVED: blended retention (classic_weight blends classic and trendy)
# -----------------------------------------------------------------------
lv_retention    = d.derive("lv_retention",
                            classic_weight * lv_retention_classic +
                            (1 - classic_weight) * lv_retention_trendy)

gucci_retention = d.derive("gucci_retention",
                            classic_weight * gucci_retention_classic +
                            (1 - classic_weight) * gucci_retention_trendy)

# --- Resale Value after 3 years ---
lv_resale_value    = d.derive("lv_resale_value",    purchase_price * lv_retention)
gucci_resale_value = d.derive("gucci_resale_value", purchase_price * gucci_retention)

# --- Net Cost of Ownership (purchase minus resale) ---
lv_net_cost    = d.derive("lv_net_cost",    purchase_price - lv_resale_value)
gucci_net_cost = d.derive("gucci_net_cost", purchase_price - gucci_resale_value)

# --- Blended Style Longevity ---
lv_longevity    = d.derive("lv_longevity",
                            classic_weight * lv_longevity_classic +
                            (1 - classic_weight) * lv_longevity_trendy)
gucci_longevity = d.derive("gucci_longevity",
                            classic_weight * gucci_longevity_classic +
                            (1 - classic_weight) * gucci_longevity_trendy)

# --- Overall Satisfaction Score (0-100 composite) ---
# Components (each normalised to 0-1 then weighted):
#   1. Resale efficiency  (retention rate)          weight 35%
#   2. Style longevity    (longevity / 10)           weight 35%
#   3. Brand prestige stability (1 - abs volatility) weight 15%
#   4. Craftsmanship satisfaction                    weight 15%
#
# Prestige stability: penalise distance from 1.0 (ideal = no change)
lv_prestige_stability    = d.derive("lv_prestige_stability",
                                    1 - (lv_prestige_mult - 1) * (lv_prestige_mult - 1) * 100)
gucci_prestige_stability = d.derive("gucci_prestige_stability",
                                    1 - (gucci_prestige_mult - 1) * (gucci_prestige_mult - 1) * 100)

lv_satisfaction = d.derive("lv_satisfaction",
                            (lv_retention    * 0.35 +
                             lv_longevity / 10 * 0.35 +
                             lv_prestige_stability * 0.15 +
                             lv_craft * 0.15) * 100)

gucci_satisfaction = d.derive("gucci_satisfaction",
                              (gucci_retention    * 0.35 +
                               gucci_longevity / 10 * 0.35 +
                               gucci_prestige_stability * 0.15 +
                               gucci_craft * 0.15) * 100)

# -----------------------------------------------------------------------
# OUTCOMES
# -----------------------------------------------------------------------
d.outcome("lv_net_cost_usd",       lv_net_cost)
d.outcome("gucci_net_cost_usd",    gucci_net_cost)
d.outcome("lv_satisfaction_score", lv_satisfaction)
d.outcome("gucci_satisfaction_score", gucci_satisfaction)
d.outcome("cost_advantage_lv",     gucci_net_cost - lv_net_cost)   # positive = LV cheaper to own
d.outcome("satisfaction_advantage_lv", lv_satisfaction - gucci_satisfaction)

# -----------------------------------------------------------------------
# CONSTRAINTS
# -----------------------------------------------------------------------
d.constraint("lv_net_cost_under_1500",
             lv_net_cost < 1500,
             severity="warning")

d.constraint("gucci_net_cost_under_1500",
             gucci_net_cost < 1500,
             severity="warning")

d.constraint("lv_satisfaction_above_50",
             lv_satisfaction > 50,
             severity="critical")

d.constraint("gucci_satisfaction_above_50",
             gucci_satisfaction > 50,
             severity="critical")

d.constraint("lv_retention_above_40pct",
             lv_retention > 0.40,
             severity="warning")

d.constraint("gucci_retention_above_30pct",
             gucci_retention > 0.30,
             severity="warning")
