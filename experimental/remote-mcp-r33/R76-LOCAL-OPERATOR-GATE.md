# R76 — local operator gate (review only)

## Immutable inputs

- R70 source candidate artifact: https://github.com/mmxb88/CTXVYR-public/actions/runs/48406072678/artifacts/16333909095
- Outer artifact SHA-256: 6dcbe3c9a7e41be1728f1edb2399994cb73d599030d05751b145c971c1d1770a
- Inner source ZIP SHA-256: 2b08c41a231201f5d748d1b9eac4264e4cd8c381b75940e9a2f96d4328e22a98
- R73.1 inventory pin: 88da9a23284c393fe7ae988a0937400c1157b294
- R73.1 qualification: https://github.com/mmxb88/CTXVYR-public/actions/runs/48412326187 (5/5 and expected non-WSL refusal)
- R71 actual systemd: https://github.com/mmxb88/CTXVYR-public/actions/runs/48406892119
- R72 persistent identity: https://github.com/mmxb88/CTXVYR-public/actions/runs/48410020414
- R74 actual provider outage: https://github.com/mmxb88/CTXVYR-public/actions/runs/48412784601
- R75 restore: https://github.com/mmxb88/CTXVYR-public/actions/runs/48417469969 (not yet admitted at document creation)

## Phase 1 — read-only inventory on the authorized Debian WSL2 PC

Run under the intended non-root local operator, not a public self-hosted Actions runner. Download only the pinned public diagnostic into a fresh private scratch directory:

```bash
umask 077
work=$(mktemp -d)
curl --fail --silent --show-error --location \
  https://raw.githubusercontent.com/mmxb88/CTXVYR-public/88da9a23284c393fe7ae988a0937400c1157b294/experimental/remote-mcp-r33/r73_host_readiness.py \
  -o "$work/r73_host_readiness.py" || exit 1
python3 "$work/r73_host_readiness.py"
rc=$?
printf 'inventory_exit=%s\n' "$rc"
```

Return only the JSON and exit code. The diagnostic does not install software, bind ports, mount tmpfs, modify services or disclose credentials. It examines the current Linux network namespace, not all Windows listeners or other WSL distributions. Exit 2 is an expected review refusal, not permission to remove an existing object. Do not change firewall rules, Docker permissions, packages, paths, or existing services to force a passing result.

## Phase 2 — not authorized by an inventory result alone

Review all occupied paths, unit names and ports with the operator. Preserve R47 and other applications. Use R65-WSL2-HANDOFF.md and evidence/R70-R71-QUALIFIED-HANDOFF.md for the exact archive and dependency verification. Confirm actual noswap support and filesystem durability in a disposable isolated runtime before initializing a new vault. No global WSL shutdown.

Use the exact Keycloak and PostgreSQL image digests in evidence/R72-PERSISTENT-PROVIDER.md. Never deploy fixture credentials, self-signed fixture certificates, realm test users or CI cleanup commands on the PC. Establish independent provider and approval secrets privately. Review and resolve public DNS, certificate and client registration separately.

## Remaining gates

No installation on user PC is evidenced here; no Stripe CTXVYR sandbox, external MCP registration, public route or real payment is authorized by this document. Return sanitized local inventory before proceeding. R75 result must be checked independently.
