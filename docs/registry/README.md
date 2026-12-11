## Current distribution (2026-12-11 UTC)

[Official registry: 0.1.0a6.post4](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.mmxb88%2Fctxvyr/versions/0.1.0a6.post4) · [Installation](../installation.md) · [Volunteer feedback](https://github.com/mmxb88/CTXVYR-public/issues/1).
VerifyMCP still reports post1 (40/100, scan 10 December); no post4 score, scanner recognition of the PEP 740 provenance or scanner capture of the four tools is confirmed. FreeMCP already has a post1 record; do not submit a duplicate. Piwheels detects post4 but does not mirror the binary-only release.

## Historical records

# Registry publication preparation

**Status (2026-12-07): official MCP Registry entry confirmed for the local PyPI version.** The [public PyPI release](https://pypi.org/project/ctxvyr/0.1.0a6.post1/) contains the expected author, MIT license, ownership marker and wheel checksum `4f84853330eb22b9a3e2c32c8350913d33f2c9b5e7c84243da76a3765924d24a`.

Proposed namespace: `io.github.mmxb88/ctxvyr`.

The [draft metadata](server.draft.json) follows the 2025-12-11 schema fields. The exact local record is confirmed by the official public API. The candidate requires an existing local journal and a prepared session JSON; it is not a remote hosted endpoint. No production or official SDK certification is claimed. The runtime handshake retains the historical server identity for compatibility.

## FreeMCP — approved listing (2026-12-06)

- [Published listing](https://freemcp.in/servers/mmxb88-ctxvyr-public) — PyPI 0.1.0a6.post1; describe, lookup, audit and inspect in standard mode.
- [Approval and publication confirmation](https://github.com/strbbrn/freemcp-registry/issues/71#issuecomment-7454613853) — issue #71 closed after maintainer review.
- Review label: Documentation reviewed; maintainer-provided runtime evidence acknowledged separately. [Reproducible evidence](https://github.com/mmxb88/CTXVYR-public/blob/f26086cb0142a117d08256ec6323095bbd2b8442/docs/freemcp-a6/README.md).

The listing is separate from the official Model Context Protocol registry, whose local record has now been confirmed directly. It is not independent security certification, verified adoption or a claim about the separate Linux distributions.

## VerifyMCP observation (2026-12-06)

[External automated evaluation](https://verifymcp.io/servers/mmxb88-ctxvyr/ctxvyr) covers the existing PyPI 0.1.0a6.post1 release only. The reported score is 25/100; six checks could not complete, and no known CVEs were reported by the evaluator. No provenance attestation was found. Its generated launch example omits the required operator-provided `--config` value, so it is incomplete, not a ready-to-run server invocation. The reason for the failed tool capture has not been established independently. Use the [pinned synthetic setup and recorded MCP exchanges](https://github.com/mmxb88/CTXVYR-public/blob/f26086cb0142a117d08256ec6323095bbd2b8442/docs/freemcp-a6/README.md) to prepare a real local session and distinguish expected fail-closed behavior from integration failure. No new scan, score improvement or independent security certification is claimed. The official local record is confirmed; no duplicate submission.

## VerifyMCP follow-up (2026-12-08 UTC)

[VerifyMCP](https://verifymcp.io/servers/mmxb88-ctxvyr/ctxvyr) now displays **40/100** for the same PyPI package version, scan dated December 7. Its changelog attributes the change from 25 to 40 to the malware-check status returning from unverified to pass. It still cannot report a tool capture, and no provenance attestation is displayed. Its generated `uvx ctxvyr mcp` invocation is incomplete without the operator's required `--config` value. This is a verified installation-documentation gap, not proof of the scanner's underlying failure. The reproducible path is the [pinned synthetic setup](https://github.com/mmxb88/CTXVYR-public/blob/f26086cb0142a117d08256ec6323095bbd2b8442/docs/freemcp-a6/README.md), never real project data. No new package, scan, or certification is claimed.

## VerifyMCP follow-up (2026-12-08 scan)

The [public scanner report](https://verifymcp.io/servers/mmxb88-ctxvyr/ctxvyr) now reports 25/100 for the unchanged `0.1.0a6.post1` package. Its changelog attributes the 15-point decrease to malware scanning changing from pass to unverified, not to a detected malicious file. Eight checks ran and six could not complete. Five runtime-related categories remain unverified because the scanner captured no handshake or tool list. No known CVEs are reported by that scan. No build-provenance attestation is reported. The generated install command still omits the required operator-provided session configuration, which the report explicitly labels incomplete. This does not establish the cause of the private sandbox failure.

### Corrective actions

- Preserve the required explicit local session and fail-closed behavior. Supply only a dedicated synthetic journal and valid configuration for independent testing; never use a real project journal or silently fall back to fabricated tool responses.
- For a future separately qualified package, establish the exact source commit, build recipe and reproducible artifact identity. Use a dedicated approved PyPI Trusted Publisher workflow with signed attestations, following [PyPI attestation documentation](https://docs.pypi.org/attestations/producing-attestations/) and independently verify the downloaded artifacts. A publication attestation identifies the publisher; it is not by itself proof of reproducible compilation or security certification.
- Do not reupload the existing release, claim a retrospective build attestation from an unrelated workflow or remove authentication/configuration requirements to improve a score.
- Request an independent rescan only after the actual configuration path or new qualified distribution is available. No new PyPI upload, attestation, external support request or scan was performed here.

## Local startup comparison (2026-12-08 UTC)

A fresh Linux virtual environment installed the public PyPI `0.1.0a6.post1` wheel with SHA-256 `4f84853330eb22b9a3e2c32c8350913d33f2c9b5e7c84243da76a3765924d24a`, without dependencies. In a clean subprocess environment, the same installed executable yielded two different outcomes:

| Launch arguments | Direct observation |
| --- | --- |
| `mcp` | No MCP output; stderr `aco: local session refused`. A separate missing-config confirmation returned exit code 2. |
| `mcp --config /absolute/path/to/session.json` | MCP `initialize` returned protocol `2025-06-18`; `tools/list` advertised `describe`, `lookup`, `audit`, and `inspect`. |

The configuration came from the [pinned synthetic fixture generator](https://github.com/mmxb88/CTXVYR-public/blob/f26086cb0142a117d08256ec6323095bbd2b8442/docs/freemcp-a6/prepare_demo.py). Before and after the probe, the fixture database had SHA-256 `77561e172ddab886a12c2c7729f2d472769f90bcfb7dbd31feacc23b4f89bee5`. The two main outputs had SHA-256 `a9293eec22fab8dea0121a0613820d293a66b18292c51a4ac8c61f37521236a3` (missing-config stderr) and `81176584a73ea79cb5607664f07f6dc74fa7d562bfc1cb4852cbf9a9f6cda5f3` (configured stdout).

This reproduces a concrete difference with and without a valid session. It does not reproduce VerifyMCP's private sandbox, identify its failure cause, change any published artifact or qualify a hosted connector.

## Direct official registry observation (2026-12-07)

[Read-only official API result](https://github.com/mmxb88/CTXVYR-public/actions/runs/47903312995) and [recorded evidence](https://github.com/mmxb88/CTXVYR-public/blob/70dbaf8f7fcf92ef87bb93bb549b807192c69b1d/experimental/remote-mcp-r38/evidence.json): exact namespace `io.github.mmxb88/ctxvyr`, version `0.1.0a6.post1`, one package, zero remotes, complete returned page. The proposed `io.github.mmxb88/ctxvyr-cloud` returned no exact match. No registry mutation performed. This confirms local registration, not remote availability or marketplace approval.

## Publication sequence (maintainer only)

1. Completed: the PyPI release and expected checksum have been verified. No additional upload is necessary.
2. Completed: PyPI exposes the exact distribution version and description marker `mcp-name: io.github.mmxb88/ctxvyr`.
3. Completed: verify the exact existing record via the [official registry API](https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.mmxb88%2Fctxvyr). Third-party indexes already report this version; do not initiate another publication merely to confirm it. If the exact record exists, no publication is needed. An unavailable API response is not evidence of absence.
4. Verify subsequent directory listings and attribution. No paid placement is authorized.

## External discovery observations (2026-12-05)

- [ToolCenter MCP directory](https://www.toolcenter.ai/en/mcp): lists CTXVYR, io.github.mmxb88/ctxvyr, version 0.1.0a6.post1, from its daily official-registry synchronization.
- [InnerVault library](https://innervault.aetherai.pro/library/?page=5&q=cog): indexes the same namespace and PyPI version, marked updated 2026-12-04, with the official registry named as source.
- [AIDir3 related-server listing](https://aidir3.com/mcp/servers/io-github-atifjubaer--fastrmemory): includes the CTXVYR namespace and description among similar servers.
- [PulseMCP submission page](https://www.pulsemcp.com/submit): direct submissions currently paused, with official-registry ingestion recommended.
- Glama ownership metadata is already present in [glama.json](../../glama.json); this does not establish listing or account claim.

These are public discovery signals, not endorsements, verified installs, active users or revenue. The official registry API was subsequently queried successfully on 2026-12-07. The above records describe the PyPI alpha, not the separate R19 GitHub pilot. No new publication, package change or paid placement was performed.

Reference: https://github.com/modelcontextprotocol/registry/blob/main/docs/modelcontextprotocol-io/quickstart.mdx

Copyright (c) 2026 Maher Daoud Brikci. MIT License.
