# CTXVYR · Private project memory

**FR** — Service interne en qualification. La mémoire par compte reste désactivée sur le MCP public. Chaque opération utilise un identifiant d’entreprise et un identifiant d’utilisateur fournis par une passerelle de confiance. Le service ne valide pas de jeton OAuth lui-même. Ne lui transmettez jamais une identité déclarée dans les arguments MCP.

**EN** — Internal staging service. Anonymous Studio and MCP requests cannot access this database. The public server has no binding to this service. Keep the workers.dev endpoint and previews disabled. The default handler returns 404.

## Trust boundary

Use a private service binding to the named ProjectMemory entrypoint only from an authenticated gateway. Authorize every operation and check revocation, current membership and entitlement before invoking execute(session, op, arg). The caller owns authentication. The session is a trusted internal assertion, never an MCP argument or a bearer token. Derive tenant and principal from stable opaque server identifiers, expiresAt in epoch milliseconds and memoryEnabled from current policy. Never bind this service to an anonymous caller.

## Operations

Each slot is scoped to one tenant and principal. ASCII letters, digits, underscore and hyphen, 1–96 characters. A provisional cap of 25 slots per identity and 16 KiB of UTF-8 JSON per project applies. Stored content includes project, objective, constraints and notes. Budgets and generated prompts are computed on demand.

| Operation | Arguments |
| --- | --- |
| list | Empty object, metadata only |
| create | slot, data |
| read | slot |
| update | slot, revision, data |
| plan | slot, revision, budget using [MCP v2](../../docs/mcp-v2.md) local mode |
| remove | slot, revision |

Create and update return a new opaque revision. Concurrent writes compare the previous revision in the SQL statement. Reload after conflict. Plan reads a snapshot and identifies its revision. The planner receives only project content and budget through an internal binding. No model provider call is enabled on this path. Removal deletes the active row. Database recovery copies may persist under platform retention.

## Reproduce

Bind MEMORY to a dedicated D1 database after applying schema.sql, PLANNER to the CTXVYR public Worker, and use worker.mjs as the entry module. Keep deployments private. Run `node cloud/memory/memory.test.mjs` with Node 24 and Python 3. The integration test uses SQLite in memory, the actual public Worker code and the Python core with local binding substitutes.

On 2026-12-27 synthetic D1 queries tested tenant and principal filters, revision conflicts and deletion. The synthetic table returned to zero rows. The deployed RPC chain still needs a trusted authenticated gateway and end-to-end multi-account verification. No production customer data should be stored during qualification.

## Private gateway qualification · 2026-12-27

La passerelle privée contrôle les droits par compte et par organisation à chaque requête. Les six outils project_list, project_read, project_plan, project_create, project_update et project_remove restent absents du MCP public. Aucun compte réel n’a été activé. La connexion OAuth du pilote propriétaire est inchangée.

The gateway is a private resource server. No OAuth login, consent UI, token issuer or refresh flow is provided here. Its internal audience is not an installation URL. Do not forward third-party OAuth tokens. Never issue grants by editing user-supplied MCP arguments.

- Keep workers.dev, preview URLs and public routes disabled. Bind PROJECTS to the ProjectMemory named entrypoint. Use a separate D1 AUTH database provisioned with access.sql. MEMORY_RESOURCE must match the internal request URL and grant audience exactly.
- The future trusted issuer must validate client, identity, membership, entitlement and consent. Issue random opaque credentials with at least 256 bits of entropy, encode as unpadded base64url, and store only the lowercase SHA-256 hex digest. Timestamps are Unix milliseconds. Lifetime is at most one hour. Rotate membership generation on reauthorization to prevent stale access. Keep grants and bearer credentials out of logs.
- Each request resolves live membership and grant status. Read allows listing, reading and planning. Write allows create and revision-checked replacement. Delete is separate. Revocation blocks subsequent requests. An operation already authorized can finish. Client-side confirmation is still needed for destructive actions.
- Run `node cloud/memory/gateway.test.mjs` and `node cloud/memory/memory.test.mjs`. Tests use synthetic credentials in ephemeral SQLite, local service bindings and the real Python planner. Synthetic D1 queries separately validated audience, expiry, revocation and cleanup. Deployed service binding configuration was verified. Live end-to-end login with separate accounts remains pending.

## Confirmation des changements · 27 décembre 2026

