# CTXVYR R78 — operations kit

This is a separate review-only kit for the qualified R70 source candidate, not a replacement release, production installer, or modification of R47.

## Start here

1. Review R76-LOCAL-OPERATOR-GATE.md. On the authorized Debian WSL2 PC, run only r73_host_readiness.py as the intended local operator. Return the JSON and exit code, never credentials. Exit 2 means review required. Do not remove any conflicting object.
2. Follow the R70-R71 evidence and R65 handoff for the exact verified source archive. Check independent outer and inner archive hashes before extracting to a fresh private Linux directory. The source archive remains unchanged.
3. Review the actual R71 systemd units and R72 pinned provider images. Generate units for the intended UID/GID only; do not copy test users, secrets, TLS certificates, numeric runner identities, or cleanup commands.
4. Use the R75/R77 evidence to plan private recovery. The backup filter is a bounded primitive, not an automated production backup system: maximum input 64 MiB, plaintext held in process memory, no qualified swap resistance or independent off-host key retention, no protection against stale identity database restoration. Do not run it against real data before these operational prerequisites are addressed.
5. Confirm the local host prerequisites, preserve R47, then return sanitized evidence for review. No public route, billing activation or external MCP registration is implied by local inventory success.

## Qualification record

- R70 packaged source qualification: 48406072678
- R71 real systemd services: 48406892119
- R72 persistent provider: 48410020414
- R73.1 inventory: 48412326187
- R74 provider outage: 48412784601
- R75 provider restore: 48417469969
- R77 encrypted provider restore: 48418381150

All runs are in mmxb88/CTXVYR-public. These are disposable Linux runner results; the actual WSL2 deployment, public TLS/tunnel, external MCP clients and CTXVYR Stripe sandbox remain unqualified.

## Archive verification

Verify the independently recorded ZIP SHA-256 before extraction. Inspect manifest.json for the exact file inventory, source commits, byte lengths and SHA-256 hashes. The kit contains no credentials, backup dumps, keys, wheels or production data. It does not automatically install or start anything.
