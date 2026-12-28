<p align="center"><img src="assets/readme/brand/hero.svg" width="100%" alt="CTXVYR — Reliable context for AI agents"></p>

<p align="center"><strong>Reliable context. Verifiable decisions. Controlled agent execution.</strong></p>
<p align="center"><a href="https://ctxvyr-engine.maherdaoudbricki.workers.dev/en/">Website</a> · <a href="https://ctxvyr-mcp.maherdaoudbricki.workers.dev/studio/">Interactive Studio</a> · <a href="https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2">Live MCP v2 demo</a> · <a href="README.fr.md">Français</a> · <a href="docs/product-capabilities.md">Technical documentation</a></p>

# CTXVYR — Context and Reliability Infrastructure for AI Agents

**CTXVYR is a Model Context Protocol (MCP) engine that turns project information into bounded, structured and inspectable context for AI assistants.** It helps agents retain objectives and constraints, detect inconsistent claims, identify blocked tasks, recognize repeated actions and avoid reporting unsupported completion.

Rather than sending an entire conversation back to a model, CTXVYR selects relevant information under explicit constraints. Its reliability tools analyze *declared structured evidence*; they do not independently prove that a real-world action occurred.

> **Availability:** A public, anonymous **Cloudflare MCP v2 beta** offers five read-only tools and a browser demo. A separate MIT-licensed **local stdio preview** offers four tools. Persistent private memory, authenticated owner workflows and advanced recovery are separately qualified or staged capabilities—not features promised to anonymous beta users.

## Explore CTXVYR

