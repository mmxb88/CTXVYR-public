# R51 — qualification gates (candidate, not admitted)

The R50 evidence branch and the admitted R47 installer remain unchanged. R51 proposes a distinct confidential introspection client whose exact client ID is the approval resource URL, so Keycloak can authorize introspection without adding a second audience to the signed approval access token. This is a hypothesis until tested with real Keycloak. Do not relax issuer, audience, signature, scope, PKCE, client identity or introspection checks.

## Operator configuration

Use an isolated Keycloak instance, no public routes, no production data, no real payments. Retain R50 MCP provider configuration. In the private approval configuration add `introspection_client` equal to `resource` and `introspection_secret_file` pointing to a separate absolute owner-only secret file. Keep the same pinned issuer, JWKS, metadata and introspection endpoint and CA. Do not store credentials in Git. Configure an independently authenticated confidential resource client with the exact resource URI as its client ID; it must not issue user tokens or be in either issuing-client allowlist. The public browser client is distinct, uses code + PKCE S256, an exact callback URI and only the approval scope. The R51 URI client uses client_secret_post over verified TLS; if unsupported, stop and record evidence. No refresh credential may be returned by the browser exchange; qualify the provider-side setting, do not silently discard an unexpected credential.

## Required real-provider evidence

1. Inspect the signed browser access token: exact issuer, scalar audience equal to the approval resource, at+jwt, RS256, real user sub and browser client_id, only ctxvyr:approve, bounded expiry. Record assertions, not the token.
2. Introspect with the dedicated approval resource client: active=true with matching subject and issuing client. Introspect with the unrelated MCP verifier: deny or inactive. Retain Keycloak audience enforcement.
3. Complete the actual browser login, callback and protected approval request on an isolated HTTPS origin. Exercise CSRF refusal, project ownership, exact approval digest and replay refusal.
4. Revoke the access token in Keycloak. Next browser session/protected action must fail; MCP access for another user remains available. Test provider unavailability and malformed replies; no write or cached active response.
5. Record exact Git SHA, locked dependency digest, test counts, provider version and the result of each gate. Never publish tokens, secrets, private hostnames or database content. If any check fails, retain R50/R47 and do not install or expose the candidate.

GitHub Actions provides synthetic regressions only. A green run is not a Keycloak, Stripe, WSL restart or public deployment qualification.
