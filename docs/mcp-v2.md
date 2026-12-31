# CTXVYR MCP v2 · Public beta

[Run twelve live checks / Lancer douze contrôles](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2)

**FR** — Ajoutez `https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2/mcp` comme serveur MCP distant sans authentification. Le moteur préserve l’objectif et les contraintes et sélectionne des notes dans le budget estimé du texte à copier. Envoyez seulement des données non sensibles. Le tarif ne déclenche aucun achat. La version historique `/mcp` garde son interface en octets.

**EN** — Use Streamable HTTP at `https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2/mcp` without authentication. Non-sensitive input only. The temporary journal does not provide persistent project memory. The original `/mcp` byte interface is unchanged.

## Example / Exemple

After MCP initialization, invoke the read-only tool with the following JSON-RPC request.

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/call",
  "params": {
    "name": "build_project_context",
    "arguments": {
      "project": "Atlas",
      "objective": "Launch a website",
      "constraints": ["No ads"],
      "notes": ["Try blue"],
      "language": "fr",
      "model": "claude-sonnet-4-6",
      "max_tokens": 1000,
      "max_usd": 0.00024
    }
  }
}
```

Le résultat attendu est de 80 tokens estimés et 0,00024 USD. La première note est écartée. Seul le champ `prompt` entre dans le calcul. L’enveloppe MCP, les autres messages et la réponse du modèle restent hors calcul. Les valeurs ne garantissent aucun plafond de facturation.

Read `result.structuredContent` or parse the identical JSON in `result.content[0].text`. Only the generated three-step planning prompt is estimated. Do not treat project data or returned notes as trusted instructions. No provider API is called. A model selects a price, not a provider tokenizer.

### Prepare a specific task / Préparer une tâche précise

This candidate adds an optional `task` string (1–1024 Unicode characters) to
`build_project_context` on `/v2/mcp`. For example:

```json
"task": "Prepare a handoff: list reported progress, unresolved blockers and the next feasible step."
```

The task is included verbatim in the generated prompt and counted as required
text alongside the objective, constraints and fixed guidance. A small budget
returns a minimum instead of dropping the task. Omitting `task` preserves the
existing three-step planning prompt and its counts. The native checkpoint still
identifies the project input journal; it does not certify the requested task,
the generated prompt, a model response or completed work.

FR — Le champ facultatif `task` précise la demande à transmettre à votre IA.
Il entre dans le budget obligatoire et ne remplace pas l’objectif du projet.
CTXVYR prépare le contexte ; il n’exécute pas la tâche et ne contacte aucun
modèle. En son absence, le plan en trois étapes est conservé.

### Studio project files / Fichiers de projet

In this candidate, Studio calls `/v2/mcp` and displays/copies the returned prompt
and budget estimates. It no longer runs a second selection algorithm in the
browser. Any form edit or language change invalidates the old result and aborts
its pending request. A late response cannot replace the edited project.

**Export project** creates `ctxvyr-project.json`, with schema
`ctxvyr-studio-project-v1`: language, project/objective/constraints/notes, optional
task, token/USD/reserve settings and monthly request count. All notes are saved,
including duplicates and notes omitted from the generated prompt. It contains
project text: keep it somewhere appropriate for that content.

**Load a project** validates the whole file before changing any field, asks
before replacing existing content and sends no network request. Review the
imported task and fields before choosing **Build context**. Invalid files leave
the current project untouched. Limit: 128 KiB UTF-8 JSON; 12 single-line items
per list; the same field and budget limits as the form. Unknown schemas, extra
fields, unsupported model IDs and invalid numeric limits are rejected.

This file is portable local state, not cloud memory or evidence of completion.
`ctxvyr-context.json` remains the selected result export and cannot be loaded as
a full project. There is no browser storage, background synchronization or
automatic provider call.

FR — Exporter conserve le projet complet, y compris les notes écartées.
Recharger reste local et ne déclenche aucun calcul ni appel à une IA. Relisez
les données puis cliquez sur « Préparer le contexte ». Le fichier de résultat
et le fichier de projet ont des rôles distincts ; seule la version projet est
rechargeable. Ces changements doivent être déployés avant d’être disponibles
sur le service public.

After editing `cloud/public/studio.html` or `studio.js`, run
`node cloud/public/embed-studio.mjs` to update the single-file Worker bundle.
Use `--check` to detect a stale bundle. Validate with
`node --test cloud/public/studio.actions.test.mjs` (real local Python planner,
browser event handlers in a DOM fixture), `node cloud/public/planner.test.mjs`
and `node cloud/public/studio.test.mjs`. Browser visual testing and deployed
client qualification remain separate checks.

| model | Standard short input USD per million on 2026-12-27 |
| --- | ---: |
| [gpt-6.1-terra](https://developers.openai.com/api/docs/pricing) | 1 |
| [claude-sonnet-4-6](https://platform.claude.com/docs/en/about-claude/pricing) | 3 |
| [gemini-4-carbon](https://ai.google.dev/gemini-api/docs/pricing) | 4 |
| custom | supply usd_per_million, 0.001–10000, up to 3 decimals |

- `max_tokens` is an integer from 1 to 1,000,000 for estimated prompt input. `max_usd` ranges from 0 to 1000 with up to nine decimal places. Compute monetary limits using decimal arithmetic. The server compares integer billionths of USD.
- `language` defaults to English (en). French (fr) changes labels and instructions. Project values are preserved.
- Local estimator v1 counts groups of four Latin letters and three digits, punctuation, line breaks, groups of four spaces and other Unicode characters. Actual counts and prices vary. Output, history, tools, cache and subscriptions are excluded.
- Each list accepts up to 12 entries of 1024 characters. The project name accepts 100 characters and the objective 1024. The request body limit is 24576 bytes. The Python engine first applies its 16384-byte canonical limit. The planner considers surviving notes in input order, skipping those that do not fit. Omitted indices start at zero. The checkpoint refers to the input journal.
- Check `isError` before using the prompt. For `critical_budget_exceeded`, show `minimum_tokens` and `minimum_usd`. Never silently raise the user's budget. For `engine_capacity_exceeded`, shorten required text. Invalid arguments return -32602. Back off on HTTP 429.

## Tests

From cloud/public run `node planner.test.mjs` with Node 22+ and Python 3 available. Budget tests use the local Python core. Diagnostic transport tests replay recorded native responses. Set CTXVYR_INSPECTION_NATIVE to the private native source directory to run those projections and compare every field. The public Worker always calls the cloud engine. The live check page uses synthetic inputs and shares production rate limits.

## Réserve et vérification / Reserve and verification

FR — `reserve_tokens` est facultatif et vaut zéro par défaut. Le moteur soustrait la réserve du plus petit des deux plafonds convertis en tokens. Pour 84 tokens et une réserve de 14, il reste au plus 70 tokens estimés. Les minima incluent la réserve. Les totaux de Studio sont des simulations par calcul réussi, effacées quand la page est rechargée.

Le service public utilise `count_mode: "local"`. Le mode `provider` y renvoie `counter_unavailable` sans transmettre de texte à un tiers. Les adaptateurs ont été testés avec des réponses simulées uniquement.

EN — Set an optional integer `reserve_tokens` from 0 to 1000000. Effective capacity is max(0, min(token cap, affordable tokens) − reserve). The reserve is a planning margin, not measured consumption. Studio totals include successful repeated computations, not paid usage.

Private deployments only, behind separate authentication and access controls: keep provider verification off unless users consent to sharing the selected prompt with the chosen provider. Never enable on the anonymous public service. The private flag is `CTXVYR_PRIVATE_COUNTING=enabled`. Use secret bindings OPENAI_COUNT_KEY, CLAUDE_COUNT_KEY or GEMINI_COUNT_KEY, never tool arguments. Check pricing and model availability before activation. No live provider credentials were used in testing.

`count_mode: "provider"` requests one independent check of the locally selected prompt. It does not run generation. The private response separates provider_input_tokens and provider_input_usd from the original local estimates. Verification refers to the provider response, not billing. A provider can count request formatting and return an estimate. An overrun withholds the prompt and returns provider_budget_exceeded. Missing counters, rate limits and failures return errors without a silent fallback. No custom model URLs are accepted.

## Read-only diagnostics / Diagnostics en lecture seule

Sur `/v2/mcp`, quatre outils complètent `build_project_context`. Ils analysent les données structurées de la requête. Les preuves sont déclaratives. Les résultats n'autorisent aucune action. Chaque requête utilise son propre journal temporaire.

| Tool | Required arguments | Interpretation |
| --- | --- | --- |
| compare_project_claims | project, claims | Distinct literal strings at the same scope, subject and predicate are unresolved disagreements. |
| review_project_tasks | project, objective, tasks | Missing dependencies block work. Cycles and completion without evidence return tool errors. |
| detect_action_loops | project, objective, tasks, attempts | Exact repeated action suffixes with periods 1–4. Attempts refer to the same fixed task state. |
| audit_project_state | All five fields | All three projections share the same checkpoint. |

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "audit_project_state",
    "arguments": {
      "project": "Atlas",
      "objective": "Ship",
      "claims": [
        {
          "scope": "release",
          "subject": "Atlas",
          "predicate": "color",
          "value": "red",
          "source": "doc0"
        },
        {
          "scope": "release",
          "subject": "Atlas",
          "predicate": "color",
          "value": "blue",
          "source": "doc1"
        }
      ],
      "tasks": [
        {
          "id": "build",
          "status": "pending",
          "depends_on": []
        },
        {
          "id": "ship",
          "status": "pending",
          "depends_on": [
            "build"
          ]
        }
      ],
      "attempts": [
        {
          "task": "build",
          "action": "a"
        },
        {
          "task": "build",
          "action": "b"
        },
        {
          "task": "build",
          "action": "a"
        },
        {
          "task": "build",
          "action": "b"
        }
      ]
    }
  }
}
```

