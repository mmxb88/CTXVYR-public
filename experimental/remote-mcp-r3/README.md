# Remote MCP R3 — locked environment and bounded admission

[Validation run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47767781556) · [Evidence](evidence.json) · [Logs](tests.log) · [Linux CPython 3.12 lock](requirements-linux-cp312.lock).

The R2 synthetic bearer-authenticated bridge now uses a dedicated bounded admission controller. Two active operations per event loop; no internal waiting queue. Caller cancellation does not cancel the owned worker task; shutdown refuses new work and drains existing tasks. Five controlled thread-fixture tests exercised 100 excess admissions, cancellation, shutdown, cancellation of the shutdown waiter and worker failure recovery. One actual HTTP regression exercised four original tools for each of two concurrent synthetic identities. Six tests passed in 1.292 seconds.

The 30 R1 observed versions were downloaded for Linux x86-64 / CPython 3.12, wheel tags and exact filename/size/digest checked against official PyPI JSON (not yanked). Original engine matched its prior pinned hash. The resulting lock was used for a fresh no-index, require-hashes installation and pip check before testing. Retain this lock for subsequent work; generating a new candidate lock is a separate supply-chain decision. To reproduce using a trusted staging environment and compatible Python:

```sh
python3.12 -m venv venv
venv/bin/python -m pip download --require-hashes --only-binary=:all: --no-deps -r requirements-linux-cp312.lock -d wheels
venv/bin/python -m pip install --no-index --find-links wheels --require-hashes --no-deps -r requirements-linux-cp312.lock
venv/bin/python -m pip check
venv/bin/python -B -m unittest -v test_admission test_auth_http.AuthHTTP.test_concurrent_identity_and_tools
```

The lock is not signed provenance or a vulnerability audit. No claim of network-isolated installation, HTTP cancellation stress proof, distributed throttling, production tenant security or actual OAuth login. Loopback only; no real user data, external HTTPS or provider approval. R1/R2 unchanged. Next gate: standards-based OAuth authorization and resource metadata, then durable project authorization with a dedicated security review before hosting.
