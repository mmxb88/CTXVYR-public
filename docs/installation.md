# Installation locale / Local installation

**CTXVYR 0.1.0a6.post4** est une préversion locale MIT, gratuite. Dans un client MCP compatible stdio, configure la commande `uvx` et les arguments `ctxvyr==0.1.0a6.post4` et `mcp`. Pour cet essai, conserve les données fictives par défaut. Aucun compte, abonnement ou fichier de session n’est nécessaire.

```sh
uvx ctxvyr==0.1.0a6.post4 mcp
```

[Codex CLI local : guide vérifié / verified local guide](codex-post4.md) · [Cline local : guide vérifié / verified local guide](cline-post4.md)

[Kit local post4 / Local post4 kit](https://github.com/mmxb88/CTXVYR-public/releases/tag/kit-local-post4-r125)

**EN:** Configure the same command and arguments in your local stdio MCP client. Four tools are expected: `audit`, `describe`, `inspect`, and `lookup`. This preview has no hosted MCP endpoint.

- [PyPI](https://pypi.org/project/ctxvyr/0.1.0a6.post4/) · [GitHub Release](https://github.com/mmxb88/CTXVYR-public/releases/tag/v0.1.0a6.post4) · [Official MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.mmxb88%2Fctxvyr/versions/0.1.0a6.post4)
- Wheel SHA-256: `61fbaa770d322762c55c674aa82cf656640e6b488ba830c87785dc29b9a1aeb4`. [Signed PyPI provenance (PEP 740)](https://pypi.org/integrity/ctxvyr/0.1.0a6.post4/ctxvyr-0.1.0a6.post4-py3-none-any.whl/provenance).
- To install directly instead of using uvx, in an isolated environment run `python -m pip install --require-hashes --no-deps -r requirements-pypi-post4.txt` from the repository root. Then configure your client to run `ctxvyr mcp` from that environment.
- [Volunteer feedback / Appel à testeurs](https://github.com/mmxb88/CTXVYR-public/issues/1). Keep data fictional; never post logs, credentials or journal entries.

## Premier essai sans modifier tes réglages / First test without changing your settings

**FR :** Utilise un profil de test distinct si ton client le permet. Ajoute une seule entrée à la configuration MCP existante, avec un nom non utilisé. Ne remplace pas le fichier complet. Choisis soit `uvx` épinglé (connexion Internet au premier téléchargement), soit le kit et la roue déjà téléchargés (installation hors ligne). Si tu utilises le kit, vérifie l’empreinte du ZIP, puis laisse le script vérifier celle de la roue.

**EN:** Use a separate test profile if your client supports one. Add one entry under an unused name instead of replacing the configuration file. Choose pinned `uvx` (Internet needed for the initial download) or the downloaded kit and wheel (offline installation). If using the kit, verify the ZIP checksum, then let its script check the wheel.

**FR :** Après le démarrage dans le client, vérifie la présence de `audit`, `describe`, `inspect` et `lookup`. Appelle `describe`, puis `lookup` avec `{"keys":["example"]}`. Si le processus reste silencieux dans un terminal, ce n’est pas un verdict : en `stdio`, le client doit envoyer la requête MCP. Ne fournis ni journal réel ni clé.

**EN:** After starting the server in the client, check for `audit`, `describe`, `inspect`, and `lookup`. Call `describe`, then `lookup` with `{"keys":["example"]}`. A quiet process in a terminal does not establish whether it works: the client must send the MCP request over `stdio`. Do not supply a real journal or credentials.

**Retour pilote / Pilot feedback:** [ticket nº 1 / issue #1](https://github.com/mmxb88/CTXVYR-public/issues/1). Indique seulement le système, le client, le nombre d’outils et un éventuel blocage / Share only the OS, client, tools discovered, and any blocker.

## Windows natif / Native Windows

**FR :** La roue MIT exacte de post4 a été testée sous Windows natif (`win32`, CPython 3.12.10) avec le SDK Python MCP officiel 2.3.0 comme client en `stdio`. Les quatre outils (`describe`, `inspect`, `audit`, `lookup`) ont répondu sous MCP 2025-11-25 et 2026-07-28 : huit appels, sortie 0. Le test a utilisé exclusivement le journal fictif intégré ; aucune réponse n'autorisait une action. MacOS, les interfaces IDE et le serveur distant ne sont pas qualifiés par ce test.

**EN:** The exact post4 MIT wheel was tested on native Windows (`win32`, CPython 3.12.10) with official MCP Python SDK 2.3.0 as a `stdio` client. All four tools responded under both MCP 2025-11-25 and 2026-07-28: eight calls, exit 0. The test used only the built-in fictional journal, and no result authorized an action. This does not qualify macOS, IDE clients, or a remote server.

## macOS Apple Silicon

**FR :** La roue MIT exacte **0.1.0a6.post4** a été installée dans un environnement Python 3.12.10 vierge sur **macOS 15, Apple Silicon**. Le banc stdio a négocié MCP **2025-11-25** et appelé `describe`, `inspect`, `audit` et `lookup` sur les données fictives : **4/4**, sortie 0. Aucun compte ni serveur distant n’a été utilisé. [Exécution GitHub Actions](https://github.com/mmxb88/CTXVYR-public/actions/runs/48725185193).

**EN:** The exact **0.1.0a6.post4** MIT wheel was installed in a clean Python 3.12.10 environment on **macOS 15, Apple Silicon**. The stdio smoke test negotiated MCP **2025-11-25** and called `describe`, `inspect`, `audit`, and `lookup` on fictional data: **4/4**, exit 0. No account or remote server was used. [GitHub Actions evidence](https://github.com/mmxb88/CTXVYR-public/actions/runs/48725185193).

**FR :** Depuis la racine de ce dépôt, installe la roue avec le fichier d’empreinte fourni. Utilise un nouveau dossier d’environnement. **EN:** From this repository’s root, install the wheel using the provided hash file. Use a fresh environment path.

```sh
venv="$HOME/.venvs/ctxvyr-post4"
test ! -e "$venv" &&
  python3.12 -m venv "$venv" &&
  "$venv/bin/python" -m pip install --only-binary=:all: --require-hashes --no-deps -r requirements-pypi-post4.txt &&
  "$venv/bin/python" -m pip check
```

Configure ton client **MCP local stdio** avec le chemin absolu de `$venv/bin/ctxvyr` et l’argument `mcp`. Garde les données de démo par défaut, sans configuration ni clé. / In your **local stdio MCP client**, use the absolute path to `$venv/bin/ctxvyr` with the `mcp` argument. Keep the built-in demo data, with no configuration or credentials.

**Périmètre / Scope:** la qualification couvre la roue et le protocole indiqués, pas le kit Windows/Linux sur Mac, les Mac Intel, les clients graphiques, la révision MCP 2026-07-28 sur Mac, ni une intégration distante. / This qualifies the wheel and protocol revision above, not the Windows/Linux kit on Mac, Intel Macs, GUI clients, MCP 2026-07-28 on Mac, or a hosted integration.

[R192 Linux](r192-quickstart.md) is a separate distribution. [Other distributions](start-here.md) · [Autres distributions](start-here.fr.md). The unsigned post1 wheel and its old requirements file are historical, not this release.

Copyright (c) 2026 Maher Daoud Brikci. MIT License.