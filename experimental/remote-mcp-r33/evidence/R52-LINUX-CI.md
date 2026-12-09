# R51.1 and R52 — observed Linux CI, 2026-12-09

- R51.1: https://github.com/mmxb88/CTXVYR-public/actions/runs/48361321938; code ff739207ddb4d421a582d3481ddea0240468b726, job 148508338462. 26/26 Python tests passed, including private configuration secret separation.
- R52: https://github.com/mmxb88/CTXVYR-public/actions/runs/48362324570; code e69fbe204d18beedfbf95a5aabb4b4fec5f15f42, job 148511965944. 28/28 Python tests passed. The two new tests exercised a genuine loopback HTTPS approval application with a simulated OAuth provider. Revoked access, unavailable introspection, duplicate JSON members and attempted writes were refused; the vault head was unchanged. These are not genuine Keycloak or Stripe observations.

The R47 admitted artifact and R50 provider evidence remain unchanged. Public routing, permanent service and external client admission remain blocked pending real-provider and restart evidence.