La passerelle privée exige désormais un accord ponctuel pour créer, modifier ou supprimer un projet. La lecture et la planification conservent leurs permissions distinctes. La table memory_confirmation est ajoutée par access.sql dans AUTH. Aucun outil MCP ni point HTTP ne délivre cet accord. Le parcours de consentement humain et la connexion OAuth restent à raccorder. Les écritures restent donc fermées aux utilisateurs.

### Internal integration

Only the independently authenticated host may call approve after showing the exact proposed operation and receiving a fresh human decision. Derive digest, tenant, principal, resource, generation and client_id from the trusted session and grant. Never populate this identity from agent data. Approval stores a fingerprint rather than project text. It expires within five minutes or earlier at the membership or grant deadline. Repeated approval of the same operation replaces its deadline without stacking permissions.

The gateway consumes a matching approval with one conditional DELETE RETURNING that checks current grant and membership. A mismatched operation leaves the approved operation untouched. Consumption occurs before dispatch. A conflict, disconnect or storage failure can spend the approval. Read back the current revision and obtain new consent before any retry. Authorization and the eventual project write occur in separate databases. Revocation after authorization does not guarantee cancellation of in-flight work.

Test with Node 24 and Python 3 using gateway.test.mjs, gateway-delayed-body.test.mjs and memory.test.mjs. Tests use ephemeral synthetic approvals. D1 SQL checks separately verified mismatch, single consumption, expiration and revocation. The private Worker has no public route for human approval.

## Écran de consentement privé / Private consent screen

Le formulaire bilingue affiche le compte, le client, l’organisation, l’emplacement et, selon le cas, la révision et le contenu proposé. Seule une décision explicite crée un accord. La modification reste une opération distincte. Un nouveau formulaire pour la même opération invalide le précédent et son accord éventuel. Le rechargement est donc à éviter après confirmation.

Private staging only. The Cloudflare main module is private-entry.mjs. The default export remains the MCP gateway. Only a trusted interactive host should bind the ConsentReview named entrypoint. It returns 404 while CONSENT_HOST_ORIGIN is unset. No public login, authorization server or account enrollment is included.

1. Apply access.sql to AUTH. Keep the memory database separate. Configure an exact HTTPS origin only after authenticating the host. Do not expose the entrypoint to agents.
2. For both GET and POST on /memory/confirm the host must independently verify the current human session, membership, entitlements and client grant. Retrieve the immutable operation from trusted server state. Never accept identity, session, origin or operation data from form fields.
3. Call renderOrDecide(request, context) through the private binding with the original browser request. Context contains identity (digest, resource, tenant, principal, generation, client_id), session (server-side random session identifier), expiresAt (epoch milliseconds), op, args and language (fr or en). Same-origin navigation and form submission are required. Preserve the response security headers.
4. A new challenge replaces the previous one. The browser sends only a nonce and a decision. The D1 trigger creates an approval only on a valid initial allow. A denied or stale decision cannot be replayed. Approval expires within five minutes of opening or sooner at session, grant or membership expiry. Revoke the linked grant on logout. Never retry a mutation blindly.

Run node cloud/memory/review.test.mjs with Node 24 and Python 3. The test uses synthetic sessions, HTML responses and SQLite. The D1 test exercised issuance, approval, replay, reopening, rejection and cleanup. An authenticated browser session and real provider account flow still need qualification.

## OAuth read bridge · 2026-12-27

Le composant privé OAuthMemoryRead traite uniquement project_list, project_read et project_plan. La liaison avec le fournisseur réel reste désactivée. Les deux identités de test sont fictives. La présence du droit de lecture du pilote ne suffit pas pour accéder aux projets. Un accord de lecture distinct doit être enregistré pour cette session et cette organisation.

### Trust boundary

The relay in oauth-read.mjs is an adapter for an already authenticated provider apiHandler. It does not authenticate browser requests, mint access tokens or register clients. Only the verified host may provide ctx.auth, ctx.props, the trusted release window, sessionAllowed and eligible callbacks and the private service binding. Never reconstruct these fields from tool arguments. Preserve all existing provider policy checks, including the pilot owner restriction. Only call the relay on the dedicated memory request path after selecting the correct resource. Do not consume the same request stream twice.

