<p align="center"><img src="assets/readme/brand/hero.svg" width="100%" alt="CTXVYR — Context that lasts. Intelligence that builds."></p>

<p align="center"><a href="https://ctxvyr-engine.maherdaoudbricki.workers.dev">Website</a> · <a href="README.fr.md">Français</a> · <a href="docs/architecture.md">Architecture</a> · <a href="docs/installation.md">Developers</a> · <a href="LICENSE">MIT License</a></p>

# Context infrastructure for AI

**CTXVYR gives AI workflows a durable, structured project context.** Preserve the decisions, facts and constraints that matter; retrieve relevant knowledge instead of replaying an entire conversation; and inspect what is supported by recorded evidence.

Built for research, engineering and long-running agent workflows, CTXVYR complements language models rather than replacing them.

## The context layer

<img src="assets/readme/brand/lifecycle.svg" width="100%" alt="CTXVYR context lifecycle: preserve in a journal, retrieve relevant context, verify against evidence">

| Preserve | Retrieve | Verify |
| --- | --- | --- |
| Transactional, versioned project knowledge with provenance. | Project-scoped selection under explicit resource limits. | Structured consistency checks and recovery from validated checkpoints. |

CTXVYR separates current knowledge from superseded entries and assumptions. It keeps context separate from permission to act, so retrieved information does not silently authorize an operation.

## One engine, multiple AI ecosystems

CTXVYR's cloud direction is a model-independent MCP connector for compatible AI assistants. The remote candidate exposes five read-only tools: `list_projects`, `describe`, `lookup`, `audit`, and `inspect`. It uses account-scoped project access, structured results and a protected storage architecture.

**Integration targets:** ChatGPT · Claude · Gemini · Qwen · DeepSeek · Kimi · GLM · ERNIE.

The local engine is available under MIT today. The hosted connector is in development; public access and platform integrations are not yet released. [Integration roadmap](docs/agent-platform-matrix.md).

## Designed for controlled access

The local engine uses a transactional journal. The remote staging architecture adds signed-token verification, isolated project access, AES-256-GCM persistent snapshots, temporary volatile SQLite workspaces, key rotation and bounded request admission. These are scoped experimental capabilities; deployment, external OAuth and operational security remain release gates.

[Architecture](docs/architecture.md) · [Security](docs/security.md) · [Cloud qualification](docs/cloud-qualification.md)

## Build with CTXVYR

[Python package](https://pypi.org/project/ctxvyr/0.1.0a6.post1/) · [Local integration guide](llms-install.md) · [Developer documentation](docs/start-here.md) · [Release archive](https://github.com/mmxb88/CTXVYR-public/releases)

The public engine is an experimental local alpha. The earlier standard-mode MCP interface exposes four tools; the five-tool interface belongs to the remote candidate. Technical receipts, distribution history and limitations are maintained separately in the documentation.

---

**CTXVYR** · Created by Maher Daoud Brikci · Copyright © 2026 · [MIT License](LICENSE)
