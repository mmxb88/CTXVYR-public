# R65 — qualified source candidate, private WSL2 handoff

## Immutable evidence (2026-12-09)

- R65 workflow commit: 7e66b702f934ce10d6c5a733aa99f7d844696ded
- Runtime qualification: https://github.com/mmxb88/CTXVYR-public/actions/runs/48394001959 (SUCCESS, job 148625263553)
- Artifact: https://github.com/mmxb88/CTXVYR-public/actions/runs/48394001959/artifacts/16329951803 (60,388 bytes, retention 14 days)
- Outer Actions artifact ZIP SHA-256: 671206b4427d3e2e27aaf7223b0358b6bb8c2a64b932ec45cbc36fe7826617ba
- Inner ctxvyr-r64-source.zip SHA-256: 2b08c41a231201f5d748d1b9eac4264e4cd8c381b75940e9a2f96d4328e22a98
- Qualified runtime source: 447ab7131d6e62ecb3f82638a2cbf6bb3d8c239e
- systemd review-only generator: 3178039fb767fe3a4fe7a6a08df2b32e35bc5c8f
- Python 3.12 Linux dependency lock: dcd06732ac3cee4173ca60fbacc80e2cbe028e27

38 source/configuration files, no fixture credentials, no keys or production data. Real Keycloak over verified HTTPS, independent approval and MCP HTTPS processes, exact persisted checkpoint, stale session refusal, owner isolation and revocation all passed from this exact extracted archive. Dependency installation and pip check passed. It is not the R47 admitted installation. No WSL2 reboot, public tunnel or Stripe qualification is claimed.

## Handoff to authorized local operator

Do not use a shared/production vault or modify the admitted R47 service. No paid services or real payment, no public exposure, no global WSL shutdown. Record sanitized receipts only. Keep all secrets and data local.

1. Download the Actions artifact using the existing authenticated GitHub session. Verify the outer ZIP SHA-256 against the value above before using its contents. Extract to a fresh owner-only directory on the Linux filesystem (not /mnt/c). Verify the inner ZIP hash independently. Run the included verify_candidate.py with the hardcoded inner digest, not an untrusted checksum supplied alongside a changed ZIP.
2. From the owner-only artifact directory, use a new absolute private destination on the Linux filesystem:

```bash
umask 077
python3 verify_candidate.py unpack ctxvyr-r64-source.zip \
  2b08c41a231201f5d748d1b9eac4264e4cd8c381b75940e9a2f96d4328e22a98 \
  "$HOME/ctxvyr-r65-review"
python3.12 -m venv "$HOME/ctxvyr-r65-review/venv"
"$HOME/ctxvyr-r65-review/venv/bin/python" -m pip install --require-hashes --no-deps --only-binary=:all: \
  -r "$HOME/ctxvyr-r65-review/requirements-linux-cp312.lock"
"$HOME/ctxvyr-r65-review/venv/bin/python" -m pip check
```

Stop if any command fails; do not use sudo pip or change a dependency pin. The above does not initialize data or install services. Do not run as root.

3. Record actual Python version, WSL kernel, systemd PID 1, dedicated service UID/GID, existing R47 unit names and state, free storage, and whether the kernel supports noswap tmpfs. Inspect the existing candidate layout and preserve R47. No output of configuration files or secret values. If existing units collide with proposed names, stop rather than replace them.
4. Establish persistent isolated Keycloak and PostgreSQL configuration; real provider TLS and independent confidential resource-URI introspection clients. Use the R50 private service gates and R63 service plan. The R65 fixture uses ephemeral Keycloak, not a production identity provider. Do not copy fixture passwords, temporary CA or provider hostname into production.
5. Generate units in a new review directory using the service plan with the real dedicated UID/GID; inspect exact layout and verify service startup paths. Do not install/enable the units until the existing service conflict check, independently retained anchor, private storage and actual provider preflight pass. Test separate dedicated service restart and recovery only; no global WSL restart.
6. Return sanitized evidence with exact artifact hash, dependency result, PID 1, actual mount options (noswap), service start/stop and re-read of an approved synthetic checkpoint. The actual PC qualification remains pending until those results are available.

## Remaining external gates

- CTXVYR Stripe sandbox connection (not Taskora or AEVRIX). Actual signed webhook and entitlement lifecycle before any commercial activation.
- Permanent private WSL2 deployment and reboot qualification; no changes from this cloud session.
- Independently verified public TLS, named tunnel and exact OAuth redirect/client registration; no broad routes or public registration before separate admission.
- Real external MCP client compatibility checks, one client at a time; no universal compatibility claim from these local tests.
