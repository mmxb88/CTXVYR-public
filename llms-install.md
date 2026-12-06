# CTXVYR — Agent-assisted installation

Public PyPI experimental release: 0.1.0a6.post1. Copyright (c) 2026 Maher Daoud Brikci. MIT.

This guide is intended for MCP-capable coding agents, including Cline. It describes the public package only; it is not a claim of completed Cline qualification or marketplace approval.

## Separate GitHub Linux alpha

[CTXVYR 0.1.0a7](https://github.com/mmxb88/CTXVYR-public/tree/main/dist/0.1.0a7-linux) is a standalone experimental Linux x86-64 distribution, not a PyPI release. Obtain separate operator approval before installing it; follow its bundled instructions and checksum receipt. The official MCP SDK is not included. Do not substitute a7 into the pinned PyPI procedure or infer client, platform, real-model or production qualification from its availability.

## 1. Preconditions

- Ask the operator to approve installing the public package from PyPI into a fresh, isolated Python environment.
- Python 3.10 or later, subject to platform qualification. Native Windows/macOS qualification is incomplete.
- For an MCP session, obtain the absolute path to an existing operator-prepared session JSON and its existing local project journal. Do not invent a journal, its schema, a session configuration, credentials or trust state.
- Stop if a prerequisite is absent. Installation alone does not establish a working MCP session.

## 2. Verify and install the public alpha

Use the pinned [requirements-pypi.txt](requirements-pypi.txt) from the public repository after verifying it against the trusted release receipt. In a new virtual environment, from the repository directory, run:

```sh
python -m pip install --require-hashes --no-deps -r requirements-pypi.txt
ctxvyr --version
```

The expected public wheel SHA-256 is `4f84853330eb22b9a3e2c32c8350913d33f2c9b5e7c84243da76a3765924d24a`. Compare it with the release file at https://pypi.org/project/ctxvyr/0.1.0a6.post1/#files. Checksums are integrity checks, not signatures. Do not substitute an unpublished version or ignore hash failures.

## 3. Configure local MCP

The transport is stdio. The actual documented invocation is:

```sh
ctxvyr mcp --config /absolute/session.json
```

For a client that accepts an `mcpServers` object, this is a **template**, not a ready-to-run configuration:

```json
{
  "mcpServers": {
    "ctxvyr": {
      "command": "/ABSOLUTE/PATH/TO/ISOLATED/ENV/bin/ctxvyr",
      "args": ["mcp", "--config", "/ABSOLUTE/PATH/TO/PREPARED/session.json"]
    }
  }
}
```

Replace both paths with verified absolute local paths before use. On Windows, when standard-mode qualification permits, use the environment's actual Scripts/ctxvyr.exe path and valid Windows JSON escaping. Confirm the client configuration format before editing. Ask the operator before editing client settings; preserve unrelated servers and existing trust controls. Do not enable automatic approval of tools.

## 3a. Automated directory evaluators — synthetic sessions only

The public alpha intentionally refuses to start a session without an operator-prepared `--config`. An evaluator must not treat an invocation lacking this required argument as a valid tool-discovery attempt. Do not remove the argument, disable trust checks or use a real project journal to make an automated scan pass.

For a disposable Linux standard-mode evaluation, consult the [pinned synthetic fixture and recorded wire evidence](https://github.com/mmxb88/CTXVYR-public/tree/f26086cb0142a117d08256ec6323095bbd2b8442/docs/freemcp-a6). The convenience fixture wrapper is provided for reproduction and was not independently rerun. The pinned evidence includes both the [original failed run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47627927226) and the [successful follow-up](https://github.com/mmxb88/CTXVYR-public/actions/runs/47628327916).

Expected discovery for the exact PyPI version 0.1.0a6.post1 in standard mode:

| Tool | Input | Expected scope |
| --- | --- | --- |
| describe | empty object | Describe the advisory session |
| lookup | keys array, 1–32 nonempty strings | Read exact knowledge keys |
| audit | empty object | Report explicit rules and contradictions |
| inspect | empty object | Report stability and logic diagnostics |

Use initialization, initialized notification and tools/list in the negotiated MCP protocol; discovery is distinct from successful execution of each tool. A healthy synthetic fixture and an expired optional hypothesis permitted all four calls in the recorded follow-up. An expired critical constraint intentionally caused inspect to refuse; do not interpret that negative control as a general discovery failure. Strict mode is separate and advertises a narrower tool set.

These records are maintainer-produced standard-mode Linux evidence, not independent certification, provenance attestation, or qualification of the separate R192 release.

## 4. Verify integration

Using the actual selected MCP client, initialize the local server and request its tool list against a prepared non-sensitive test journal. Verify a documented read-only operation against known test data, and confirm the original journal is unchanged. Retain a sanitized record of package hash, client version, OS, negotiated protocol, observed result and limitations. A successful `--version` alone is not proof of interoperability.

Do not enable strict POSIX mode unless trusted host-managed policy and state are already provisioned by the operator. Never bypass revocation or silently downgrade.

The public package is free. No payment, remote endpoint or model API key is required by the documented local runtime. Do not request secrets or transmit project data to third parties merely to install the server.

See [installation](docs/installation.md), [security policy](SECURITY.md), [security limitations](docs/security.md), and [license](LICENSE).
