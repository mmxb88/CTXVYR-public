# CTXVYR dans Codex CLI / CTXVYR in Codex CLI

**Qualification locale :** Codex CLI **0.173.0** sous Debian WSL2, avec CTXVYR **0.1.0a6.post4** sur `stdio`. Codex a découvert et appelé les quatre outils (`describe`, `lookup`, `audit`, `inspect`) sur le journal fictif intégré. Ce test ne qualifie ni Codex dans le cloud, ni un connecteur ChatGPT, ni un tunnel.

**Local qualification:** Codex CLI **0.173.0** on Debian WSL2, with CTXVYR **0.1.0a6.post4** over `stdio`. Codex discovered and called all four tools on the built-in fictional journal. This does not qualify Codex cloud, a ChatGPT connector, or a tunnel.

## Installer / Install

1. **FR :** Dans le même environnement que Codex, suis [l'installation vérifiable](installation.md) pour installer la roue exacte dans un environnement Python isolé. La commande `ctxvyr` de cet environnement doit être disponible par son chemin absolu. **EN:** In the same environment as Codex, follow the [verifiable installation guide](installation.md) to install the exact wheel into an isolated Python environment. Use that environment's absolute path to the `ctxvyr` executable.
2. **FR :** Dans Codex, ajoute le serveur local. Remplace le chemin d'exemple par le tien. **EN:** Add the local server to Codex. Replace the example path with yours.

   ```sh
   codex mcp add ctxvyr-local -- /absolute/path/to/isolated-venv/bin/ctxvyr mcp
   codex mcp list
   ```

3. **FR :** Ouvre une nouvelle session Codex. N'ajoute ni `--config`, ni coffre, ni clé : CTXVYR utilisera les données fictives intégrées. **EN:** Open a new Codex session. Do not pass `--config`, a vault, or credentials: CTXVYR will use the built-in fictional data.

Le processus local CTXVYR ne demande ni abonnement, ni compte, ni accès réseau à l'exécution. **L’usage de Codex reste soumis aux droits et limites de ton compte OpenAI.** / The local CTXVYR process needs no subscription, account, or runtime network access. **Codex usage is subject to your OpenAI account’s access and limits.**

## Essai de 45 secondes / 45-second check

**FR :** « Avec CTXVYR, appelle `describe` puis `lookup` avec `{"keys":["example","nonexistent-demo-key"]}`. Distingue ce qui est disponible de ce qui manque. N'exécute aucune action. »

**EN:** “With CTXVYR, call `describe`, then `lookup` with `{"keys":["example","nonexistent-demo-key"]}`. Say what is available and what is missing. Do not take any action.”

Le journal de démo doit apparaître ; `example` est disponible, l'autre clé est absente. Aucun résultat n'autorise une action. Pour les deux autres outils, consulte [la démonstration bilingue](demo-post4.md). / The demo journal should appear; `example` is available and the other key is missing. No result authorizes an action. See the [bilingual demo](demo-post4.md) for the other tools.

[Retours du pilote / Volunteer pilot feedback](https://github.com/mmxb88/CTXVYR-public/issues/1). Ne publie pas de journaux, de secrets, de chemins locaux ni de données privées. / Do not post logs, secrets, local paths, or private data.