The host must enforce the external API audience, client consent, release limits, entitlement, logout and session revocation. The relay forwards the body and selected MCP headers. No upstream authorization header or cookie is forwarded. The separate private entrypoint requires an exact HTTPS issuer configured as MEMORY_OAUTH_ISSUER and its /mcp/ audience. Without that setting the entrypoint returns 404. The default bearer gateway remains separate.

### Consent and access

Apply access.sql in AUTH. memory_oauth_read connects a verified issuer, audience, client, subject, session and release window to one membership generation. A trusted interactive host must obtain independent memory read consent before enrollment. Use a new unique consent ID and a deadline within one hour, bounded by session validity. Revoke the row on logout or withdrawal. There is no anonymous enrollment route. The operation confirmation screen for changes does not grant read consent.

The bridge checks permissions again after reading the request and after tool execution. A changed membership or revoked session suppresses delivery. This does not cancel work already in progress. Writes are excluded, even when the same principal has an independent write grant.

Run node cloud/memory/oauth-read.test.mjs with Node 24 and Python 3. Local tests include two synthetic accounts, real local Python planning, cross-account revision rejection, denied write tools, release checks, session loss and revocation during execution. Separate synthetic D1 queries checked access flags, wrong session, expiration, revocation and cleanup. Live provider login and host integration are still pending.

## Consentement de lecture / Read consent

Le composant privé ReadConsent associe une identité déjà approuvée à un espace. Par défaut, il exige un compte déjà associé. Le formulaire en français et en anglais nomme le client, le compte, l’organisation et les échéances. Un refus retire le droit de lecture de cette session pour ce client. Les modifications nécessitent une autorisation distincte.

### Integration contract

Apply access.sql to AUTH. Provision memory_identity only after independent verification of issuer, subject, organization, principal and membership generation. Each issuer and subject resolves to a single prelinked workspace. No automatic signup or account discovery. Delete a mapping to revoke its grants and discard pending requests. Never reassign a principal to another person.

Use the named ReadConsent binding behind the trusted interactive host on /memory/read. On both GET and POST verify the live login, current entitlement, client, scope and release window. Derive issuer, subject, audience, session, client, window and until from the validated session. Include a separate browserSession (opaque random server session identifier, at least 32 characters) and language en or fr. Pass these as the second argument of renderOrDecide(request, context). Do not accept that context from browser parameters. The response uses same-origin form submission. Preserve security headers.

The response deadline is at most five minutes. Read access ends within one hour of opening and is bounded by membership and session deadlines. Reopening replaces the pending challenge. Logout must also invalidate pending challenges and revoke grants at the host. The browser form does not issue OAuth tokens or grant write access.

Tests on 2026-12-27 used synthetic accounts in oauth-read.test.mjs through the form, relay, gateway and Python planner. Separate D1 checks exercised approval, replay, denial and cleanup. No production identity was enrolled. The private deployment has no configured host origin or issuer and requires real provider integration before use.

## Espace personnel et déconnexion / Personal workspace and logout

Le premier accord peut créer un espace personnel vide uniquement si le serveur d’identité a confirmé le droit de création. Le refus ne crée aucun espace. Une nouvelle session retrouve le même espace après consentement. Une association existante désactivée ou expirée empêche la création d’un espace de remplacement. La déconnexion retire les droits de lecture de cette session sans supprimer les projets.

Private qualification only. Apply access.sql before using ReadConsent. Keep PERSONAL_ENROLLMENT unset unless the trusted host verifies the identity and explicit personal entitlement for every request. The host must pass allowPersonal=true and the same server-derived entitledUntil in epoch milliseconds on both requests. Browser and MCP fields must never determine entitlement. With PERSONAL_ENROLLMENT=enabled a previously unlinked subject may consent to one empty workspace. A D1 trigger creates the membership, identity and read-only grant atomically on approval. Concurrent challenges for this identity are removed. Membership renewal is separate.

After invalidating the upstream session, the host must call ReadConsent.logout with verified issuer, subject and session. This operation is idempotent. It revokes linked OAuth reads and cancels pending read and enrollment decisions. A logout marker prevents reuse of this session. Use unique session IDs. No automatic removal of logout markers is enabled. This operation does not revoke unrelated credentials or delete project data.

Test coverage includes two pending first-use forms, rejection, replay, logout during enrollment and subsequent login with a fresh synthetic session. Separate Cloudflare D1 checks verified creation, replay refusal, revocation and cleanup. Live provider registration and logout are not wired. No real customer was enrolled.
