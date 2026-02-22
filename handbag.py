"""
Decision: LV Neverfull MM vs Gucci Marmont
Frame:    Investment + happiness + resale over 5+ years
Budget:   10,000 AUD
Date:     2026-02-22

Market benchmarks (AUD, new retail 2026)
-----------------------------------------
LV Neverfull MM:
  New retail ~3,200–3,800 AUD (approx USD 2,000-2,400 at 0.63 rate)
  Resale: one of LV's best-performing styles; frequently 80-105% of retail
  in excellent condition. Modelled 75–105%, most likely 90%.

Gucci Marmont (medium shoulder):
  New retail ~2,600–3,200 AUD (approx USD 1,650-2,000)
  Resale: trend-sensitive, has declined in demand since peak ~2020.
  Typically 40-65% of retail on secondhand market. Modelled 35–65%, mode 50%.

Happiness: 1-10 enjoyment score over holding period
  Neverfull: classic/workhorse tote -- functional but less fashion-forward (6-8)
  Marmont: GG quilted leather, iconic matelassé -- more distinctive (7-9)
  (adjust via the triangular bounds if your preferences differ)

Happiness dollar rate: 150 AUD per happiness-point-year
  e.g. score 8, hold 6 yrs = 8 * 6 * 150 = $7,200 of use value

Total value = happiness_value - net_cost
  Higher is better.
"""

from decide import Decision, fixed, uniform, normal, triangular

HAPPINESS_RATE = 150  # AUD per happiness-point-year

# ── Louis Vuitton Neverfull MM ─────────────────────────────────────────────────
lv = Decision("LV Neverfull MM")

lv_price      = lv.assume("purchase_price",  triangular(3200, 3500, 3800), unit="aud",   notes="New retail AUD 2026; LV has raised prices steadily")
lv_resale_pct = lv.assume("resale_pct",      triangular(0.75, 0.90, 1.05), unit="ratio", notes="Neverfull is LV's best reseller; classics hold 80-100%+")
lv_happiness  = lv.assume("happiness_score", triangular(6, 7, 8),          unit="pts",   notes="1-10 enjoyment; functional classic, less trend-driven")
lv_years      = lv.assume("years_held",      uniform(5, 7),                unit="yrs",   notes="Holding period")

lv_resale     = lv.derive("resale_value",    lv_price * lv_resale_pct)
lv_net_cost   = lv.derive("net_cost",        lv_price - lv_resale)
lv_hap_value  = lv.derive("happiness_value", lv_happiness * lv_years * HAPPINESS_RATE)
lv_total      = lv.derive("total_value",     lv_hap_value - lv_net_cost)
lv_roi        = lv.derive("roi_pct",         (lv_resale - lv_price) / lv_price * 100)

lv.outcome("net_cost_aud",    lv_net_cost)
lv.outcome("resale_value",    lv_resale)
lv.outcome("happiness_value", lv_hap_value)
lv.outcome("total_value",     lv_total)
lv.outcome("roi_pct",         lv_roi)

lv.constraint("positive_roi", lv_resale > lv_price, severity="warning")

lv_results = lv.run(n=20_000, seed=42)
lv.report(lv_results)

# ── Gucci Marmont Medium ───────────────────────────────────────────────────────
gc = Decision("Gucci Marmont")

gc_price      = gc.assume("purchase_price",  triangular(2600, 2900, 3200), unit="aud",   notes="New retail AUD 2026 for medium shoulder bag")
gc_resale_pct = gc.assume("resale_pct",      triangular(0.35, 0.50, 0.65), unit="ratio", notes="Marmont trend peaked ~2020; resale soft at 40-60% retail")
gc_happiness  = gc.assume("happiness_score", triangular(7, 8, 9),          unit="pts",   notes="1-10 enjoyment; iconic quilted leather, distinctive aesthetic")
gc_years      = gc.assume("years_held",      uniform(5, 7),                unit="yrs",   notes="Holding period")

gc_resale     = gc.derive("resale_value",    gc_price * gc_resale_pct)
gc_net_cost   = gc.derive("net_cost",        gc_price - gc_resale)
gc_hap_value  = gc.derive("happiness_value", gc_happiness * gc_years * HAPPINESS_RATE)
gc_total      = gc.derive("total_value",     gc_hap_value - gc_net_cost)
gc_roi        = gc.derive("roi_pct",         (gc_resale - gc_price) / gc_price * 100)

gc.outcome("net_cost_aud",    gc_net_cost)
gc.outcome("resale_value",    gc_resale)
gc.outcome("happiness_value", gc_hap_value)
gc.outcome("total_value",     gc_total)
gc.outcome("roi_pct",         gc_roi)

gc.constraint("positive_roi", gc_resale > gc_price, severity="warning")

gc_results = gc.run(n=20_000, seed=42)
gc.report(gc_results)
