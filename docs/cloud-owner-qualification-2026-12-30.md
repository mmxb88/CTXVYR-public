# Owner-only authenticated MCP qualification — 2026-12-30 UTC

## Initial observed results (historical first stage)
The private Cloudflare qualification reused a previously registered workspace and a Stripe **Test** trial. Real GitHub sign-in, membership verification and OAuth token exchange completed. The client negotiated the supported MCP 2025-11-25 protocol; the newer unsupported version was refused. Initial tool calls returned HTTP 403/400. A bounded normalization of client metadata corrected compatibility while keeping the OAuth identity, membership, tool input validation, quota and access checks separate. Metadata never confers execution or access authority.

| Actual client | list_workspaces | get_usage_budget |
|---|---|---|
| Native ChatGPT | Successful, existing workspace returned | Successful, own-account usage and limits |
| ChatGPT agent interface | Successful, same workspace returned | Successful, own-account usage and limits |

Four actual successful calls in an owner-only test. The usage counter advanced from zero to two on the two workspace listings; the two usage-budget reads did not debit it. Estimated prompt-input cost remained zero for these specific requests; this is not a provider invoice or a general cost guarantee. Ten schemas were discovered; the remaining eight had not yet been demonstrated at this initial stage. Local regression of the correction passed 479 assertions in two identical runs; those local checks used test fixtures, not live customer accounts.

The 15-minute test was closed, all 19 isolated services were restored to their closed configurations, temporary diagnostic logging was disabled and the test connection was removed. No real payment, public entitlement, public product deployment or customer data access was granted. This is a maintainer qualification, not independent certification.

## Follow-up qualification — all ten read-only tools
Across subsequent authenticated native ChatGPT windows, all ten discovered read-only tools returned successful real results on the retained fictional workspace: `list_workspaces`, `get_usage_budget`, `describe_workspace`, `review_workspace`, `agent_memory`, `agent_handoff`, `agent_watchdog`, `evidence_claim_verification`, `context_optimizer`, and `completion_auditor`.

A persistent test-only request ceiling was reached, distinct from the monthly product budget. The actual Cloudflare durable ledger confirmed 80 historical requests, including protocol traffic. An explicitly authorized, signed, one-time continuation allowed 20 additional physical requests within the existing byte ceiling without deleting history or changing monthly product limits. Independent closed-cloud signature and counter checks preceded the live test. Eight additional physical requests were actually consumed, all returned; the ledger recorded two additional logical tool reads, while querying its budget did not debit it. The final native ChatGPT results were:

| Tool | Actual result | Boundary |
|---|---|---|
| `get_usage_budget` | Returned own-account usage before the two reads | Estimated costs, not provider bills |
| `context_optimizer` | Selected 1,705 bytes within a 4,096-byte requested budget; reported the task pending | No action authority or model invocation |
| `completion_auditor` | `NOT_CONFIRMED`, reason `head_proof_unavailable` | Fictitious revision not accepted; positive completion not established |

All three calls returned successfully, with no HTTP 429 or authentication refusal in this final window. All 20 private qualification services were restored to closed versions; temporary ChatGPT access was disconnected and the GitHub identity grant was absent afterward. The signed continuation was one-time and is not a production quota policy. No payments, customer data or public entitlement were involved. Local integrated fixture regression (622 checks) and the separate closed-cloud signature checks are methodological evidence, not additional real customer calls.

## Limits
Public anonymous V2 remains a separate five-tool beta. The ten read-only tools were exercised in a narrow authenticated owner-only scope, not all 24 commercial engine tools. Authenticated multi-user onboarding, persistent-memory writes, positive source-backed completion verification, commercial entitlement revocation and actual authenticated full-engine Claude/Gemini qualification are not established by these tests. No commercial readiness or public full-engine access is claimed.

## FR — périmètre
Le 30 décembre UTC, les dix outils de lecture découverts du moteur privé ont répondu avec succès au cumul des fenêtres propriétaires réelles. Le premier essai avait couvert deux outils sur deux interfaces ; les fenêtres natives suivantes ont complété les lectures. Le plafond réservé aux essais a été atteint à 80 requêtes physiques, puis une continuation signée ponctuelle de 20 requêtes a été autorisée. Les huit requêtes physiques supplémentaires ont toutes répondu et deux lectures logiques ont été comptabilisées, sans remise à zéro des quotas. Le dernier essai natif ChatGPT a réussi les trois appels : budget, optimiseur (1 705 / 4 096 octets) et auditeur (`NOT_CONFIRMED`, révision fictive non étayée). Les vingt services et accès temporaires ont été fermés, sans paiement réel. La bêta publique de cinq outils reste distincte. Écritures, audit positif avec source authentifiée, révocation commerciale, isolation multi-utilisateurs réelle et qualification complète Claude/Gemini restent à démontrer.
