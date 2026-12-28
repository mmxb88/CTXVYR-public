<p align="center"><img src="assets/readme/brand/hero.svg" width="100%" alt="CTXVYR — Give AI a reliable project state"></p>

<p align="center"><a href="https://ctxvyr-engine.maherdaoudbricki.workers.dev/en/">Website</a> · <a href="https://ctxvyr-mcp.maherdaoudbricki.workers.dev/studio">Try the context builder</a> · <a href="README.fr.md">Français</a> · <a href="docs/product-capabilities.md">Research &amp; architecture</a> · <a href="docs/installation.md">Developers</a></p>

# CTXVYR — Agent Reliability Platform

**[Five MCP v2 tools](docs/mcp-v2.md)** — Plan a prompt, compare structured claims, review dependencies, detect repeated actions or run one combined audit. [Test on Cloudflare](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2?v=6).

**[MCP v2 public beta](docs/mcp-v2.md)** — The server applies estimated token and USD targets to the generated prompt. [Run live Cloudflare checks](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2).

**[Plan a budget in Studio](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/studio/?v=4)** — Set token and USD limits per request. Studio estimates the full prompt including instructions and drops optional notes as needed. Model rates and monthly volume simulate API input cost. The local heuristic is shared across models and cannot guarantee billing limits. Output, tools, subscriptions and history are excluded. The MCP server retains its `budget_bytes` parameter.

AI assistants can reason over a conversation. **CTXVYR gives them a structured project state to reason from.** It is designed to preserve critical instructions across sessions, reduce redundant context, identify unsupported claims and help agents resume work without silently treating unfinished tasks as completed.


## Try CTXVYR without an account

[Run the public example](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/) · [Privacy](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/privacy) · [Python source](cloud/native/)

Add **CTXVYR** as a remote HTTP MCP server without authentication in a compatible client. Send non-sensitive data only.

`https://ctxvyr-mcp.maherdaoudbricki.workers.dev/mcp`

Use `build_project_context` to fit project objectives, constraints and optional notes within a byte budget. The journal is temporary. This public beta has no access to owner records. Manual installation does not imply a directory listing.

## Six modules under development

- **Agent Memory** — Persistent project goals, constraints, decisions and evidence.
- **Agent Handoff** — Resume work from recorded revisions and dependencies.
- **Completion Auditor** — Distinguishes confirmed, failed, obsolete and unconfirmed work.
- **Agent Watchdog** — Diagnoses repetition and stagnation from recorded attempts; no automatic interruption.
- **Context Optimizer** — Selects context within a budget; a private candidate refuses delivery if required evidence is missing.
- **Evidence & Claim Verification** — Checks structured claims against evidence; abstains when evidence is insufficient.

The advanced modules are distinct from the four-tool local release. Closed qualification is not public availability.

## Latest qualification — December 27, 2026

12 fictional-data first-use journeys in French and English, across six sectors, executed in a closed cloud; 36 result fingerprints matched and six expected refusals. All 12 journeys were also replayed in a local browser. In a separate 84-case experiment, at 4,096 bytes, the engine retained required items with 63–77% fewer bytes than the reference context. A private adapter admitted 38 cases and refused 46 incomplete or over-constrained cases without delivering incomplete context. These are not measured customer token or cost savings, or production qualification.

[Methods and limitations / Méthode et limites](docs/agent-reliability-2026-12-27.md)

[Cloud MCP reliability update — verified owner-only recovery, private memory and limits](docs/cloud-mcp-reliability-2026-12-27.md)


## GitHub pull request handoff pilot

