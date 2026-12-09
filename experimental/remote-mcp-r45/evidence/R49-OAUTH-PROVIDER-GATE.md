# R49 — Alternative provider gate (2026-12-09)

## WSL2 empirical result: Keycloak 26.8.2

Official tarball matched upstream release asset SHA-256 dd124787283918bc597628887168333465ee2a811a389e0003569e52be7e487f; Debian OpenJDK 21 package matched the apt index. Dedicated unprivileged installation, loopback TLS listener only, synthetic realm and users, private trust, no WSL restart. Final probe ran without an HTTP listener; the HTTPS request without the local trust certificate failed. The test server stopped at exit. The disposable database and trust artifacts are not an operational service.

Passed: authentic OpenID discovery; two real authorization-code exchanges with PKCE S256; JWKS signature validation (RS256), at+jwt header, issuer, configured MCP audience, and distinct subjects; refresh-token revocation verified by rejection of the next refresh. Application access-token revocation, enforcement of application scopes and cross-account application gate using Keycloak-issued tokens are not qualified.

Hard admission failures: native client_id was absent or not equal to the configured client; exact Keycloak issuer has a realm path and its JWKS location is not the root endpoint assumed by the pinned CTXVYR provider configuration. A direct test of the pinned CTXVYR Settings rejected example issuer paths /realms/ctxvyr-r49 and /oidc. The probe did not pass those tokens into CTXVYR, did not rewrite JWT claims and did not relax pinned validation. Keycloak is the leading R&D candidate, not an admitted provider.

## Other candidates (documentation only)

- Logto global API resources: supports RFC 8707 resource indicators, scopes and documented PKCE S256; the usual /oidc issuer form is incompatible with the current root-only admission. Verify a real issuer and full RFC 9068 shape before considering it. https://docs.logto.io/authorization/global-api-resources
- ZITADEL: supports PKCE and optional JWT access tokens; the official token-exchange example has typ=JWT rather than at+jwt and identifier-based audiences. This example does not settle every mode, but no compatible issuance mode for the unchanged gate was demonstrated. https://zitadel.com/docs/guides/integrate/token-exchange

## Remaining gates

No provider is admitted without exact issuer/JWKS pinning, unchanged token profile validation, scopes, independent account isolation and actual resource-side revocation. No final three-service private configuration or application systemd install. Cloudflare Workers VPC supports full certificate verification but free status is beta and public workers.dev routes are not yet authorized. No stable address reserved and no assistant connected. No changes to existing project resources. https://developers.cloudflare.com/workers-vpc/configuration/vpc-services/
