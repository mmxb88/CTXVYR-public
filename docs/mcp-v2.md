# CTXVYR MCP v2 · Public beta

[Run six live checks / Lancer six contrôles](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2)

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

From cloud/public run `node planner.test.mjs` with Node 22+ and Python 3 available. The adapter exercises the Worker against the local Python core. The live check page uses synthetic inputs and shares production rate limits.
