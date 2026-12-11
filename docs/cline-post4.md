# CTXVYR dans Cline / CTXVYR in Cline

**FR :** Testé avec Cline **4.1.28** dans VS Code portable sous Windows, avec CTXVYR **0.1.0a6.post4** lancé dans **Debian WSL2** par `stdio`. Les quatre appels `describe`, `inspect`, `audit` et `lookup` ont réussi avec des données fictives. Aucun résultat n'a autorisé d'action. Ce test ne concerne ni le moteur natif Windows, ni Copilot, Claude ou macOS, ni un serveur distant.

**EN:** Tested with Cline **4.1.28** in portable VS Code on Windows, launching CTXVYR **0.1.0a6.post4** in **Debian WSL2** over `stdio`. All four calls succeeded on fictional data. No result authorized an action. This is not qualification of a native Windows backend, Copilot, Claude, macOS, or a remote server.

## Configurer / Set up

1. **FR :** Dans Debian WSL2, [installe la roue exacte dans un environnement isolé](installation.md) avec l'option d'empreinte imposée. Prépare un petit lanceur exécutable qui appelle ce binaire, sans journal réel ni argument `--config`. **EN:** In Debian WSL2, [install the exact wheel into an isolated environment](installation.md) using the hash-pinned option. Prepare an executable launcher for that binary, with no real journal and no `--config` argument.

   ```sh
   #!/bin/sh
   exec /absolute/path/to/isolated-venv/bin/ctxvyr mcp
   ```

2. **FR :** Dans Cline, ouvre **Customize → MCP → Edit Configuration** et ajoute uniquement cette entrée à tes serveurs existants. Remplace le chemin d'exemple par celui du lanceur Debian. Garde l'approbation des appels manuelle. **EN:** In Cline, open **Customize → MCP → Edit Configuration** and add only this entry to your existing servers. Replace the example path with your Debian launcher's path. Keep tool approval manual.

   ```json
   {
     "mcpServers": {
       "ctxvyr-local": {
         "command": "wsl.exe",
         "args": ["-d", "Debian", "--", "/absolute/path/to/your-synthetic-launcher"],
         "autoApprove": [],
         "disabled": false
       }
     }
   }
   ```

3. **FR :** Sélectionne **OpenAI ChatGPT Subscription** et connecte ton compte en suivant la [documentation Cline](https://cline.bot/blog/introducing-openai-codex-oauth). Le test n'a utilisé aucune clé d'API facturable. Le serveur local est gratuit ; l'accès au modèle suit les droits et limites de ton abonnement. **EN:** Select **OpenAI ChatGPT Subscription** and connect your account using [Cline's documentation](https://cline.bot/blog/introducing-openai-codex-oauth). The test used no billable API key. The local server is free; model availability follows the access and limits of your subscription.

**FR :** Dans une nouvelle tâche, demande à Cline d'exécuter `describe`, puis `lookup` avec `{"keys":["example","nonexistent-demo-key"]}` et de te dire ce qui est disponible ou absent, sans effectuer d'action. **EN:** In a new task, ask Cline to call `describe`, then `lookup` with `{"keys":["example","nonexistent-demo-key"]}` and identify what is available or missing without taking action.

[Démo bilingue / Bilingual demo](demo-post4.md) · [Kit local et intégrité / Local kit and integrity](https://github.com/mmxb88/CTXVYR-public/releases/tag/kit-local-post4-r125) · [Retours du pilote / Pilot feedback](https://github.com/mmxb88/CTXVYR-public/issues/1). Garde les données fictives et ne publie pas les journaux ou chemins locaux. / Keep the data fictional and do not post logs or local paths.
