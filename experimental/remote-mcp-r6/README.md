# R6 — External OAuth resource server candidate

Status: experimental, not deployed, no real accounts tested. Based on the R5 evidence commit e251dd8d8d41fe10d2747d4e6c75bef8c1d1060f. No changes to the five original MCP tools or R5 fixtures.

Candidate provider: Auth0 dedicated free-tier tenant, subject to actual plan eligibility. Configure a dedicated API identifier equal to the exact public HTTPS MCP URL (including trailing slash), RS256, RFC 9068 access-token profile, 900-second maximum access-token lifetime, and ctxvyr:read. Enable Resource Parameter Compatibility Profile; evaluate restricted DCR and CIMD, PKCE S256, consent and permitted callback URLs before admitting real assistants. Disable client credentials for this API. Use the hosted login/signup page; never collect passwords in CTXVYR. Do not add real tenant identifiers or credentials to Git.

The new adapter verifies signature, issuer, audience, token type, lifetime and scope against operator-configured HTTPS JWKS. Identity derives from issuer and subject, not email or client ID. Cache is bounded and fails closed on refresh failure. Metadata and HTTP gate are candidates, not wired into R5: its synthetic catalog and fixture-only allowlist must not be exposed. Stateless JWTs remain valid until expiry unless an additional live account/ACL revocation check is implemented. Key rotation may take up to five minutes to become visible; unknown-key refresh is rate-limited. Client registration compatibility, consent, scope negotiation and real provider tokens remain unverified.

Next admission gates: (1) locked Linux tests with generated keys; (2) actual provider metadata and HTTPS JWKS, two separate signed-in users, rejected wrong audience and machine tokens; (3) persistent real account catalog, per-project authorization and account disabling; (4) HTTPS staging and end-to-end authorization-code PKCE from a real MCP client. No public deployment before these gates; no fee or upgrade authorized.

References:
- https://auth0.com/pricing
- https://auth0.com/blog/auth0-auth-for-mcp-servers-generally-available/
- https://auth0.com/blog/jwt-access-tokens-profiles-now-in-ga/
- https://www.rfc-editor.org/rfc/rfc9068
