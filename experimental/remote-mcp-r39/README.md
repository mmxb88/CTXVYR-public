# R39 — operational handoff, release remains blocked pending real qualification

This is a consolidated handoff, not a new engine version. Use the following exact public commits; never substitute a moving branch or an old R10 snapshot:

| Component | Pinned commit | Path |
|---|---|---|
| R33 engine/bridge | 57e9d2f839d04a3782343436e7eb85f456425182 | experimental/remote-mcp-r33 |
| R34.1 preparation and preflight | e3f717cfb580ec565fd6cd133ad9149c3e98fae2 | experimental/remote-mcp-r34 |
| R35 supervised runtime | 90a9f9b2036ca48d693ffa33eea9811fb3680a2a | experimental/remote-mcp-r35 |
| R36 tunnel kit (includes R35 files) | 0f72b02b21a6df0679ccc36d868d8f152f46d30e | experimental/remote-mcp-r36 |
| R37 external verification client | aceccc4236247d43d6d73f4b7f20c4c49bb8a240 | experimental/remote-mcp-r37 |
| R38 directory dossier + direct registry observation | 70dbaf8f7fcf92ef87bb93bb549b807192c69b1d | experimental/remote-mcp-r38 |

R34.1 37/37, R35 2/2, R36 2/2, R37 2/2. These are local/synthetic qualifications, not public service approvals. Registry lookup at 2026-12-07T19:46:55Z confirms io.github.mmxb88/ctxvyr 0.1.0a6.post1 with one package, zero remotes; no exact io.github.mmxb88/ctxvyr-cloud record. Do not republish the local record. R38 template must not be submitted without an actual URL.

## Operator / UB checklist, in order
- Inspect actual WSL2/Linux runtime, available RAM, disk, CPython 3.12, tmpfs noswap and existing CTXVYR directories. No changes to other projects. If inaccessible, report exactly why and stop. Preserve existing vault/anchor/key set; do not initialize over existing data. Back up consistently, protect key and anchor separately. Do not copy secrets into GitHub or chat.
- Review current dependency audit from this branch. Any advisory or inconclusive response blocks public exposure pending triage; no silent upgrade. The exact lock already pins PyJWT 2.15.1, outside the affected range of CVE-2026-102274, but this does not certify the entire lock. Check the host OS and cloudflared separately.
- Obtain exact R36 kit (prepare.py, manifest.json, preflight.py, supervisor.py, tunnel_config.py) from pinned commit. Verify Git origin/commit and prepare a new private directory using prepare.py. Verify all 49 files; install locked Linux CP312 venv with hash checks and pip check. No substitutions. Keep R37 client in a separate private directory; its manifest must match.
- Collect real private configuration for an approved OAuth issuer and exact client IDs, disjoint approval clients, a separately authorized Stripe sandbox (no Taskora live), distinct three origin hostnames, trusted origin certificates and named tunnel credential. If any unavailable, report missing inputs; no guessed URL, no paid service, no live key. Use separate dedicated synthetic accounts and only test records. No credentials in a report.
- Execute R34 preflight then R35 supervisor. Record local readiness for three roles. Confirm actual service state and coordinated shutdown. Verify systemd and WSL restart behavior before declaring persistence. Do not overwrite existing systemd units without review. No public route at this stage.
- Generate R36 config only after local readiness. Verify with actual installed cloudflared ingress validate and exact ingress matching. Review actual Cloudflare DNS ownership and TLS policy. Public exposure requires the local, dependency, OAuth, privacy and data-handling gates to be satisfied, plus explicit operator release decision. Do not use noTLSVerify or unprotected quick tunnel.
- Test real OAuth metadata, authorization code PKCE browser login, short-lived tokens for A/B, consent, renewal/revocation, sandbox Stripe test operations only when authorized. Verify R37 against actual remote HTTPS and two synthetic accounts, no real payments. Capture sanitized evidence, public endpoint only when confirmed, exact code and config fingerprints without secrets. VerifyMCP and independent client connections follow, not before.
- Never claim production readiness, billing revenue, consumer marketplace availability or a 100/100 score based on local tests. If any gate is blocked, publish an honest status and leave public service off.

## Evidence to return
Host readiness, dependency audit, exact commit/hash, local HTTPS health, actual cloudflared ingress validation, real provider metadata/login evidence, sandbox mode proof, R37 sanitized receipt, independent VerifyMCP and platform results. Distinguish observed vs untested. No actual deployment from this branch. No extra fees. No real payments.