When a colleague resumes a PR after a new commit, CTXVYR Handoff shows the previous revision and the CI evidence available now. This free local MCP preview uses a shared journal on one machine. We are recruiting three teams to measure handoff time and decision accuracy. [Try the team pilot](https://github.com/mmxb88/CTXVYR-MCP-Local/blob/main/handoff/PILOT.md).

## Why CTXVYR

| Problem | CTXVYR approach |
| --- | --- |
| Critical instructions disappear as context grows | Preserve goals, constraints and required evidence; refuse a budget that cannot contain them. |
| Repeated history consumes context | Select relevant project knowledge deterministically under explicit limits. |
| The assistant confuses assumptions with facts | Track provenance, revisions, expiration and structured contradictions. |
| A task is marked complete without proof | Require evidence and dependency revisions in structured task records; flag stale completion. |
| The model repeats failed work | Diagnose recurring attempts and stagnation from recorded receipts. |

<img src="assets/readme/brand/lifecycle.svg" width="100%" alt="The context intelligence layer: project state, context selection, evidence control">

## Beyond memory

CTXVYR's research direction combines **context optimization, cognitive integrity and controlled retrieval**. Its separate structured-answer validator compares model outputs with exact journal values and rejects wrong, missing or duplicated values, rather than silently repairing them. Its adaptive planner explores bounded multi-key requests; authenticated segmented retrieval explores verifiable knowledge access at scale.

## Research outcomes that matter

|  | Plain context | Resolved context |
| --- | ---: | ---: |
| Correct accepted answers | 4/24 | **24/24** |
| Incorrect accepted answers | 20/24 | **0/24** |
| Input tokens | 5,241 | **2,674 (−49.0%)** |

[R66 controlled experiment](https://github.com/mmxb88/CTXVYR/blob/fec97edb17304f6d1e0daaace903b040ad57bfbb/experiments/a7-r5/paired-holdout/r66-complete-result.json) — 24 synthetic cases per arm, one real local SmolLM2-360M model, across four domains. Resolved context includes deterministic resolution. These are observed outcomes for this experiment, not guaranteed accuracy, savings or a released Cloud benchmark.

Separate [authenticated retrieval research](https://github.com/mmxb88/CTXVYR/blob/fec97edb17304f6d1e0daaace903b040ad57bfbb/experiments/a7-r5/adaptive-mcp-r121/r121-million-autonomous-result.json) exercised **1 million synthetic indexed leaves**, returning 224 exact rows in 24 official SDK requests, with a reported median of **4.69 ms** for accepted local requests. No model calls; excludes index construction and refused requests. Not end-to-end assistant or cloud latency.

[Methods, source code and limitations](docs/product-capabilities.md)

## One context layer for AI workflows

- **Research:** keep hypotheses distinct from supported facts and preserve evidence.
- **Engineering:** maintain constraints, dependencies and verified project progress across sessions.
- **AI agents:** retrieve only authorized project context and keep data distinct from action authority.

The model-independent Cloud MCP research candidate extends project-scoped retrieval with structured context building, progress and loop diagnosis, resumable project state, answer verification, resource planning and nonpersistent ingestion proposals requiring separate approval. The [pinned R37 qualification kit](https://github.com/mmxb88/CTXVYR-public/blob/aceccc4236247d43d6d73f4b7f20c4c49bb8a240/experimental/remote-mcp-r37/README.md) targets twelve MCP tools with account isolation; this kit was qualified locally on synthetic data; separate newer closed cloud experiments are not a public service. Target ecosystems: ChatGPT, Claude, Gemini, Qwen, DeepSeek, Kimi, GLM and ERNIE.

**Availability:** the [free local MIT package](#install-the-local-mcp-release) runs over stdio. The [Codex CLI](docs/codex-post4.md) and [Cline](docs/cline-post4.md) guides cover the setups actually tested. A hosted connector and the advanced research prototypes are not part of this release.

### Install the local MCP release

**Version `0.1.0a6.post4`** is an MIT-licensed preview for local MCP over stdio, with four tools (`audit`, `describe`, `inspect`, `lookup`). Try it with the bundled fictional data; no account or session file is needed for this preview.

```sh
uvx ctxvyr==0.1.0a6.post4 mcp
```

[Codex CLI local setup (Debian WSL2, four tools tested)](docs/codex-post4.md)

**Choose your setup:** [Windows/Linux installation kit](https://github.com/mmxb88/CTXVYR-public/releases/tag/kit-local-post4-r125) · [Apple Silicon: tested wheel](docs/installation.md#macos-apple-silicon) · [Cline: Windows + Debian WSL2](docs/cline-post4.md). The Windows/Linux kit was not tested on macOS.

Use this command from a local MCP client that supports stdio. See the [GitHub release and SHA-256](https://github.com/mmxb88/CTXVYR-public/releases/tag/v0.1.0a6.post4). The [official registry record](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.mmxb88%2Fctxvyr/versions/0.1.0a6.post4). [Volunteer testing and feedback](https://github.com/mmxb88/CTXVYR-public/issues/1). [Two short demos](docs/demo-post4.md). No hosted MCP endpoint is included.

[Architecture](docs/architecture.md) · [Security](docs/security.md) · [Research and product capabilities](docs/product-capabilities.md) · [Python package](https://pypi.org/project/ctxvyr/0.1.0a6.post4/) · [Developer guide](docs/installation.md)

---

CTXVYR · Created by **Maher Daoud Brikci** · © 2026 · [MIT](LICENSE)

## Public discovery and listing status (December 28, 2026)

CTXVYR is discoverable through the [official MCP registry](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.mmxb88%2Fctxvyr/versions/0.1.0a6.post4), [PyPI](https://pypi.org/project/ctxvyr/), [Product Hunt](https://www.producthunt.com/posts/ctxvyr), and independent directories. **These entries primarily index the local Python/stdio release or a historical launch snapshot; they do not certify the hosted Cloudflare beta or the private research modules.** Some directories refresh infrequently.

| Public reference | What it represents |
| --- | --- |
| [getmcpindex](https://getmcpindex.com/s/io-github-mmxb88-ctxvyr) | MCP registry mirror; local four-tool metadata |
| [FreeMCP](https://freemcp.in/servers/mmxb88-ctxvyr-public) | Historical local release, documentation and evidence links |
| [M8ven Trust Index](https://m8ven.ai/mcp/mmxb88/ctxvyr-public) | Third-party code snapshot and provisional trust grade; not a certification |
| [VerifyMCP](https://verifymcp.io/servers/mmxb88-ctxvyr/ctxvyr) | Automated checks with incomplete coverage; not a security endorsement |
| [Toolpulse](https://toolpulse.avanciq.com/s/io-github-mmxb88-ctxvyr-f1c4d3/) | Public registry metadata monitoring; not a live test of the Cloudflare service |
| [Hunted.space](https://hunted.space/dashboard/ctxvyr) | Historical Product Hunt launch analytics |
| [piwheels](https://www.piwheels.org/project/ctxvyr/) | Python package index mirror |
| [Idea Card](https://ideacard.app/2026-12-05/mcp.html) | Dated MCP registry roundup |
| [FirstSited](https://firstsited.com/launch/9xfy4plq/ctxvyr) | Dated website snapshot, not a current security audit |

**Which CTXVYR should I use?** For the hosted, account-free *public beta*, start with the [Cloudflare example and MCP endpoint](#try-ctxvyr-without-an-account) and share no sensitive information. For a local, MIT-licensed four-tool MCP preview, use the [pinned PyPI installation](#install-the-local-mcp-release). For advanced agent memory, handoff, watchdog and evidence controls, consult [capabilities and qualification boundaries](docs/product-capabilities.md); internal test results are not promises of public production access.

**For directory maintainers:** Please distinguish the local stdio package (`ctxvyr==0.1.0a6.post4`) from the remote Cloudflare public beta and avoid inferring authentication, availability, security certification or tool parity from either listing. Verify current endpoint behavior and published evidence before updating your metadata.

## Independent directory references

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

## Related products by the same author

Independent products by Maher Daoud-Brikci. Each product has its own availability, licensing and qualification boundaries; no integration or shared production assurance is implied.

- [QryptPath](https://mmxb88.github.io/QryptPath/) — Cryptographic inventory review and post-quantum migration planning; local evaluation pilot.
- [AEVRIX](https://aevrix-vq0b.onrender.com/) — Typed computational language and execution platform for AI agents; public local MCP distribution, proprietary engine development.
- [Bastion Agent Defense](https://mmxb88.github.io/Bastion-Agent-Defense/) — Experimental defensive endpoint observation and controls against automated abuse; alpha preview.
- [AxiomFlux](https://axiomflux-demo.cladgiant2.chatgpt.site/en/) — Experimental swap-quote simulation; no wallet required for the public demo.


## Development qualification update — December 16, 2026

**Release boundary:** The installable local stdio preview above remains separate from the unreleased CTXVYR research and service qualification work. **Production deployment is not approved.** The following results are internal laboratory reports, not independently audited product claims or features of the published package.

In the C25 local evaluation, two extractive models answered 24 fictional-log questions per language. Fully correct responses: DistilBERT **7/24 French, 24/24 English**; CamemBERT **10/24 French, 18/24 English**. Each model produced valid JSON for **48/48** responses and recognized **8/8** absence cases across the two languages. French answer completeness remains insufficient; format compliance does not imply factual correctness. No hosted service, production authorization, or real customer payment is established by these tests.

**Subsequent internal work (C26–C31.1):** The C26 French neural target was not achieved. Later testing identified a query-recognition bottleneck. A separate, unreleased structured-query prototype reached **24/24 correct decisions in French and 24/24 in English** on an independent frozen laboratory set (C29); free-form language remains unqualified. Two private clean installations and Keycloak identity/authorization checks were reported in C30, but no independent human operator, remote MCP service, or production deployment was qualified. C31.1's identity-provider outage test stopped before Keycloak was ready, so outage/restart and in-flight recovery remain unverified. These prototype results are **not features of the published post4 package**. No private source, evidence bundle, or test kit is offered for download.

- [FreeMCP](https://freemcp.in/servers/mmxb88-ctxvyr-public) — historical local preview / préversion locale historique.
