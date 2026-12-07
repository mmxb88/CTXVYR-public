<p align="center"><img src="assets/readme/hero.svg" alt="CTXVYR — local-first context engineering" width="100%"></p>

<p align="center"><b>Keep project context consistent across AI sessions.</b></p>
<p align="center"><a href="README.fr.md">Français</a> · <a href="https://ctxvyr-engine.maherdaoudbricki.workers.dev">Website</a> · <a href="docs/start-here.md">Start here</a> · <a href="docs/architecture.md">Architecture</a> · <a href="LICENSE">MIT License</a></p>

CTXVYR is an experimental, local-first context engineering engine for AI agents. It maintains a versioned project journal, retrieves bounded context, tracks evidence and verifies structured responses against recorded knowledge. It complements language models rather than replacing them.

## Product priority: agent-native plugin

CTXVYR now targets a hosted MCP connector for ChatGPT, Claude and compatible agents, with no Windows installer or end-user ZIP. The existing local MCP implementation is the technical baseline; remote hosting, client qualification and directory publication remain pending. Windows executable development is suspended and existing demonstrations are retained.

[Roadmap and release gates](docs/agent-plugin-roadmap.md) · [Platform targets](docs/agent-platform-matrix.md)

## Start here

**Choose one path based on your goal.** All public distributions are free and experimental.

- **Windows:** [Try the graphical demo](docs/start-here.md#windows-graphical-demonstration) — one ZIP, three synthetic scenarios, not a full installation.
- **Linux:** [Prepare R192](docs/start-here.md#linux-r192-preview) — the consolidated local preview.
- **MCP:** [Integrate a local pilot](docs/start-here.md#mcp-developer-pilot).
- **Python:** [Install the earlier PyPI alpha](docs/start-here.md#pypi-alpha).

[Complete step-by-step guide](docs/start-here.md) · [Français](docs/start-here.fr.md)

## 01 — The problem

Long-running AI workflows lose constraints, confuse assumptions with facts and repeat unconfirmed operations. CTXVYR is designed to preserve a reproducible project state, rather than relying on an ever-growing conversation.

## 02 — Architecture and context continuity

<img src="assets/readme/architecture.svg" alt="Project journal, bounded retrieval, read-only verification, structured result" width="100%">

<p align="center"><img src="assets/readme/context-continuity.gif" alt="Illustrated sequence: record a project fact, retrieve bounded context, resume from a validated checkpoint" width="720"></p>

*Illustration of the intended context lifecycle; not a recording of a live execution.*

| Capability | Design |
| --- | --- |
| Project continuity | Versioned goals, constraints, facts, hypotheses and decisions in a transactional journal. |
| Bounded retrieval | Select relevant context within explicit resource limits; report insufficient capacity. |
| Evidence | Track provenance, revisions, expiration and structured contradictions. |
| Recovery | Reconstruct the last validated state; leave unconfirmed actions pending. |
| Integration | Local MCP over stdio; existing journal and valid session configuration required. |

## 03 — Verification, not blind trust

<p align="center"><img src="assets/readme/response-verification.gif" alt="Illustrated synthetic example: Quebec matches the recorded region; an invented value is refused" width="720"></p>

*Illustration based on the [native Windows synthetic router tests](experimental/windows-native-r192/windows-real-router-evidence.json). The actual test suite verifies available and missing values, rejects a fabricated value and refuses action-authority injection. Context is data, not authorization.*

## 04 — Choose a distribution

| Distribution | Scope | Start |
| --- | --- | --- |
| **R192 Linux preview** | Local dashboard, CLI and recovery; Linux x86-64 / Python 3.13 | [Download](https://github.com/mmxb88/CTXVYR-public/releases/download/r192-linux-preview/CTXVYR-R192-distribution-preview.zip) · [Guide](docs/r192-quickstart.md) |
| **Windows router demo** | Synthetic read-only original engine, authenticated supervised worker; separate GUI | [Single ZIP](https://raw.githubusercontent.com/mmxb88/CTXVYR-public/main/dist/windows-quick-demo/CTXVYR-R192-Windows-Quick-Demo.zip) · [Guide](docs/start-here.md#windows-graphical-demonstration) |
| **PyPI alpha** | 0.1.0a6.post1; separate experimental runtime | [PyPI](https://pypi.org/project/ctxvyr/0.1.0a6.post1/) · [Install](docs/installation.md) |
| **R19 Linux MCP pilot** | Focused synthetic local MCP evaluation | [Quickstart](docs/r19-quickstart.md) |
| **a7 Linux standalone alpha** | Earlier GitHub-only experimental package | [Download and scope](dist/0.1.0a7-linux/README.md) |

The public software is free under MIT. The Linux preview requires separately acquired pinned dependencies. The Windows quick demo includes both original ZIPs and the GUI; Python 3.13 x64 with Tk is still required. It is not a full Windows installation.

For the older PyPI alpha, in an isolated Python environment:

```sh
python -m pip install ctxvyr==0.1.0a6.post1
ctxvyr --version
```

## 05 — Reproducible evidence

| Qualification | Observed result | Evidence |
| --- | --- | --- |
| Original bundled R192 Linux candidate | 204 checks passed | [Scope](docs/r192-preview.md) |
| Lightweight Linux dependency acquisition | 114 files verified; 41 wheels installed | [Fresh-install evidence](dist/r192-distribution/evidence/2026-12-06-pypi-linux-x86_64) |
| Windows original router integration | 8/8 synthetic native tests | [Receipt](experimental/windows-native-r192/windows-integrated-router-evidence.json) |
| Windows graphical demo | 8/8 automated tests; 3 real worker modes | [Receipt](dist/windows-router-preview/windows-gui-evidence.json) |

These are separate, scoped evaluations, not an aggregate score or independent certification. No universal token savings or hallucination-elimination claim. Windows 10/11 desktop, full Windows/macOS distribution, production isolation and actual user-journal access in the Windows demo remain unqualified.

## 06 — Documentation and participation

[Architecture](docs/architecture.md) · [Security and limits](docs/security.md) · [MCP setup](llms-install.md) · [Linux preparation assistant](dist/r192-distribution/assistant/README.md) · [Release notes](docs/r192-release-notes.md) · [Registry status](docs/registry/README.md) · [Product facts](docs/product.md)

[FreeMCP](https://freemcp.in/servers/mmxb88-ctxvyr-public) lists the pinned PyPI alpha and four standard-mode tools. This is a documentation review, not independent security certification. [Registry decision](https://github.com/strbbrn/freemcp-registry/issues/71#issuecomment-7454613853).

Independent pilot feedback is welcome: [report a result or installation issue](https://github.com/mmxb88/CTXVYR-public/issues/new?template=pilot-feedback.md). [Optional supporter membership](docs/membership.md) is not required to use the software.

<details>
<summary>Historical distributions and previous README</summary>

[Preserved English README](docs/readme-history/README-en-2026-12-06.md) · [Preserved French README](docs/readme-history/README-fr-2026-12-06.md). These snapshots retain older links and historical status; the current sections above take precedence.
</details>

---

Created by **Maher Daoud Brikci** · Copyright (c) 2026 · [MIT License](LICENSE)
