# CTXVYR · Private project memory

**FR** — Service interne en qualification. La mémoire par compte reste désactivée sur le MCP public. Chaque opération utilise un identifiant d’entreprise et un identifiant d’utilisateur fournis par une passerelle de confiance. Le service ne valide pas de jeton OAuth lui-même. Ne lui transmettez jamais une identité déclarée dans les arguments MCP.

**EN** — Internal staging service. Anonymous Studio and MCP requests cannot access this database. The public server has no binding to this service. Keep the workers.dev endpoint and previews disabled. The default handler returns 404.

## Trust boundary

Use a private service binding to the named ProjectMemory entrypoint only from an authenticated gateway. Authorize every operation and check revocation, current membership and entitlement before invoking execute(session, op, arg). The caller owns authentication. The session is a trusted internal assertion, never an MCP argument or a bearer token. Derive tenant and principal from stable opaque server identifiers, expiresAt in epoch milliseconds and memoryEnabled from current policy. Never bind this service to an anonymous caller.

## Operations

Each slot is scoped to one tenant and principal. ASCII letters, digits, underscore and hyphen, 1–96 characters. A provisional cap of 25 slots per identity and 16 KiB of UTF-8 JSON per project applies. Stored content includes project, objective, constraints and notes. Budgets and generated prompts are computed on demand.

| Operation | Arguments |
| --- | --- |
| list | Empty object, metadata only |
| create | slot, data |
| read | slot |
| update | slot, revision, data |
| plan | slot, revision, budget using [MCP v2](../../docs/mcp-v2.md) local mode |
| remove | slot, revision |

Create and update return a new opaque revision. Concurrent writes compare the previous revision in the SQL statement. Reload after conflict. Plan reads a snapshot and identifies its revision. The planner receives only project content and budget through an internal binding. No model provider call is enabled on this path. Removal deletes the active row. Database recovery copies may persist under platform retention.

## Reproduce

Bind MEMORY to a dedicated D1 database after applying schema.sql, PLANNER to the CTXVYR public Worker, and use worker.mjs as the entry module. Keep deployments private. Run `node cloud/memory/memory.test.mjs` with Node 24 and Python 3. The integration test uses SQLite in memory, the actual public Worker code and the Python core with local binding substitutes.

On 2026-12-27 synthetic D1 queries tested tenant and principal filters, revision conflicts and deletion. The synthetic table returned to zero rows. The deployed RPC chain still needs a trusted authenticated gateway and end-to-end multi-account verification. No production customer data should be stored during qualification.
