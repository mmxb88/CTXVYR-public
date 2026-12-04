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

**Experimental research — not a production-certified release.** This public repository contains documentation only. The implementation and research evidence remain private. No public package or downloadable executable is announced here. Cognitive accuracy, token savings and platform compatibility depend on the workload and environment; no universal improvement or elimination of hallucinations is guaranteed.

- [Architecture and scope](docs/architecture.md)
- [Installation guide](docs/installation.md)
- [Security and limitations](docs/security.md)
- [MIT License](LICENSE)

## Author and attribution

Created by **Maher Daoud Brikci**.

Copyright (c) 2026 Maher Daoud Brikci

The public materials in this repository are provided under the MIT License. This repository does not distribute the private implementation or its research data.