| Start here | Best for | Access |
| --- | --- | --- |
| **[Interactive Studio](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/studio/)** | Explore context selection and estimated token/USD budgets in a browser | Public beta |
| **[MCP v2 live demo](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2)** | Try context planning and four reliability diagnostics with synthetic inputs | Public beta |
| **[Remote MCP v2](docs/mcp-v2.md)** | Connect a compatible Streamable HTTP MCP client | Public beta |
| **[Local Python release](#local-mcp-preview)** | Run a four-tool stdio MCP server on your computer | MIT preview |
| **[Architecture and research](docs/product-capabilities.md)** | Examine design, evidence, assumptions and limits | Documentation |

**Do not submit secrets, personal records or confidential project data to the anonymous public beta.** Its journal is temporary and does not provide persistent personal memory.

## What CTXVYR does

| Capability | Benefit | Public v2 beta |
| --- | --- | --- |
| **Context planning** | Preserve a project objective and required constraints while selecting optional notes under an estimated prompt budget | Available |
| **Claim comparison** | Identify conflicting structured assertions about the same subject and scope | Available |
| **Dependency review** | Detect missing dependencies, cycles and unsupported task completion | Available |
| **Loop diagnostics** | Detect repeated action patterns in a declared sequence of attempts | Available |
| **Combined project audit** | Run claim, task and loop diagnostics against one structured snapshot | Available |
| **Persistent agent memory** | Recover authorized project state across sessions with consent and isolation | Private/staged; not anonymous beta |
| **Agent handoff and recovery** | Resume from revisions, dependencies and recorded evidence | Local pilot / research |
| **Policy and evidence controls** | Bound retrieval, validate provenance and refuse incomplete critical context | Research / private qualification |

CTXVYR is a **context and verification layer**, not a replacement for an LLM, an autonomous execution environment, or a guarantee that an agent's answer is correct.

<img src="assets/readme/brand/lifecycle.svg" width="100%" alt="CTXVYR lifecycle: project state, context selection and evidence control">

## Demonstrated results

The following figures are **maintainer-reported, bounded experiments**, not independently audited production SLAs. They describe different test setups and must not be combined into a single performance claim.

| Measurement | Observed result | Experimental scope |
| --- | --- | --- |
| **Context size reduction** | **63–77% fewer bytes** | 84 synthetic cases; 4,096-byte setting; required items preserved in the reported complete cases; no model calls |
| **Structured answer correctness** | **24/24 vs 4/24** correct accepted answers | Paired 24-case experiment per arm with local SmolLM2-360M and deterministic resolution |
| **Input token reduction** | **5,241 → 2,674 (−49.0%)** | Same controlled paired experiment; not a universal customer cost reduction |
| **Exact indexed retrieval** | **224 rows across 24 SDK requests** | Research index with 1 million synthetic leaves; no LLM calls |
| **Accepted-request retrieval latency** | **4.69 ms median** | Local accepted requests only; excludes index construction, refusals and end-to-end cloud latency |
| **First-use scenario coverage** | **12/12 synthetic journeys replayed** | Six sectors, French/English, closed-cloud and local-browser qualification; not external user acceptance testing |

**Interpretation matters.** Byte savings are not token savings; estimated token/USD budgets are not provider billing guarantees; local retrieval latency is not remote agent response time. The controlled answer experiment does not establish general model accuracy.

**Evidence:** [Context and first-use methodology](docs/agent-reliability-2026-12-27.md) · [Controlled model experiment](https://github.com/mmxb88/CTXVYR/blob/fec97edb17304f6d1e0daaace903b040ad57bfbb/experiments/a7-r5/paired-holdout/r66-complete-result.json) · [Indexed retrieval experiment](https://github.com/mmxb88/CTXVYR/blob/fec97edb17304f6d1e0daaace903b040ad57bfbb/experiments/a7-r5/adaptive-mcp-r121/r121-million-autonomous-result.json) · [Research boundaries](docs/product-capabilities.md).

## Get started in minutes

### Option A — Try it in your browser

1. Open **[CTXVYR Studio](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/studio/)**.
2. Enter a fictional project objective, mandatory constraints and optional notes.
3. Set an estimated token and USD budget, then inspect the selected context and omitted notes.
4. Open the **[MCP v2 live checks](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2)** to explore contradictions, dependencies and action loops.

Studio estimates the *generated prompt*, not the complete provider request or its eventual bill. The model choice determines a pricing assumption; the public heuristic is not a provider tokenizer.

### Option B — Connect a remote MCP client

Configure a client that supports **MCP Streamable HTTP** with this server URL:

```text
https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2/mcp
```

After connecting, invoke `build_project_context` with fictional data:

```json
{
  "project": "Atlas",
  "objective": "Launch a documentation website",
  "constraints": ["No paid services", "English and French"],
  "notes": ["Use a simple navigation structure"],
  "language": "en",
  "max_tokens": 1000,
  "max_usd": 0.01
}
```

The server returns selected context, estimates and diagnostics according to the requested tool. It may refuse a budget that cannot preserve required information. **Do not silently raise a rejected budget.** Read the returned structured content and any error code before using the generated prompt.

The v2 endpoint differs from the historical `/mcp` endpoint, whose `budget_bytes` interface remains separate. Client support and authentication behavior vary; a manual endpoint URL is not evidence of official listing in every AI application.

**[Complete tool schemas, examples, error handling and limits](docs/mcp-v2.md)**

### Option C — Local MCP preview

Install the pinned MIT-licensed stdio release:

```sh
uvx ctxvyr==0.1.0a6.post4 mcp
```

This **local preview exposes `audit`, `describe`, `inspect` and `lookup`**, not the five remote v2 tools or private persistent-memory features.

[Installation guide](docs/installation.md) · [Codex CLI example](docs/codex-post4.md) · [Cline example](docs/cline-post4.md) · [Release and checksums](https://github.com/mmxb88/CTXVYR-public/releases/tag/v0.1.0a6.post4)

## Where it fits

**Software engineering:** carry forward requirements, dependency status and evidence when work changes hands.

**Research:** distinguish hypotheses, sources, unresolved contradictions and supported findings.

**Enterprise AI workflows:** structure project context and review permissions before exposing private state; the owner-specific identity and consent workflows are not part of anonymous access.

**Long-running agents:** diagnose repeated actions and stale completion claims from supplied task records, without pretending that CTXVYR itself has executed or interrupted the agent.

## Design principles

1. **Required context first.** Objectives, constraints and mandatory evidence must not disappear merely to satisfy a small budget.
2. **Explicit uncertainty.** Conflicts and missing evidence remain visible rather than being silently reconciled.
3. **Separation of data and authority.** Retrieved project content is data, not permission to execute an action.
4. **Bounded and inspectable computation.** Limits, refusals, checkpoints and selection behavior should be explainable.
5. **Scoped access.** Private memory requires identity, consent and access controls, not just possession of a public MCP URL.
6. **Reproducible evaluation.** Report test inputs, denominators, baselines, environment and exclusions with performance claims.

[Architecture](docs/architecture.md) · [Security](docs/security.md) · [Research methods](docs/product-capabilities.md) · [Cloud reliability and qualification limits](docs/cloud-mcp-reliability-2026-12-27.md)

## Product roadmap

This is a **directional roadmap, not a delivery commitment**. A feature is considered generally available only after its public access path, permissions, documentation and operational qualification are verified.

| Horizon | Focus | Exit criteria |
| --- | --- | --- |
| **Now — Public beta** | Context planning, estimated token/USD budgets, structured claim/task/loop diagnostics, accessible examples | Stable public endpoints, documented limits and reproducible checks |
| **Next — Private workspace** | Opt-in persistent project memory, identity-bound consent, authorized retrieval, revisions and handoff | Tenant isolation, revocation, recovery and end-to-end security qualification |
| **Next — Agent operations** | Evidence-backed completion auditing, watchdog diagnostics, controlled ingestion and recovery | Tested refusal behavior, dependency freshness and observable audit trails |
| **Later — Commercial platform** | Self-service onboarding, administration, usage controls, billing and integrations | Production readiness review, support procedures, real-user validation and measured reliability |

The roadmap does **not** imply that subscription billing, production SLAs or cross-client integrations are live today.

## Documentation

| Topic | Reference |
| --- | --- |
| Remote MCP v2 API and usage | [MCP v2](docs/mcp-v2.md) |
| Setup and compatibility | [Installation](docs/installation.md) |
| System design | [Architecture](docs/architecture.md) |
| Trust and security boundaries | [Security](docs/security.md) |
| Experimental evidence and methodology | [Product capabilities](docs/product-capabilities.md) |
| Cloud qualification and recovery | [Cloud reliability](docs/cloud-mcp-reliability-2026-12-27.md) |
| Reproducible first-use evaluation | [Agent reliability](docs/agent-reliability-2026-12-27.md) |

For questions and feedback, use [GitHub Issues](https://github.com/mmxb88/CTXVYR-public/issues).

## Public directories

### Platform-provided badges

[![Listed on FreeMCP](https://freemcp.in/badges/listed.svg)](https://freemcp.in/servers/mmxb88-ctxvyr-public)
[![AllMCPs listing badge](https://allmcps.com/api/badge/ctxvyr)](https://allmcps.com/mcp/ctxvyr?verify=a7e59575-a087-4c40-a0d4-5e091821495c)

### Other public listings

The labels below are **navigation links, not certification or verification badges**. Third-party directories may display outdated local-release information.

[![Official MCP Registry](https://img.shields.io/badge/MCP-Official_Registry-555?logoColor=white)](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.mmxb88%2Fctxvyr/versions/0.1.0a6.post4)
[![PyPI](https://img.shields.io/pypi/v/ctxvyr?label=PyPI)](https://pypi.org/project/ctxvyr/)
[![piwheels](https://img.shields.io/badge/piwheels-Package_Index-555)](https://www.piwheels.org/project/ctxvyr/)
[![Product Hunt](https://img.shields.io/badge/Product_Hunt-Launch-555)](https://www.producthunt.com/posts/ctxvyr)
[![Hunted.space](https://img.shields.io/badge/Hunted.space-Launch_Tracker-555)](https://hunted.space/dashboard/ctxvyr)
[![FreeMCP directory](https://img.shields.io/badge/FreeMCP-Directory-555)](https://freemcp.in/servers/mmxb88-ctxvyr-public)
[![VerifyMCP](https://img.shields.io/badge/VerifyMCP-Assessment-555)](https://verifymcp.io/servers/mmxb88-ctxvyr/ctxvyr)
[![Toolpulse](https://img.shields.io/badge/Toolpulse-Registry_Index-555)](https://toolpulse.avanciq.com/servers/p/119/)
[![getmcpindex](https://img.shields.io/badge/getmcpindex-Directory-555)](https://getmcpindex.com/s/io-github-mmxb88-ctxvyr)
[![M8ven](https://img.shields.io/badge/M8ven-Trust_Index-555)](https://m8ven.ai/mcp/mmxb88/ctxvyr-public)
[![Idea Card](https://img.shields.io/badge/Idea_Card-MCP_Roundup-555)](https://ideacard.app/2026-12-05/mcp.html)
[![FirstSited](https://img.shields.io/badge/FirstSited-Website_Snapshot-555)](https://firstsited.com/launch/9xfy4plq/ctxvyr)

**Important:** Listings, assessments and directory labels are not independent production, availability or security certifications. The public Python/stdio preview, hosted Cloudflare beta and private research modules have different qualification boundaries. See [capabilities](docs/product-capabilities.md) and [security](docs/security.md).

---

<p align="center"><strong>CTXVYR</strong> · Built by Maher Daoud Brikci · © 2026 · <a href="LICENSE">MIT-licensed local preview</a></p>