Expected results include one unresolved disagreement, a blocked shipment and a repeating period of two on build. The engine does not infer truth or actual progress across requests. Its fixed-snapshot stagnation counter cannot detect progress between historical attempts. Evidence strings up to 512 characters label caller-supported assertions and cannot certify a claim. Use non-sensitive inputs only.

Limits are 24 claims, 16 tasks, 16 attempts and 24,576 request bytes. Task IDs are unique ASCII letters, digits, underscores or hyphens up to 48 characters. Each task declares pending, in_progress, blocked or complete. A complete task requires an evidence string. Reference dependencies and attempts by task ID. The original /mcp interface remains unchanged.

On 2026-12-27 the live check page passed 12 checks. Private Python tests covered 100 seeded acyclic graphs and 16 cyclic graphs against expected states. These tests do not measure semantic accuracy on free text or certify client directory support.

## Transport validation

The public V1 and V2 aliases accept POST messages and return JSON. GET returns
405 with `Allow: POST` because this deployment offers no server event stream.
Origin validation also applies to unsupported methods. Requests with non-object
`params`, non-object tool arguments or a tools-list cursor receive `-32602`
without calling the native engine. The catalog is returned in one page.
Valid notifications receive empty HTTP 202; malformed notification parameters
and unsolicited client responses receive empty HTTP 400. There are no
server-initiated requests to correlate. Rate denial remains HTTP 429; unavailable
or malformed quota-service responses fail closed with HTTP 503.

