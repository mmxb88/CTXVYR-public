# Installation and local integration

## Availability

There is currently no public installer or package announced by this repository. The following instructions document the existing experimental Python distribution for authorized recipients of an official wheel. Do not install a similarly named package from an unverified publisher. A future public release will identify its exact package name, download location and verification instructions here.

## Requirements

- Python 3.10 or later, subject to qualification of the particular release and platform.
- A locally available, authenticated distribution and its independently obtained SHA-256 receipt.
- An isolated Python environment.

The current research distribution has no runtime dependencies. Native Windows and macOS qualification remains incomplete. Strict trust mode is currently POSIX-only.

## Install an authorized research wheel

Create a virtual environment and activate it. On a POSIX shell:

```sh
python3 -m venv .venv
. .venv/bin/activate
```

On Windows PowerShell (standard mode only, subject to platform qualification):

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Verify the wheel against its trusted receipt before installation. Substitute the actual, verified wheel path in the following command:

```sh
python -m pip install --no-index --no-deps /path/to/verified-wheel.whl
aco --version
```

The existing research command is `aco`, inherited from AI Context Optimizer. A future `ctxvyr` package or command is not yet announced. No public PyPI installation command is provided.

## Standard local MCP

The current interface requires an existing project journal and valid local session configuration. It does not create the source journal. For an authorized installation with a prepared configuration:

```sh
aco mcp --config /absolute/session.json
```

## Experimental strict mode

Strict mode additionally requires a trusted host-managed policy and state directory. It must be explicitly provisioned and must not be silently downgraded to standard mode. Refer to the documentation accompanying the authorized distribution before provisioning; do not recreate missing trust state to bypass revocation.

Copyright (c) 2026 Maher Daoud Brikci. MIT License.
