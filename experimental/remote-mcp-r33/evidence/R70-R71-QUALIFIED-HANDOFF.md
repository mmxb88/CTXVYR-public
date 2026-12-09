# R70–R71 — qualified private service handoff (2026-12-09)

## Evidence

- Source archive: `ctxvyr-r64-source.zip`, 38 allowlisted files, SHA-256 `2b08c41a231201f5d748d1b9eac4264e4cd8c381b75940e9a2f96d4328e22a98`.
- R70 complete packaged runtime: https://github.com/mmxb88/CTXVYR-public/actions/runs/48406072678, job 148668563878, SUCCESS.
- R70 artifact: https://github.com/mmxb88/CTXVYR-public/actions/runs/48406072678/artifacts/16333909095, 60,524 bytes, 14-day retention. Outer ZIP SHA-256 `6dcbe3c9a7e41be1728f1edb2399994cb73d599030d05751b145c971c1d1770a`.
- Application pin: 447ab7131d6e62ecb3f82638a2cbf6bb3d8c239e. Unit generator pin: 3178039fb767fe3a4fe7a6a08df2b32e35bc5c8f. Dependency lock pin: dcd06732ac3cee4173ca60fbacc80e2cbe028e27. Real-provider fixture pin: 316ca5b4166978f227b007e0c83aeabcea80eaea.
- R69 regression: https://github.com/mmxb88/CTXVYR-public/actions/runs/48405492554, 57/57.
- R71 actual systemd qualification: https://github.com/mmxb88/CTXVYR-public/actions/runs/48406892119, job 148671509459, SUCCESS, commit 58ae785dc4253eca65617a0156f5376b6af38d45.

R70 exercised all twelve tools through the official Python MCP SDK, actual Keycloak HTTPS, separate approval and proposal scopes, persistent encrypted context, and simultaneous service lock contention. R71 installed the generated units on a disposable Ubuntu runner, checked non-root UID, NoNewPrivs, effective capabilities, actual mount namespace read-only configuration and writable vault, actual 64 MiB noswap tmpfs, independent service restart, unchanged ciphertext/anchor and coordinated stop when the mount was stopped.

## Transfer decision

Use the existing R65-WSL2-HANDOFF.md procedure, substituting the verified R70 artifact and its outer hash above. The inner archive hash is unchanged. Do not copy the runner's users, certificate, temporary database, test passwords or numeric UID/GID. R71 is a service restart qualification, not a cold boot or Windows restart. R72 is a separate provider persistence experiment and must not be treated as admitted until verified.

Before local activation, require a dedicated service identity, no existing unit or path conflicts, verified Linux filesystem permissions, supported Python 3.12, systemd PID 1, actual noswap support, real private provider configuration and independent anchor retention. Preserve the admitted R47 installation. No live payment, public route or global WSL restart. The local operator must return sanitized receipts before public admission.

Current cloud session cannot access the user's PC. No permanent installation, Stripe sandbox admission, public endpoint or external platform registration is claimed.
