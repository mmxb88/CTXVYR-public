<p align="center"><img src="assets/readme/v2/hero.svg" width="100%" alt="CTXVYR — Context infrastructure for AI"></p>

<p align="center"><strong>Continuity beyond the conversation.</strong></p>

<p align="center">
<a href="README.fr.md">Français</a> ·
<a href="https://ctxvyr-engine.maherdaoudbricki.workers.dev">Showcase</a> ·
<a href="docs/cloud-qualification.md">Technical evidence</a> ·
<a href="https://github.com/mmxb88/CTXVYR-public/releases/tag/r192-linux-preview">Releases</a> ·
<a href="LICENSE">MIT</a>
</p>

<p align="center">
<img alt="Local engine: alpha" src="https://img.shields.io/badge/Local_engine-alpha-364952?style=flat-square">
<img alt="Cloud MCP: staging" src="https://img.shields.io/badge/Cloud_MCP-staging-527a7d?style=flat-square">
<img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-364952?style=flat-square">
</p>

**CTXVYR is a context-engineering engine for AI assistants and agents.** It preserves project knowledge in a versioned journal, retrieves relevant context within explicit limits, and exposes evidence and consistency diagnostics. The goal is to make long-running AI work easier to resume, inspect and verify — without relying on an ever-growing chat history.

> **Available today:** experimental local engine and local MCP pilot. **In development:** authenticated remote MCP connector. No public Cloud MCP endpoint or approved assistant integration is available yet.

## 01 / The context problem

A conversation is not a reliable project state. Constraints disappear, assumptions become indistinguishable from facts, and unconfirmed work can be mistaken for completed work. CTXVYR separates recorded knowledge from model inference.

| Preserve | Retrieve | Verify |
| :--- | :--- | :--- |
| Versioned facts, constraints, decisions and provenance | Bounded, project-scoped context instead of replaying the entire history | Compare against recorded evidence, inspect contradictions and reconstruct validated checkpoints |

<p align="center"><img src="assets/readme/v2/cloud-context.gif" width="100%" alt="Four-step conceptual animation: assistant request, OAuth authorization, project journal retrieval and structured result"></p>

*Illustration of the target hosted experience; not a live recording. The local engine is available separately.*

## 02 / A shared context layer for AI

The target experience is a single secure MCP connector accessed from compatible assistants, without Python, an executable or ZIP downloads for the end user. The assistant explicitly calls CTXVYR tools; the service does not silently intercept conversations.

<img src="assets/readme/v2/architecture.svg" width="100%" alt="Staging architecture: assistant, access boundary, original engine and encrypted vault">

| Remote MCP tool | Purpose |
| --- | --- |
| `list_projects` | List active projects authorized for the account. |
| `describe` | Inspect project context and journal status. |
| `lookup` | Retrieve entries by exact recorded keys. |
| `audit` | Inspect recorded rules and potential contradictions. |
| `inspect` | Examine stability and logical consistency. |

The remote staging surface is read-only. Tools return structured data and retain a text fallback. These diagnostics do not authorize actions. The earlier local alpha exposes four standard tools, not the five-tool remote candidate.

**Target ecosystems:** ChatGPT · Claude · Gemini · Qwen · DeepSeek · Kimi · GLM · ERNIE.

Each client must be qualified independently. Developer API integration does not imply an approved consumer directory listing. [Platform matrix](docs/agent-platform-matrix.md) · [Cloud qualification](docs/cloud-qualification.md).

## 03 / Security architecture

<p align="center"><img src="assets/readme/v2/vault-security.gif" width="100%" alt="Conceptual animation: token verification, project isolation, volatile SQLite reads and AES-256-GCM persistent protection"></p>

*Illustrated R12–R13 design, not an independent security certification.*

The experimental remote candidate uses signed-token validation, account and project isolation, an encrypted persistent vault (AES-256-GCM), bounded admission, local TLS/HSTS and operator-controlled key rotation and recovery. SQLite is decrypted in a private volatile workspace for engine operations. Rollback detection depends on a separately trusted reference; it is not resistant to full-system rollback. Real provider authentication, public HTTPS, production operations and independent review remain release gates.

