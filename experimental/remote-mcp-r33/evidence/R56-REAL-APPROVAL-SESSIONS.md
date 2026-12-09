# R56.3 real approval sessions — 2026-12-09

Tested commit 8201d114bc19fedae445d75b4231d0a5168f3701.
- https://github.com/mmxb88/CTXVYR-public/actions/runs/48379874146 : SUCCESS, job 148574635241.
- https://github.com/mmxb88/CTXVYR-public/actions/runs/48379873950 : SUCCESS, job 148574633642, 57/57 Python tests.

Actual Keycloak 26.8.2, pinned image digest b12c63c23040beff917078db3d32acfefae21383dc96362cd4b47dd7a9e3ec43, communicated over verified HTTPS. Actual approval application invoked in process using ASGI. Both real fixture users authenticated through the application's own PKCE initiation and callback, received local session cookies, enrolled independently and created separate projects. Owner-only listing passed. Revoking one actual session access token at Keycloak caused a refusal on subsequent write and invalidation of its local session; the vault head was unchanged by the refusal and the second session could still list and create projects. No OAuth responses mocked. The prior callback failures were due to an opaque 24-character provider session_state being rejected by a UUID-only rule; the bounded opaque value is discarded and state, issuer, PKCE, signature, scope and introspection requirements remain.

This is isolated session and enrollment evidence, not a public deployment or browser UI/rendering test. Reviewed journal commit with real provider, replay and cross-owner approval remain R57 qualification gates. Stripe, WSL2 restart, production storage, public TLS and external MCP clients remain independent gates. R47 admitted artifact not replaced.
