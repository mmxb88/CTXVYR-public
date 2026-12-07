# Remote MCP R4 — OAuth protocol fixture

[Validation run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47768752595) · [Evidence](evidence.json) · [Logs](tests.log).

R4 exercises actual MCP SDK authorization server and protected resource metadata routes, SDK authorization-code and PKCE S256 handling, a fixed confidential client, explicit synthetic consent, resource binding, one-use codes, rotating refresh tokens and revocation of the current token family. The original CTXVYR engine remains unchanged and the R3 dependency lock is reused.

Eight tests passed in 0.865 seconds. Two concurrent synthetic identities negotiated MCP 2025-11-25 and each called the four original read-only tools. Refusals include wrong redirect/resource, wrong PKCE verifier, wrong client secret, authorization-code replay, consent denial, consent-ticket replay, missing fixture capability and old/revoked credentials.

**Do not deploy this fixture publicly.** This is not a production authorization server. Consent is simulated through a test-only POST capability, the generated secret is also the fixed client's secret, tokens are in memory and the callback is inspected rather than served. No browser login, user registration, external identity provider, dynamic client registration or actual AI provider tested. The fixture does not establish OAuth conformance or security certification. Next gate: integration with a real identity provider, verified issuer/resource/client bindings, durable project ACLs and independent deployment security review. No paid model calls.
