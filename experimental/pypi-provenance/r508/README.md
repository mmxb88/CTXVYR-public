# Lot 508 — local MCP tool contracts / contrats des outils locaux

**Unpublished candidate / candidat non publié:** 0.1.0a6.post5, based exclusively on the public post4 wheel, pinned by SHA-256. No Cloudflare, Stripe, OAuth or release changes. No new runtime dependency.

VerifyMCP report on 2026-12-28: 78/100, schema 56, stability 0 (insufficient 30-day history). Schema and stability are separate; no new score has been measured. [Report](https://verifymcp.io/servers/mmxb88-ctxvyr/ctxvyr).

## Use / utilisation

| Tool | Input | Observed fictional sample outcome |
|---|---|---|
| describe | {} | project, checkpoint, cursor 1, recovery identifier; truth_verified=false |
| lookup | {"keys":["example","unknown"]} | example available; unknown missing; complete_context=false |
| audit | {} | no_detected_issue, not a truth or safety certification |
| inspect | {} | review_required, nested logic and stability diagnostics |
| lookup | {"keys":[" "]} | JSON-RPC -32602 Invalid lookup keys |
| describe | {"project":"bad"} | JSON-RPC -32602 Unexpected arguments |

Actual structured responses and refusals for all three protocol variants are preserved in PROOF.json. Exact output equivalence except fresh session recovery identifiers and candidate identity. Empty lookup array is accepted; lookup permits at most the host-owned key limit (32 for the CLI), refuses nonblank violations and unexpected fields. The strict host trust mode exposes only describe and lookup. The bounded engine can also return isError=true with budget_exceeded or cognitive_read_refused; these are refusals, not successful outputs. The metadata changes do not alter those runtime paths.

Les outils fonctionnent sur le journal local choisi par l'hôte. Le démarrage sans configuration utilise uniquement des données fictives. Les résultats sont consultatifs, sans autorité d'exécution ni vérification externe de vérité. Un résultat manquant n'est pas une contradiction. Les schémas décrivent les clés exactes, leurs limites, les résultats et le comportement en cas de refus. Les exemples JSON complets sont dans PROOF.json. Les quatre outils ne représentent pas le moteur SaaS distant ni ses accès clients.

## Reproduce / reproduire

Use Python 3.12, setuptools 84.2.1, wheel 0.48.0, jsonschema 4.26.0 and mcp 1.29.0 in a dedicated test environment.

```sh
python prepare_post5.py ctxvyr-0.1.0a6.post4-py3-none-any.whl candidate
python -m pip wheel --no-deps --no-build-isolation --no-index -w candidate-wheel ./candidate
python qualify.py ctxvyr-0.1.0a6.post4-py3-none-any.whl candidate-wheel/ctxvyr-0.1.0a6.post5-py3-none-any.whl
python sdk_check.py candidate-wheel/ctxvyr-0.1.0a6.post5-py3-none-any.whl
```

233 checks passed, including 45 output/refusal comparisons across three wire variants, valid examples/schemas, unchanged 45 other Python files, zero runtime dependencies. Official SDK: four successful calls. Candidate is not a signed PyPI release. Strict host and broader private engine regressions plus release provenance gates remain before publication.
