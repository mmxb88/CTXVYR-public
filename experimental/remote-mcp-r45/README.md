# R45 — systemd service draft

Pinned R36 kit: 0f72b02b21a6df0679ccc36d868d8f152f46d30e. Generator: c5ec7835c39b479bc126ea111f582476308e10a3, Git blob c259de309c5bb3d07d17fcf8eac666732e40b4b2.

Run make_unit.py --help on the intended Linux host. Supply the actual dedicated service user, canonical executable in the locked CPython 3.12 venv (prepare using copies, not symlinked interpreter), verified kit/source directories, existing private staging/approval/browser/billing configs, real runtime mount, six TLS paths and three CA paths, distinct ports, and a new private output file. Review the actual account, file ownership, read/write permissions, trusted ancestry and mounts. The generator does not verify account dedication, source hashes, TLS, tmpfs noswap or external services; the pinned preflight and supervisor remain mandatory. Review the generated unit, run systemd-analyze verify, and obtain operator approval before installing or enabling. Never overwrite an existing unit. Type=simple means systemd active alone is not a readiness proof.

Observed on local Linux CPython 3.13.5 container: exact Git blob matched; positive rendering, five negative inputs, mode 0600 exclusive output and overwrite refusal (8/8); systemd-analyze verify exit 0. Initial test using nobody emitted a warning; generator now rejects root and nobody. Fixture paths and a non-root test account only. No real host installation, mount, start, persistence test, tunnel or deployment. Use R39/R44 gates on WSL2. No payment or additional fees.

Next: actual host qualification and private R36 supervisor readiness, then real systemd persistence and external authorization checks. No new simulated service.

## R46 — exact configured runtime admission (2026-12-08)

Generator revision 1ae702d8966c3e85916f580b3cbcb8f3a7cf119b (blob c5351f890ecad2c8f8644f422115b5d40c17fb7a) requires the sibling runtime_gate.py (blob ccd1028c5ed2512eb527d1f574519a08e67fbca0) as the first ExecStartPre, before R36 preflight. Keep both files in a trusted immutable directory. The gate checks the service account, private configuration, exact matching configured runtime and owner-only tmpfs with explicit noswap. It does not replace per-session vault checks or protect against a privileged host changing mounts/config after admission.

[Actual Linux qualification](https://github.com/mmxb88/CTXVYR-public/actions/runs/48096845098), job 147585180951, workflow commit 04618bbda0d138f8526e0df7c10cd6e84eb91759: 1 positive real noswap mount admission; 8 expected refusals (mismatch, missing noswap, nonexact mount, config permissions, symlink config, duplicate field, runtime permissions, root); startup ordering, private output and systemd-analyze verify passed. No service was installed, enabled or started. Synthetic configuration only. WSL2 host qualification remains mandatory.
