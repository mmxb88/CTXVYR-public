# CTXVYR · Native context engine

Run from this directory with Python 3.12 using `python -m unittest test_core`. No network or credentials needed. See CASE in test_core.py for a complete input. Call `core.compute(CASE)` to use the engine locally.

The deployed Cloudflare adapter uses a private Durable Object via NATIVE_CONTEXT behind the authenticated gateway. context-route.mjs contains the route, not a standalone OAuth server. Never expose it directly. Each call opens a temporary SQLite journal. No cross-session memory. Notes are unverified hypotheses. The constant timestamp represents a logical revision. Budget applies to canonical context bytes only.

## Français

Depuis ce dossier, lancer `python -m unittest test_core` avec Python 3.12. Le cas CASE dans test_core.py montre les entrées de `core.compute(CASE)`. Aucun identifiant requis en local.

La passerelle authentifiée appelle le Durable Object privé. Le module context-route.mjs ne fournit pas l’authentification. Chaque appel crée un journal SQLite temporaire. Les notes restent des hypothèses. La date fixe désigne une révision logique. Le budget mesure les octets du contexte, sans l’enveloppe MCP.

## 2026-12-27

ChatGPT Web + Claude + Python • 1,229 / 1,300 bytes • 5 entries • 0 omitted • checkpoint `4fb417f2b6fca3da799cd63ecf06cdc6434fe3bb460677313052a8559b58b543`. ChatGPT Web and Claude both called build_project_context through the private Cloudflare gateway with the CASE input from test_core.py. Both matched the local checkpoint. Gemini remains unverified.

Dans ChatGPT web et Claude, la mention @CTXVYR a permis d’appeler build_project_context avec les paramètres CASE du test Python. Les cinq entrées et l’empreinte concordent avec le calcul local. Cet essai ne valide ni Gemini ni la mémoire entre sessions.
