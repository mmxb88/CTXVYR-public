# Owner-only authenticated MCP qualification — 2026-12-30 UTC

## Observed results
The private Cloudflare qualification reused a previously registered workspace and a Stripe **Test** trial. Real GitHub sign-in, membership verification and OAuth token exchange completed. The client negotiated the supported MCP 2025-11-25 protocol; the newer unsupported version was refused. Initial tool calls returned HTTP 403/400. A bounded normalization of client metadata corrected compatibility while keeping the OAuth identity, membership, tool input validation, quota and access checks separate. Metadata never confers execution or access authority.

| Actual client | list_workspaces | get_usage_budget |
|---|---|---|
| Native ChatGPT | Successful, existing workspace returned | Successful, own-account usage and limits |
| ChatGPT agent interface | Successful, same workspace returned | Successful, own-account usage and limits |

Four actual successful calls in an owner-only test. The usage counter advanced from zero to two on the two workspace listings; the two usage-budget reads did not debit it. Estimated prompt-input cost remained zero for these specific requests; this is not a provider invoice or a general cost guarantee. Ten schemas were discovered; eight other tools have not been demonstrated in this real test. Local regression of the correction passed 479 assertions in two identical runs; those local checks used test fixtures, not live customer accounts.

The 15-minute test was closed, all 19 isolated services were restored to their closed configurations, temporary diagnostic logging was disabled and the test connection was removed. No real payment, public entitlement, public product deployment or customer data access was granted. This is a maintainer qualification, not independent certification.

## Limits
Public anonymous V2 remains a separate five-tool beta. Authenticated multi-user onboarding, persistent private memory, write access, commercial entitlement revocation, remaining tools, and actual authenticated Claude/Gemini qualification are not established by this test.

## FR — périmètre
Le 30 décembre UTC, deux outils de lecture du moteur privé ont répondu dans ChatGPT natif et une seconde interface agent ChatGPT (quatre appels réels). Le même espace a été retrouvé, le compteur d’usage personnel cohérent, sans paiement réel. Dix schémas découverts, huit autres outils non qualifiés dans cet essai. Les 479 assertions locales sont distinctes de l’essai réellement authentifié. Après fermeture du pilote et retrait des accès de test, la bêta publique reste séparée et aucune disponibilité commerciale générale n’est annoncée.
