"""LangChain as harness: multimodal AI app, 10 engineers, 5yr exp, 2-week deadline."""

from decide import Decision, triangular

d = Decision("LangChain Harness")

# -- Ramp-up --
# LCEL, chain composition, callback/tracing patterns take time even for experienced devs
ramp_up = d.assume("ramp_up_weeks", triangular(0.5, 1.0, 2.0), unit="weeks",
                   notes="Learning LCEL, Runnables, LangChain-specific patterns and gotchas")

# -- Core development --
# Faster scaffolding for standard patterns; slower when hitting abstraction edges
core_dev = d.assume("core_dev_weeks", triangular(0.5, 0.75, 1.5), unit="weeks",
                    notes="Building pipeline with LangChain primitives -- faster happy path")

# -- Multimodal penalty --
# LangChain multimodal support is patchier -- image handling, tool schemas, message formats
# often require workarounds or dropping down to raw API anyway
multimodal_penalty = d.assume("multimodal_penalty_weeks", triangular(0.5, 1.5, 4.0), unit="weeks",
                              notes="Multimodal workflows hit abstraction limits; workarounds needed")

# -- Output quality --
# Abstraction layer affects prompt formatting, message structure, sampling control
quality = d.assume("quality_score", triangular(60, 73, 87), unit="score/100",
                   notes="Abstraction layer limits fine-grained control; prompt fidelity degraded")

# -- Monthly maintenance post-launch --
# LangChain has a well-documented history of breaking changes across minor versions
monthly_maint = d.assume("monthly_maintenance_hrs", triangular(35, 60, 120), unit="hrs/month",
                         notes="Framework version churn, dependency conflicts, breaking API changes")

# -- Derived --
weeks_to_prototype = d.derive("weeks_to_prototype", ramp_up + core_dev + multimodal_penalty)
six_month_maint = d.derive("six_month_maintenance_hrs", monthly_maint * 6)

# -- Outcomes --
d.outcome("weeks_to_prototype", weeks_to_prototype)
d.outcome("quality_score", quality)
d.outcome("six_month_maintenance_hrs", six_month_maint)

# -- Constraints --
d.constraint("hits_2wk_deadline", weeks_to_prototype <= 2, severity="critical")

if __name__ == "__main__":
    results = d.run(n=20_000, seed=42)
    d.report(results)
