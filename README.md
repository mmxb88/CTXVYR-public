# CTXVYR

**Local-first context optimization and cognitive integrity for AI agents.**

CTXVYR (formerly AI Context Optimizer) is an experimental engine for maintaining project continuity, preserving evidence and reconstructing relevant context for AI assistants. It complements language models rather than replacing their judgment.

## What CTXVYR is designed to do

- Maintain a transactional, project-isolated journal of goals, constraints, facts, hypotheses, evidence and decisions.
- Retrieve relevant context within explicit resource limits while preserving critical information or reporting that the limits cannot be met.
- Track provenance, revisions, expiration and structured contradictions.
- Resume from validated checkpoints without silently replaying unconfirmed operations.
- Support local Model Context Protocol (MCP) integrations over standard input/output, including an experimental strict trust mode on supported POSIX hosts.

## Project status

**Experimental research — not a production-certified release.** This repository publishes documentation and an experimental Python wheel. The development repository, private tests and research evidence remain private. The wheel contains the 46 Python runtime modules, licensed under MIT. Cognitive accuracy, token savings and platform compatibility depend on the workload and environment; no universal improvement or elimination of hallucinations is guaranteed.

- [Architecture and scope](docs/architecture.md)
- [Installation guide](docs/installation.md)
- [Security and limitations](docs/security.md)
- [MIT License](LICENSE)

## Download

- [CTXVYR 0.1.0a6.post1 Python wheel](dist/ai_context_optimizer-0.1.0a6.post1-py3-none-any.whl) — experimental, unsigned public packaging of the a6 runtime.
- [SHA-256 checksum](dist/SHA256SUMS.txt)
- [Installation guide](docs/installation.md)

This first public package retains the distribution name `ai-context-optimizer` and command `aco` for compatibility. No PyPI release is claimed.

## Registry preparation

- [Registry publication status and draft metadata](docs/registry/README.md)
- The proposed namespace is `io.github.mmxb88/ctxvyr`. This is not yet a published registry entry.

## Author and attribution

Created by **Maher Daoud Brikci**.

Copyright (c) 2026 Maher Daoud Brikci

The public materials in this repository are provided under the MIT License. Only the selected public runtime package is distributed here; the private development history and research data are not distributed.
