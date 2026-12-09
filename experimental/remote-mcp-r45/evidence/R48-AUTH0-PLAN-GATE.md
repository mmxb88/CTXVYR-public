# R48 — Auth0 tenant admission (2026-12-09)

The signed-in dashboard and New Tenant dialog both reported that the current plan's tenant limit was reached; the Create control was disabled. No second tenant, application, API, test user, or OAuth exchange was created. The existing separate tenant was not modified or reused. No upgrade was purchased. The configured external resource audience, real OAuth qualification and public routing remain gated. This is an observed account-specific limit, not a general claim about Auth0 plans.
