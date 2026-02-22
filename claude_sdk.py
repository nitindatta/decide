"""Claude Code SDK direct: harness for multimodal AI app, 10 engineers, 5yr exp, 2-week deadline."""

from decide import Decision, triangular

d = Decision("Claude SDK Direct")

# -- Ramp-up --
# Experienced engineers, SDK is well-documented, minimal abstraction to learn
ramp_up = d.assume("ramp_up_weeks", triangular(0.25, 0.5, 1.0), unit="weeks",
                   notes="Time for team to get fluent in raw SDK patterns and auth")

# -- Core development --
# Must hand-roll orchestration, retry logic, tool-use wiring -- but full control
core_dev = d.assume("core_dev_weeks", triangular(0.75, 1.0, 2.0), unit="weeks",
                    notes="Building pipeline, tool-use, prompt management, testing")

# -- Multimodal penalty --
# Native SDK support for vision/audio -- minimal friction
multimodal_penalty = d.assume("multimodal_penalty_weeks", triangular(0.0, 0.25, 0.75), unit="weeks",
                              notes="Edge cases in multimodal handling -- SDK exposes raw API")

# -- Output quality --
# Direct API access: full control over prompts, sampling params, tool schemas
quality = d.assume("quality_score", triangular(80, 90, 98), unit="score/100",
                   notes="No abstraction layer distorting prompts or responses")

# -- Monthly maintenance post-launch --
# Custom code, but Anthropic API is stable; no framework churn
monthly_maint = d.assume("monthly_maintenance_hrs", triangular(15, 28, 50), unit="hrs/month",
                         notes="Custom orchestration to maintain, but stable API surface")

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
