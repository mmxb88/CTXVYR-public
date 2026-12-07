# CTXVYR Cloud MCP — qualification record
Updated 2026-12-07. This document describes maintainer-run experimental evidence; not a certification or live-service availability statement.

| Milestone | Tests passed | Scope |
| --- | ---: | --- |
| R1–R5 | 35 | Local Streamable HTTP, signed synthetic identities, pinned environment, simulated OAuth and persistent synthetic projects. [Roadmap and early evidence](agent-plugin-roadmap.md) |
| R6–R9 | 26 | External JWT verifier candidate, project catalog, actual original engine, structured outputs, encrypted offline backup. [R9 receipt](https://github.com/mmxb88/CTXVYR-public/actions/runs/47773364747) |
| R10 | 5 | [Encrypted vault](https://github.com/mmxb88/CTXVYR-public/actions/runs/47773771122); real noswap tmpfs, direct engine invocation, not HTTP. |
| R11 | 3 | [Loopback TCP](https://github.com/mmxb88/CTXVYR-public/actions/runs/47775301607); synthetic JWTs, five tools, server-thread restart. |
| R12 | 6 | [Key rotation/recovery](https://github.com/mmxb88/CTXVYR-public/actions/runs/47775701269); actual abrupt child-process exit, trusted local anchor, not host power loss. |
| R13 | 4 | [Local TLS](https://github.com/mmxb88/CTXVYR-public/actions/runs/47776690543); explicitly trusted test certificate, no public CA or DNS. |
| R14 | 4 | [OAuth discovery](https://github.com/mmxb88/CTXVYR-public/actions/runs/47778754344); signed synthetic tokens, ASGI and mocked provider documents. |

83 historical test passes across separate versions; not distinct scenarios necessarily or a full regression. Earlier R192 local preview is separate ([204 checks](r192-preview.md)).

## Public release gates
- Actual external OAuth provider and authorized accounts, PKCE, refresh, revocation, account management and client compatibility.
- Stable controlled domain and trusted HTTPS, TLS, HSTS and DNSSEC where applicable.
- Operational limits, backup/key custody, independent anti-rollback trust, cleanup after abrupt death, process isolation and security review.
- MCP Inspector and [VerifyMCP](https://verifymcp.io/) external evaluation; no score yet.
- Real client calls and platform-specific approval. [Platform matrix](agent-platform-matrix.md). No public endpoint or verified client connection.

R14 candidate [source](https://github.com/mmxb88/CTXVYR-public/tree/8c72afb788cebd1add327678fcb706ac471d0800/experimental/remote-mcp-r14), [tested commit](https://github.com/mmxb88/CTXVYR-public/commit/8c72afb788cebd1add327678fcb706ac471d0800). Experimental branches are not merged into the public distribution. No claim of production readiness, universal token savings or hallucination elimination.

The public README illustrations are explanatory, not captures of a live hosted service. No personal data or credentials are depicted.
