# R44 — integrated host admission evidence and WSL2 handoff

## Observed qualification (2026-12-08)

Source: `7c47821f00a44d8b92c7ee9471c0c44305c0b495` (R43). All eight Git blob hashes of the local copies matched files retrieved by the GitHub connector at that commit. Direct GitHub network access from the execution container was unavailable (DNS resolution failed). No remote source download or test on the user's PC was performed.

Each suite was executed from its own directory using `python3 -B -m unittest discover -v` in a fresh temporary experimental tree. Linux container, CPython 3.13.5.

| Suite | Passed | Failed |
|---|---:|---:|
| R40 | 4 | 0 |
| R41 | 7 | 0 |
| R42 | 8 | 0 |
| R43 | 7 | 0 |
| Total | 26 | 0 |

The actual R43 CLI was then executed with `python3 -I -B experimental/remote-mcp-r43/admission_probe.py ABSOLUTE_PRIVATE_UNMOUNTED_DIRECTORY`. It invoked the pinned host, runtime and persistence probes. Exit 2, Linux true, five blockers: cpython_312, systemd_pid1, cloudflared_detected, exact_private_noswap_runtime, service_running_and_enabled. All release flags false. This demonstrates integrated refusal, not positive admission or production qualification.

## Operator execution on the actual WSL2 PC

Use a fresh private checkout of the exact R43 commit, separate from existing engine, vault and credentials. Do not initialize or overwrite any existing vault. From the root of the verified checkout, run the following with the actual CPython 3.12 executable and the exact existing private runtime mount (not an invented path).

```bash
umask 077
for version in 40 41 42 43; do
  (cd "experimental/remote-mcp-r${version}" && python3.12 -B -m unittest discover -v) || exit 1
done
python3.12 -I -B experimental/remote-mcp-r43/admission_probe.py "$CTXVYR_RUNTIME" --unit ctxvyr.service --scope system
```

Set CTXVYR_RUNTIME to the actual canonical private runtime mount before invoking the probe; change unit or scope only to match the real installation. If no installation exists, report blockers instead of manufacturing a service or mount. A missing Python 3.12 executable blocks the run; do not install packages or alter WSL configuration without reviewing prerequisites. R43 requires an already running enabled service, so it is a post-start observation, not the initial deployment preflight. Use the pinned R34.1 preflight and R35 supervisor from the R39 handoff before attempting post-start admission. A local observation pass is not proof of health, persistence, OAuth or public HTTPS.

Return the sanitized JSON, exit code and test counts. Do not share private paths, keys or journals. No tunnel, restart, payment or deployment is performed by this procedure. R39's external release gates remain open.