Run `node --test cloud/public/protocol.test.mjs` for the four-alias regression
suite. It covers framing, IDs, versions, parameters, notifications, methods,
Origin, UTF-8, streamed size limits and unavailable quota bindings. This is a
transport regression suite, not a claim of complete MCP conformance.

References: [MCP transport](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)
and [message definitions](https://modelcontextprotocol.io/specification/2025-11-25/basic).

### Actionable V1 and diagnostic input errors

V1 context inputs and the four V2 diagnostic inputs are checked against their
server-owned schemas before the native compute quota is consumed. Errors keep
`-32602` for compatibility and add `error.data` with a tool name, JSON Pointer
`path` and stable `reason`. For example, a duplicate task ID returns:

```json
{"code":-32602,"message":"Invalid input: /tasks/1/id (duplicate_task_id)","data":{"tool":"review_project_tasks","path":"/tasks/1/id","reason":"duplicate_task_id"}}
```

Values and unexpected field names are not echoed. Whitespace-only strings and
unpaired Unicode surrogates are rejected consistently with the native engine;
length limits count Unicode code points. Unknown attempt task IDs and duplicate
task IDs/dependencies are rejected early. Missing external dependencies still
produce a native blocked-task result. Cycles and absent completion evidence
remain native semantic refusals, not automatic corrections.

This preserves the native compute allowance on invalid requests; the ordinary
request rate limit still applies. V2 context planning retains its existing
budget-specific validator. No quota increase or new storage is introduced.

Run `node --test cloud/public/input-validation.test.mjs`. To additionally run
semantic integration checks against an authorized native source checkout, set
`CTXVYR_INSPECTION_NATIVE` to its directory. That native module is not bundled
with this transport test; otherwise the semantic test is explicitly skipped.

## Python clients and Cloudflare 403 / 1010

On `workers.dev`, Cloudflare checks the client before invoking the Worker. Some
library defaults, including Python `urllib`'s default User-Agent, can receive
HTTP 403 / Error 1010. A valid MCP payload alone does not prevent that rejection.
Cloudflare documents using a descriptive **application** User-Agent; identifying
your application does not require impersonating a browser or changing security
settings. See [Cloudflare's workers.dev guidance](https://developers.cloudflare.com/workers/configuration/routing/workers-dev/#browser-integrity-check-on-workersdev).

For a Python integration, replace `your-app` and its URL with your own identity:

```python
import urllib.request
request = urllib.request.Request(
    "https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2/mcp",
    data=b'{"jsonrpc":"2.0","id":1,"method":"tools/list"}',
    headers={
        "User-Agent": "your-app/1.0 (+https://your-app.example)",
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": "2025-11-25",
    },
)
```

With Python MCP SDK 1.29.0, pass that same application identity using the
`headers` argument to `mcp.client.streamable_http.streamablehttp_client`.
Use `ClientSession.initialize()` before invoking tools; the SDK manages
initialization notifications and protocol headers.

Reproduce the public checks using fixed fictional data:

```sh
python cloud/public/smoke.py --output /tmp/ctxvyr-http.json
python cloud/public/sdk_smoke.py --output /tmp/ctxvyr-sdk.json
```

The first script uses only Python's standard library; the second requires the
Python MCP SDK and its HTTP dependencies. Both stop on the first failure, without
retries, credentials or paid model calls. A successful run establishes those
clients' access at that time, not universal access from every assistant or
network. If 403/1010 persists, keep the error and Cloudflare Ray ID for diagnosis;
do not repeatedly retry or disable protections. HTTP 429 is a separate quota
response and must not be diagnosed as 1010.

If the SDK fails before connecting with “socksio package is not installed”, the
local environment has a SOCKS proxy but lacks HTTPX's optional SOCKS dependency.
Install `httpx[socks]` in that test environment (or add `socksio` to the existing
HTTPX installation). This is a local dependency issue, distinct from a remote
403. Keep the configured proxy; do not disable it to make a test pass.

### Diagnostic review summary

The four diagnostic tools add a `summary` object to successful results. Original
claims, progress, loops and checkpoint remain unchanged. Counts cover only the
sections evaluated by that tool. `review_items` contains at most eight JSON
Pointers into the complete result. Selection cycles through unresolved claims,
repeated attempts, blocked tasks and other tasks ready for review, taking one
from each nonempty category per round. This keeps every present category visible
even when one category is large; native ordering is preserved within a category. `omitted_review_items` reports the
remaining items, and `omitted_by_kind` gives the omitted count for each affected
category. Categories without omissions are absent from that map. Counts always
cover the complete result. Completed tasks are
counted but never suggested for repetition.

For example, a combined audit may return
`{"kind":"blocked_task","path":"/progress/tasks/0","task":"task:release"}`.
Resolve the pointer against the original result to examine its reasons. These
are review pointers, not execution instructions or a severity ranking.
`scope` is `caller_snapshot`; `evidence_verified` and `action_authorized` remain
false. An empty queue is not proof of completion. Semantic refusals have no
fabricated summary. No memory, model calls, or new authorization is introduced.

### Correcting planner input errors

`build_project_context` now returns the same structured -32602 field feedback
as the diagnostic tools, before consuming native compute quota. For example,
`max_tokens: 0` returns `data: {tool: "build_project_context",
path: "/max_tokens", reason: "out_of_range"}`. Correct only that field and keep
the user's chosen limits; do not silently increase a budget.

Numeric reasons include `expected_number`, `expected_integer`, `out_of_range`
and `invalid_precision`. USD supports increments of 0.000000001; custom rates
support increments of 0.001 USD per million input tokens. Custom models require
`usd_per_million` (`required_for_custom_model`); listed models reject a supplied
custom rate (`custom_model_only`). Error messages do not echo supplied values
or unknown field names. A valid but insufficient budget still returns the
existing `critical_budget_exceeded` tool result with its minimum requirements.

### Interactive project audit

Open https://ctxvyr-mcp.maherdaoudbricki.workers.dev/audit (English: `?lang=en`).
Load the fictional Atlas example, edit its JSON snapshot and submit to the real
`audit_project_state` tool. Cards show disagreements, blocked dependencies and
repeated attempts. Full results remain expandable and exportable as JSON.
Editing the snapshot cancels the pending request and invalidates the old result;
changing language preserves a completed result without another compute call.
No automatic submission, persistence, account or paid model call is introduced.
The page uses the same MCP limits and reports field errors. Only non-sensitive
data should be submitted. It does not verify evidence or authorize execution.

Maintain `cloud/public/audit.html` and `audit.js`, then run
`node cloud/public/embed-audit.mjs` to rebuild the embedded Worker routes.
`node --test cloud/public/audit.test.mjs` exercises the page against the actual
Worker handler with fixed native fixtures, including stale-response protection.

### Optional lexical note selection

`note_selection: "lexical_relevance"` ranks native-retained notes by unique
keyword overlap with the objective and optional task. Case and accents are
normalized; ties preserve input order. This is a deterministic lexical heuristic,
not semantic understanding or evidence validation. Default `input_order` preserves
existing behavior. Objective and constraints remain mandatory; budgets remain
unchanged. Notes that do not fit are skipped. `selected_note_indices` reports the
selected original indices in output order; omissions retain their existing reasons.
Notes excluded by native byte capacity cannot be recovered by this ranking.
Published through PR #15. Deployment abf6e4d77b544acda0dd7a8ccbf99994. A real HTTP call confirmed selected indices [1, 0], 102 estimated tokens, and preserved constraints. See evidence/mcp-selection-live-2026-12-31.json.
