# CTXVYR in 60 seconds / CTXVYR en 60 secondes

Free MIT local preview **0.1.0a6.post4**. Start with a [local MCP client and the exact installation command](installation.md). No account, hosted server, configuration file, or private project data is needed for these two demos.

## 1. Retrieve a constraint without inventing missing context / Retrouver une contrainte sans inventer le reste

In the local client, call `lookup` with:

```json
{"keys":["example","nonexistent-demo-key"]}
```

| Signal observed in the released wheel | What it means |
| --- | --- |
| `example: available` | One versioned sample constraint came from the built-in fictional journal. |
| `nonexistent-demo-key: missing` | The requested record does not exist in the journal. |
| `complete_context: false` | Do not treat the partial lookup as a complete answer. |
| `action_authorized: false` | Retrieving context does not authorize an action. |

**FR :** CTXVYR distingue la contrainte retrouvée de la donnée absente. L’assistant doit donc signaler qu’il lui manque une information, au lieu de combler le trou ou d’agir.

## 2. Inspect the session before relying on it / Examiner la session avant de s’y fier

Call `describe` then `inspect` (both accept `{}`). The released wheel showed the synthetic checkpoint `synthetic-quickstart-v1`. Inspect returned `review_required`: this fictional fixture has no active objective and no tasks. `truth_verified` and `action_authorized` remained false. It is a diagnostic, not a truth check or approval.

**FR :** La session est identifiable, mais elle n’est pas prête à guider une action. C’est le signal utile à repérer avant de transmettre le contexte à un assistant.

**Proof:** The exact published wheel was downloaded and its SHA-256 matched the [authorized GitHub release](https://github.com/mmxb88/CTXVYR-public/releases/tag/v0.1.0a6.post4). Two disposable local stdio sessions on Debian WSL2 negotiated MCP `2025-11-25`, enumerated four tools and returned the observations above. These are maintainer-side checks, not external installs or certification.

**Tell us what happened / Donne-nous ton retour :** [Join the five-volunteer pilot](https://github.com/mmxb88/CTXVYR-public/issues/1). Successes and failures are equally useful. Don't post logs, paths, keys or private projects.
