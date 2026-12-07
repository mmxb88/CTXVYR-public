# Installation and local integration

**New to CTXVYR?** [Choose your distribution](start-here.md) · [Guide français](start-here.fr.md). For the Windows graphical demo, follow its separate guide; the PyPI and Linux instructions below are not a Windows demo installation procedure.

## Availability

The experimental public wheel [ai_context_optimizer-0.1.0a6.post1-py3-none-any.whl](../dist/ai_context_optimizer-0.1.0a6.post1-py3-none-any.whl) is available from this repository. Download it and verify the [SHA-256 checksum](../dist/SHA256SUMS.txt) before installation. This is an unsigned research release, not a production-certified package. The renamed distribution is now publicly available on [PyPI](https://pypi.org/project/ctxvyr/0.1.0a6.post1/).

## R192 — latest Linux preview (GitHub only)

[Download R192](https://github.com/mmxb88/CTXVYR-public/releases/download/r192-linux-preview/CTXVYR-R192-distribution-preview.zip) · [Bilingual preparation guide](r192-quickstart.md) · [Qualification and limitations](r192-preview.md).

R192 is a separate multi-component distribution, not the single PyPI wheel below. The pinned 29 third-party wheels were retrieved from PyPI and the 114-file kit reconstructed and installed on Debian WSL2 x86-64 with CPython 3.13.5. Do not install R192 with the single-package commands below.

## Standalone Linux a7 (GitHub only)

[Release notice and archive](https://github.com/mmxb88/CTXVYR-public/tree/main/dist/0.1.0a7-linux). This experimental standalone distribution is intended for Linux x86-64 local evaluation, without the official MCP SDK. It does not replace the PyPI installation below. Download [the ZIP](https://raw.githubusercontent.com/mmxb88/CTXVYR-public/main/dist/0.1.0a7-linux/CTXVYR-0.1.0a7-Linux-alpha.zip), verify its SHA-256 against the release notice, extract locally and follow the bundled bilingual instructions. Use a fresh isolated Python environment and synthetic data only. Windows/macOS, real-model a7 evaluation and production security are not qualified. Do not substitute a7 into the pinned PyPI requirements.

## Requirements

- Python 3.10 or later, subject to qualification of the particular release and platform.
- A locally available, authenticated distribution and its independently obtained SHA-256 receipt.
- An isolated Python environment.

The public PyPI a6.post1 wheel has no runtime package dependencies; R192 has its separate pinned dependency set. Native Windows and macOS qualification remains incomplete. Strict trust mode is currently POSIX-only.

## Install from PyPI

In an isolated Python environment:

```sh
python -m pip install ctxvyr==0.1.0a6.post1
ctxvyr --version
```

The published wheel SHA-256 is `4f84853330eb22b9a3e2c32c8350913d33f2c9b5e7c84243da76a3765924d24a`. For hash-enforced installation, see [requirements-pypi.txt](../requirements-pypi.txt). Use `python -m pip install --require-hashes --no-deps -r requirements-pypi.txt` from the directory containing that file.

## Install the legacy GitHub wheel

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

Verify the wheel against its trusted receipt before installation. From the folder containing the downloaded and verified wheel, use:

```sh
python -m pip install --no-index --no-deps ai_context_optimizer-0.1.0a6.post1-py3-none-any.whl
aco --version
```

The legacy GitHub wheel uses `aco`; the PyPI distribution uses `ctxvyr`.

## Standard local MCP

The current interface requires an existing project journal and valid local session configuration. It does not create the source journal. For the PyPI installation with a prepared configuration (use `aco` instead for the legacy wheel):

```sh
ctxvyr mcp --config /absolute/session.json
```

## Experimental strict mode

Strict mode additionally requires a trusted host-managed policy and state directory. It must be explicitly provisioned and must not be silently downgraded to standard mode. Refer to the documentation accompanying the authorized distribution before provisioning; do not recreate missing trust state to bypass revocation.

Copyright (c) 2026 Maher Daoud Brikci. MIT License.
