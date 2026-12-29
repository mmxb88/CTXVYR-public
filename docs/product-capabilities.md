# CTXVYR — Product capability and research map

Reviewed December 7, 2026. Source references are pinned to the inspected revisions. This is a product-facing synthesis, not a new benchmark or an exhaustive line-by-line security audit.

| Capability | Mechanism | Product value | Source |
| --- | --- | --- | --- |
| Critical context retention | Deterministic, dependency-aware selection of goals and constraints; fail explicitly when critical context cannot fit or is unavailable | Avoid silent loss of essential instructions during context compression | [context.py](https://github.com/mmxb88/CTXVYR/blob/7083eff6340672480a0c7a308d2f7bba65e87b66/aco/context.py) |
| Versioned state and provenance | Transactional journal, exact snapshot, current versus historical entries, evidence dependencies | Resume from recorded state instead of reconstructing from chat | [journal.py](https://github.com/mmxb88/CTXVYR/blob/7083eff6340672480a0c7a308d2f7bba65e87b66/aco/journal.py) |
| Progress integrity | Dependency pins, evidence-required completion and invalidation on changed critical revisions | Detect tasks no longer supported rather than trusting a stale completion label | [progress.py](https://github.com/mmxb88/CTXVYR/blob/7083eff6340672480a0c7a308d2f7bba65e87b66/aco/progress.py) |
| Repetition diagnostics | Advisory diagnostics over immutable attempt receipts | Identify stagnation and repeated attempts; not automatic prevention | [anti_loop.py](https://github.com/mmxb88/CTXVYR/blob/7083eff6340672480a0c7a308d2f7bba65e87b66/aco/anti_loop.py) |
| Structured evidence and reasoning | Direct claim support, explicit rules, contradiction and quarantine diagnostics | Make unsupported or conflicting recorded claims visible; not natural-language truth determination | [claim_support.py](https://github.com/mmxb88/CTXVYR/blob/7083eff6340672480a0c7a308d2f7bba65e87b66/aco/claim_support.py), [logic.py](https://github.com/mmxb88/CTXVYR/blob/7083eff6340672480a0c7a308d2f7bba65e87b66/aco/logic.py), [claim_quarantine.py](https://github.com/mmxb88/CTXVYR/blob/7083eff6340672480a0c7a308d2f7bba65e87b66/aco/claim_quarantine.py) |
| Response abstention | Host-selected exact journal lookup; rejects wrong values, missing or duplicated keys, incorrect statuses and action authorization | Refuse unsupported structured outputs instead of silently repairing them | [abstention.py](https://github.com/mmxb88/CTXVYR/blob/fec97edb17304f6d1e0daaace903b040ad57bfbb/experiments/a7-r5/abstention.py) (separate a7 research) |
| Adaptive resource planning | Choose groups under context, total token and call budgets; refuse inadmissible plan | Bound complex multi-key model work | [planner.py](https://github.com/mmxb88/CTXVYR/blob/fec97edb17304f6d1e0daaace903b040ad57bfbb/experiments/a7-r5/adaptive-planner/planner.py) (prototype, not physical resource enforcement) |
| Large-scale authenticated retrieval | Segmented, pinned Merkle projection with separate audit and recovery | Investigate exact retrieval at scale with integrity checks | [R121 receipt](https://github.com/mmxb88/CTXVYR/blob/fec97edb17304f6d1e0daaace903b040ad57bfbb/experiments/a7-r5/adaptive-mcp-r121/r121-million-autonomous-result.json) (separate research) |

## Measured model experiment

[R66 source receipt](https://github.com/mmxb88/CTXVYR/blob/fec97edb17304f6d1e0daaace903b040ad57bfbb/experiments/a7-r5/paired-holdout/r66-complete-result.json): 24 frozen synthetic cases per arm (72 case-arm pairs) across shipping, support, finance and operations, SmolLM2-360M-Instruct-Q4_K_M, llama.cpp b6500, fixed seed and decoding configuration.

| Arm | Correct accepted | Incorrect accepted | Total input tokens |
| --- | ---: | ---: | ---: |
| Plain | 4/24 | 20/24 | 5,241 |
| Selected | 24/24 | 0/24 | 3,005 |
| Resolved | 24/24 | 0/24 | 2,674 |

Resolved used 49.0% fewer input tokens than plain. The arms differ in supplied context, including deterministic resolution; this is not general LLM accuracy, universal token savings, a cloud benchmark or billing savings. Synthetic cases, one small model, no independent certification. The result is a recorded research outcome, not a claimed capability of every released build.

## Retrieval-scale research

[R121 source receipt](https://github.com/mmxb88/CTXVYR/blob/fec97edb17304f6d1e0daaace903b040ad57bfbb/experiments/a7-r5/adaptive-mcp-r121/r121-million-autonomous-result.json): a separate segmented Merkle prototype on a frozen synthetic fixture with 1,000,000 leaves and 1,000,032 events, 32 segments. Official SDK 1.30.0, protocol 2025-06-18, 24 requests over four sessions, 224 exact rows, reported 4.688 ms median accepted-request latency. No model calls. Short local workload; excludes refused reads, construction, and long-term load; not cloud latency, generalized speed or full-file integrity guarantee. Independent audit and trusted pins are prerequisites. Checkpoint recovery was on a disposable copied fixture.

## Current product status (29 December 2026)

The historical research above is not the same as the deployed public V2 beta or the closed commercial qualification. The public V2 beta has five consultative tools and separate browser/SDK test evidence; the full six-module engine is still gated. A real owner-only GitHub/Stripe Test enrollment and signed checkout verification succeeded, with a zero-amount trial invoice; authenticated native MCP rights, private-memory linkage, real-client qualification and paid customer onboarding are not yet proven. See [the scoped, dated qualification report](cloud-qualification-2026-12-28.md) and [local native performance work](local-engine-performance-2026-12-29.md). No public full-engine release or real customer payment is claimed.

### Independent Watchdog — local candidate, 29 December 2026

The local private candidate separates repetition diagnostics from the unrelated handoff report size limit. A real SQLite fixture with 116 tasks and four repeated attempts returned advisory stagnation and repetition signals through the local MCP SDK; the prior implementation refused this project because its combined report was too large. Normal cases, authorization, critical-evidence refusals and snapshot integrity were preserved. This functionality is not yet deployed as the public full engine. / Le candidat privé local diagnostique les répétitions sur des projets de 116 tâches sans dépendre de la taille du rapport de passation, en conservant les contrôles de preuve et d'accès. Aucun déploiement public de ce lot.

### Native task context — estimated token and USD budgets (local candidate, 29 December 2026)

The private engine now optionally accepts model-specific estimated input token and USD ceilings on the canonical task context, retaining its existing byte safety cap and mandatory evidence/constraint closure. In two actual local MCP SDK qualification runs with fictional identities and SQLite quota accounting, an explicitly supplied rate of USD 2/million produced local estimates of 1,047 and 1,064 tokens (USD 0.002094 and 0.002128), respectively. Invalid requests and over-quota requests were refused without debit; ambiguous/failed dispatch retained its conservative estimate. Legacy reads and the separate D1 planner remained compatible. These are local estimates, not actual provider token counts, actual invoices, customer charges or a public deployment. / Le candidat privé applique désormais des plafonds en jetons et dollars estimés au contexte natif, tout en préservant la sécurité et la clôture des preuves. Aucun coût réel ni nouveau droit public n'est démontré.

### Actionable estimated-context refusal (local candidate, 29 December 2026)

When the authorized task's mandatory canonical context cannot fit the estimated token budget, the private candidate returns the locally measured minimum input tokens and USD, separately including the requested reserve, without returning partial context or granting authority. An actual local MCP SDK 1.29.0 run returned a minimum of 888 estimated input tokens / USD 0.001776 at a supplied rate of USD 2/million; 898 tokens including the specified reserve. Dispatched refusals retained their conservative quota reservation. 36 actual workspace refusal scenarios, 24 gateway/SQLite ledger checks, and the unchanged full local regression passed. This is not provider tokenization, an actual bill, or a deployed full product. / Le candidat privé indique le minimum estimé nécessaire sans divulguer de contexte partiel, ne restitue pas un quota déjà engagé et préserve les contrôles d’autorisation. Qualification locale uniquement.

### Larger project handoff and partial task pages (local candidate, 29 December 2026)

The private candidate validates the full original task/evidence graph, but no longer counts an undisclosed watchdog report against the commercial handoff size limit. A real local SQLite fixture containing 72 tasks now returns its full handoff; the prior combined report refused it. For larger projects the protected MCP handoff supports explicitly partial task pages. In a real local SDK 1.29.0 run, all 116 tasks were recovered in five uniquely ordered pages bound to the exact journal and task-projection hashes; stale or cross-tenant continuations were refused, including a separate local test where a future task changed the projection without changing the journal pin. No partial page is a full receipt or permission to execute. This is a locally qualified private candidate, not a public full-engine deployment. / Le candidat privé restitue 116 tâches en cinq pages MCP qualifiées localement, avec contrôle de la révision et du graphe intégral. Un changement de contexte oblige à recommencer ; aucune autorité n'est accordée.

### Compact recovery triage (local candidate, 29 December 2026)

The private candidate supports an explicit journal-only recovery summary for large projects. A real local MCP SDK 1.29.0 run summarized 116 tasks, including 39 dependency-blocked tasks, in 5,714 bytes and identified their shared prerequisite. It binds the full validated task projection and exact journal pin, exposes omitted rows, and returns a path to detailed task pages. It preserves the objective/constraint evidence closure but explicitly does not review source audits, completion declarations, claims or watchdog signals. It is not a full handoff receipt or execution authority. The ordinary full local regression remains unchanged. Qualification is local only; no public full-engine deployment or provider/customer qualification is implied. / Le candidat privé fournit un aperçu compact de 116 tâches, dont 39 bloquées, avec les prérequis et les omissions explicites. Ce résumé ne remplace ni audit ni reçu complet et ne donne aucun droit d'exécution. Qualification locale uniquement.

### Actionable context sizing (local candidate, 29 December 2026)

The private full-engine candidate can return a numeric mandatory-context byte sizing refusal instead of an opaque error, without exposing or truncating critical evidence. An actual local MCP SDK run measured an exact 1,742-byte minimum, refused 1,741 bytes, and selected the full mandatory closure at exactly 1,742. A separate deep dependency fixture needed 29,661 bytes and correctly refused the 16,384-byte safety ceiling without suggesting an impossible retry. Estimated token/USD ceilings remain distinct; this is not actual provider billing or permission to act. The healthy full local regression remains unchanged. These are private local qualification results, not public deployment or commercial activation. / Le candidat privé indique le minimum d’octets requis et refuse un contexte critique impossible à faire tenir sans tronquer les preuves. Les plafonds estimés de jetons et de dollars demeurent distincts. Qualification locale uniquement.

## Historical release boundaries (7 December 2026)

The public local alpha and separate R192 preview are available. Advanced adaptive planning, abstention, Merkle scale and recovery are research tracks, not automatically packaged in the PyPI alpha or hosted connector. Remote MCP implements five read-only tools with scoped staging security; actual OAuth provider, stable public HTTPS and assistant connections remain pending. See [Cloud qualification](cloud-qualification.md), [local developer documentation](installation.md) and [research repository](https://github.com/mmxb88/CTXVYR).

No new tests were run for this synthesis. The source trees of both repositories were enumerated; selected core implementation, experiment receipts and release documents were inspected, not every file or binary archive.
