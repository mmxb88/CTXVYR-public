# R45 — systemd service draft

Pinned R36 kit: 0f72b02b21a6df0679ccc36d868d8f152f46d30e. Generator: c5ec7835c39b479bc126ea111f582476308e10a3, Git blob c259de309c5bb3d07d17fcf8eac666732e40b4b2.

Run make_unit.py --help on the intended Linux host. Supply the actual dedicated service user, canonical executable in the locked CPython 3.12 venv (prepare using copies, not symlinked interpreter), verified kit/source directories, existing private staging/approval/browser/billing configs, real runtime mount, six TLS paths and three CA paths, distinct ports, and a new private output file. Review the actual account, file ownership, read/write permissions, trusted ancestry and mounts. The generator does not verify account dedication, source hashes, TLS, tmpfs noswap or external services; the pinned preflight and supervisor remain mandatory. Review the generated unit, run systemd-analyze verify, and obtain operator approval before installing or enabling. Never overwrite an existing unit. Type=simple means systemd active alone is not a readiness proof.

Observed on local Linux CPython 3.13.5 container: exact Git blob matched; positive rendering, five negative inputs, mode 0600 exclusive output and overwrite refusal (8/8); systemd-analyze verify exit 0. Initial test using nobody emitted a warning; generator now rejects root and nobody. Fixture paths and a non-root test account only. No real host installation, mount, start, persistence test, tunnel or deployment. Use R39/R44 gates on WSL2. No payment or additional fees.

Next: actual host qualification and private R36 supervisor readiness, then real systemd persistence and external authorization checks. No new simulated service.