[Security limitations](docs/security.md) · [Remote evidence and release gates](docs/cloud-qualification.md).

## 04 / Research evidence

| Qualification | Observed result | Reproducible receipt |
| --- | ---: | --- |
| R10 encrypted vault, real Linux tmpfs | 5/5 | [Actions](https://github.com/mmxb88/CTXVYR-public/actions/runs/47773771122) |
| R11 actual loopback HTTP, original engine | 3/3 | [Actions](https://github.com/mmxb88/CTXVYR-public/actions/runs/47775301607) |
| R12 key rotation and process recovery | 6/6 | [Actions](https://github.com/mmxb88/CTXVYR-public/actions/runs/47775701269) |
| R13 local TLS and request admission | 4/4 | [Actions](https://github.com/mmxb88/CTXVYR-public/actions/runs/47776690543) |
| R14 OAuth discovery and provider profile | 4/4 | [Actions](https://github.com/mmxb88/CTXVYR-public/actions/runs/47778754344) |

**83 historical test passes across R1–R14** as of December 7, 2026. Separate scoped evaluations, not a single full regression run, independent certification, or a production benchmark. The latest public Linux R192 preview separately recorded 204 checks. [Full scope and limits](docs/cloud-qualification.md).

<p align="center"><img src="assets/readme/response-verification.gif" width="720" alt="Synthetic verification illustration: recorded value accepted, fabricated value refused"></p>

*Illustrated example based on [synthetic native router evidence](experimental/windows-native-r192/windows-real-router-evidence.json). No universal hallucination-elimination or token-savings claim.*

## 05 / Get started

| Available path | Access |
| --- | --- |
| Local Python alpha | [PyPI](https://pypi.org/project/ctxvyr/0.1.0a6.post1/) · [Installation](docs/installation.md) |
| Local MCP developer pilot | [Guide](docs/start-here.md#mcp-developer-pilot) · [MCP configuration](llms-install.md) |
| R192 Linux preview | [Release](https://github.com/mmxb88/CTXVYR-public/releases/tag/r192-linux-preview) · [Quickstart](docs/r192-quickstart.md) |
| Hosted MCP connector | In qualification; not yet publicly available. |

Local distributions are free under MIT. Windows demonstrations are historical, not a required installation path for the future hosted connector.

<details>
<summary>Historical distributions, Windows demo and reproducible local installation</summary>

[Complete local start guide](docs/start-here.md) · [Windows graphical demonstration](docs/start-here.md#windows-graphical-demonstration) · [R19 Linux pilot](docs/r19-quickstart.md) · [Standalone a7 alpha](dist/0.1.0a7-linux/README.md) · [R192 release evidence](docs/r192-preview.md).

```sh
python -m pip install ctxvyr==0.1.0a6.post1
ctxvyr --version
```

Use an isolated environment. The local MCP alpha requires an existing journal and valid session configuration.

[Previous public README, preserved](docs/readme-history/README-en-2026-12-07.md).

</details>

## 06 / Open research and next milestones

**Next:** real OAuth → stable public HTTPS → external MCP Inspector and VerifyMCP checks → client-by-client qualification → directory review. No VerifyMCP score is claimed. [FreeMCP](https://freemcp.in/servers/mmxb88-ctxvyr-public) lists the earlier local PyPI alpha; this is a documentation review, not a security certificate or hosted connector approval.

[Architecture](docs/architecture.md) · [Cloud release gates](docs/cloud-qualification.md) · [Product facts](docs/product.md) · [Report a pilot result](https://github.com/mmxb88/CTXVYR-public/issues/new?template=pilot-feedback.md) · [Optional membership](docs/membership.md)

---

<p align="center"><strong>CTXVYR</strong><br>Created by <strong>Maher Daoud Brikci</strong> · Copyright © 2026 · <a href="LICENSE">MIT License</a></p>
