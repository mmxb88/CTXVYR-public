# R8 — engine integration and independent verification readiness

Based on R7 evidence commit 1de26b86c540a092a359e6ddb1889d2a827218a2. Uses the original locked engine and R6/R7 verified identity. New project metadata can provision a real journal with an immutable identifier; rename preserves it and logical deletion removes admission. The five read tools retain their names and argument contracts, with descriptive schemas and examples. No fake tool or unauthenticated scan bypass.

## Verification release gate (remote)
- VerifyMCP remote rubric: https://verifymcp.io/docs/scoring/remote-rubric
- MCP Verify methodology: https://mcpverify.ai/methodology
- MCP specification 2025-11-25: https://modelcontextprotocol.io/specification/2025-11-25
- MCP specification 2026-07-28: https://modelcontextprotocol.io/specification/2026-07-28

| Gate | Evidence required | Current state |
|---|---|---|
| Transport and reachability | live external handshake without redirect, supported Streamable HTTP | local candidate |
| TLS | hostname-matching trusted certificate, TLS 1.2+ | blocked by hosting |
| HTTPS/HSTS | no cleartext MCP; redirect or close port 80; HSTS on HTTPS | blocked by hosting |
| DNSSEC | validated chain from root | blocked by domain |
| OAuth | protected-resource metadata, real issuer, PKCE, resource binding, client policy, consent, revocation | partial synthetic only |
| Protocol | current revision 2026-07-28 plus legacy compatibility where required | 2025-11-25 candidate only; newer revision not claimed |
| Tool coverage | descriptions, parameter documentation, examples, truthful annotations | R8 candidate |
| Output schemas | structured result contract validated before advertising | optional, not yet declared |
| Tool safety | no manipulation, actual read-only surface, external review | partial |
| Stability | versioned stable tool contracts and external observation window | pending external history |
| Registry and ownership | valid registry metadata and publisher identity, controlled domain challenge | not submitted |
| External verification | isolated read-only test account, no real personal data, no management access | pending provider and deployment |

Do not remove OAuth to improve a score. Do not serve a second misleading schema to scanners. No claimed score or certification. No public exposure until real identity, management resource separation, encryption/backup, transport tests and external review. A dedicated verifier account must only access synthetic isolated projects and a limited read scope. External grading cannot be guaranteed.

Limitations: project data remains plaintext SQLite, trusted local filesystem/operator required. Creation can leave an inaccessible orphan after failed initialization/commit; operator recovery required. No user content ingestion endpoint, physical deletion, encryption or backup restore in this lot. No real provider or actual external HTTPS. The management API is not mounted here. No claim that a previously admitted operation is interrupted on revocation. Local test data only. 
