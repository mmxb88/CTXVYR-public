# Remote MCP R2 — authenticated synthetic loopback

The exact CTXVYR a6.post1 engine is reused via stdio behind the official MCP SDK HTTP transport. R2 adds Ed25519-signed test bearer verification, issuer/audience/client/subject/lifetime/scope validation and selection of two fixed synthetic fixtures from verified identity. No credentials or private signing key are published. The tests generate a temporary key pair; the server receives only the public key. The test issuer is not an OAuth service.

[Validation run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47767411194) · [Evidence](evidence.json) · [Logs](tests.log).

13 tests passed (1.369 s). Two concurrent SDK clients called all four tools independently, got distinct project values, and both were denied an injected cross-project argument. Invalid tokens and insufficient scope were rejected. The main SQLite file is checked for changes in each invocation. R1 remains unchanged.

This is not a public connector. No OAuth authorization flow, durable multi-tenant storage, dynamic revocation, HTTPS, provider qualification or app submission. Do not expose this candidate publicly. Dependency versions remain pinned without complete hash lock; cancellation and overload need dedicated tests. Next gate: admission hardening and complete dependency hash lock, then a real OAuth resource-server design and persistent authorization-controlled projects. No paid API or model calls.
