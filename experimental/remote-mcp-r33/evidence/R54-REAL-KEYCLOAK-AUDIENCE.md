# R54 real Keycloak audience qualification — 2026-12-09

Run https://github.com/mmxb88/CTXVYR-public/actions/runs/48368806370, job 148534994789; source 7755222e305cf4b2a31cecdbf4cfc7b37a2ea8e2.

Observed Keycloak 26.8.2 image digest: sha256:b12c63c23040beff917078db3d32acfefae21383dc96362cd4b47dd7a9e3ec43.

Six functional checks passed: exact verified HTTPS issuer, exact metadata token/introspection endpoints, signed sole resource audience, active introspection by exact resource URI client using form authentication and matching subject, inactive/refused unrelated client, refusal of wrong secret. The provider printed R54_PROVIDER_AUDIENCE_GATE=PASS. These were real service-account tokens in a disposable instance; no browser flow or CTXVYR approval service admission was verified. The signed audience check permits a scalar or single-element array; exact browser token shape and client_id claim remain to qualify.

Overall Actions conclusion was FAILURE because the EXIT cleanup could not remove fixture directories owned by the container UID. No functional failure was observed. Commit 31243757a2dc5f7af893577f2d62780ddcf44b9c corrects cleanup and pins the observed image digest; a new result is needed. Do not report the original run as green. No production accounts, payments, permanent service or public deployment.
