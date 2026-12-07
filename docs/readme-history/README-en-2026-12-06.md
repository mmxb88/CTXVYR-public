# CTXVYR

[English](README.md) · [Français](README.fr.md)

**Local-first context optimization and cognitive integrity for AI agents.**

CTXVYR (formerly AI Context Optimizer) is an experimental engine for maintaining project continuity, preserving evidence and reconstructing relevant context for AI assistants. It complements language models rather than replacing their judgment.

[![PyPI](https://img.shields.io/pypi/v/ctxvyr?include_prereleases)](https://pypi.org/project/ctxvyr/0.1.0a6.post1/) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Listed on FreeMCP](https://freemcp.in/badges/listed.svg)](https://freemcp.in/servers/mmxb88-ctxvyr-public)

**[Official website](https://ctxvyr-engine.maherdaoudbricki.workers.dev) · [Start with the free R192 Linux preview](docs/r192-quickstart.md) · [PyPI alpha](https://pypi.org/project/ctxvyr/0.1.0a6.post1/) · [Support development](https://buy.stripe.com/fZu4gAfulgdE2nl6do3oA05) · [Product facts and media kit](docs/product.md) · [Share CTXVYR](docs/launch.md)**

**Latest Linux preview (R192):** [Download ZIP (373 kB)](https://github.com/mmxb88/CTXVYR-public/releases/download/r192-linux-preview/CTXVYR-R192-distribution-preview.zip) · [GitHub prerelease](https://github.com/mmxb88/CTXVYR-public/releases/tag/r192-linux-preview) · [Qualification and installation](docs/r192-preview.md). Includes the local graphical dashboard and administration CLI. Requires pinned third-party wheels; PyPI acquisition and fresh installation verified on Debian WSL2 x86-64 / CPython 3.13.5. Separate from PyPI and not production-certified.

## What CTXVYR is designed to do

- Maintain a transactional, project-isolated journal of goals, constraints, facts, hypotheses, evidence and decisions.
- Retrieve relevant context within explicit resource limits while preserving critical information or reporting that the limits cannot be met.
- Track provenance, revisions, expiration and structured contradictions.
- Resume from validated checkpoints without silently replaying unconfirmed operations.
- Support local Model Context Protocol (MCP) integrations over standard input/output, including an experimental strict trust mode on supported POSIX hosts.

## Project status

**Experimental research — not a production-certified release.** This repository publishes documentation, experimental Python distributions, the R192 Linux preview and the earlier R19 MCP pilot under MIT. Separate research evidence is not included in the distribution. Cognitive accuracy, token savings and platform compatibility depend on the workload and environment; no universal improvement or elimination of hallucinations is guaranteed.

- [Architecture and scope](docs/architecture.md)
- [Installation guide](docs/installation.md)
- [Agent-assisted MCP installation](llms-install.md)
- [Security and limitations](docs/security.md)
- [MIT License](LICENSE)

**New graphical preparation assistant:** [Download and verify the separate 33.8 kB FR/EN helper](dist/r192-distribution/assistant/README.md). The earlier English GUI successfully prepared the actual R192 kit under Ubuntu 24.04 (29 pinned wheels; 114 files verified). French widgets tested locally. Linux x86-64, Python 3.13, pip and Tk required; no automatic privileged installation.

**New to CTXVYR?** Choose the [R192 preparation guide](docs/r192-quickstart.md) for the latest Linux preview, or the [free R19 Linux quickstart](docs/r19-quickstart.md) for a focused local MCP pilot. We welcome [independent pilot testers](https://github.com/mmxb88/CTXVYR-public/issues/1), including reports of failed installations. No subscription required.

## Install from PyPI

```sh
python -m pip install ctxvyr==0.1.0a6.post1
ctxvyr --version
```

[Official PyPI release](https://pypi.org/project/ctxvyr/0.1.0a6.post1/) — experimental prerelease, MIT. The published wheel SHA-256 is `4f84853330eb22b9a3e2c32c8350913d33f2c9b5e7c84243da76a3765924d24a`.

## Experimental Linux standalone alpha (GitHub only)

**[CTXVYR 0.1.0a7 — Linux x86-64 alpha](dist/0.1.0a7-linux/README.md)** · [Download ZIP](dist/0.1.0a7-linux/CTXVYR-0.1.0a7-Linux-alpha.zip). Free MIT-licensed experimental distribution, separate from the PyPI release. Windows, macOS, real-model a7 evaluation and production security are not qualified. Read the release notice and verify the SHA-256 before installation. The official MCP SDK is not included.

## Experimental Linux pilot R19 (GitHub only)

**[Download the R19 pilot ZIP](https://github.com/mmxb88/CTXVYR-public/raw/refs/heads/main/dist/linux-pilot-r19/CTXVYR-R19-Linux-Pilot-CANDIDAT.zip)** · [Scope and SHA-256](dist/linux-pilot-r19/README.md) · [Quickstart and feedback](docs/r19-quickstart.md). Free MIT pilot for local MCP evaluation with synthetic data. Separate from the standalone a7 Linux alpha and PyPI; not production-certified.

## Legacy GitHub download

- [CTXVYR 0.1.0a6.post1 Python wheel](dist/ai_context_optimizer-0.1.0a6.post1-py3-none-any.whl) — experimental, unsigned public packaging of the a6 runtime.
- [SHA-256 checksum](dist/SHA256SUMS.txt)
- [Installation guide](docs/installation.md)

The earlier GitHub wheel retains the distribution name `ai-context-optimizer` and command `aco`. For new installations use the verified PyPI distribution `ctxvyr` and command `ctxvyr`.

## Registry and directory status

- [FreeMCP listing](https://freemcp.in/servers/mmxb88-ctxvyr-public) — approved and published on December 6, 2026, for PyPI 0.1.0a6.post1 and its four standard-mode MCP tools. Status: Documentation reviewed; maintainer-provided runtime evidence acknowledged separately. [Maintainer decision](https://github.com/strbbrn/freemcp-registry/issues/71#issuecomment-7454613853) · [Reproducible evidence](https://github.com/mmxb88/CTXVYR-public/blob/f26086cb0142a117d08256ec6323095bbd2b8442/docs/freemcp-a6/README.md). This is not independent security or production certification.
- [Registry publication status and draft metadata](docs/registry/README.md)
- Namespace: `io.github.mmxb88/ctxvyr`. Third-party directories list the PyPI alpha under this namespace; direct confirmation from the official registry API is pending.

## Public website

The [static website source](site/index.html) and [deployment guide](docs/website.md) are available. The official public showcase is [https://ctxvyr-engine.maherdaoudbricki.workers.dev](https://ctxvyr-engine.maherdaoudbricki.workers.dev). The maintainer has confirmed its mobile display; independent external availability and checkout navigation have not yet been verified.

## Support CTXVYR development

**CTXVYR Premium — optional supporter membership.** The first 30 days are free, followed by **US$0.99/month plus applicable taxes**, automatically renewed until cancelled. The public MIT-licensed software remains free; no exclusive premium functionality is currently included.

- [Start a 30-day free trial](https://buy.stripe.com/fZu4gAfulgdE2nl6do3oA05) (Stripe-hosted checkout).
- [Manage or cancel your membership](https://billing.stripe.com/p/login/aFa14obe5e5we637hs3oA00) (Stripe-hosted customer portal).
- [Membership and billing details](docs/membership.md).

Cancel before the free trial ends to avoid the first recurring charge.

## Author and attribution

Created by **Maher Daoud Brikci**.

Copyright (c) 2026 Maher Daoud Brikci

The public materials in this repository are provided under the MIT License. The distributed artifacts and their scope are listed above. Private research data are not included in the public packages.
