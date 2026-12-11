# Installation locale / Local installation

**CTXVYR 0.1.0a6.post4** est une préversion locale MIT, gratuite. Dans un client MCP compatible stdio, configure la commande `uvx` et les arguments `ctxvyr==0.1.0a6.post4` et `mcp`. Pour cet essai, conserve les données fictives par défaut. Aucun compte, abonnement ou fichier de session n’est nécessaire.

```sh
uvx ctxvyr==0.1.0a6.post4 mcp
```

[Codex CLI local : guide vérifié / verified local guide](codex-post4.md)

**EN:** Configure the same command and arguments in your local stdio MCP client. Four tools are expected: `audit`, `describe`, `inspect`, and `lookup`. This preview has no hosted MCP endpoint. Native Windows and macOS qualification is not claimed.

- [PyPI](https://pypi.org/project/ctxvyr/0.1.0a6.post4/) · [GitHub Release](https://github.com/mmxb88/CTXVYR-public/releases/tag/v0.1.0a6.post4) · [Official MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.mmxb88%2Fctxvyr/versions/0.1.0a6.post4)
- Wheel SHA-256: `61fbaa770d322762c55c674aa82cf656640e6b488ba830c87785dc29b9a1aeb4`. [Signed PyPI provenance (PEP 740)](https://pypi.org/integrity/ctxvyr/0.1.0a6.post4/ctxvyr-0.1.0a6.post4-py3-none-any.whl/provenance).
- To install directly instead of using uvx, in an isolated environment run `python -m pip install --require-hashes --no-deps -r requirements-pypi-post4.txt` from the repository root. Then configure your client to run `ctxvyr mcp` from that environment.
- [Volunteer feedback / Appel à testeurs](https://github.com/mmxb88/CTXVYR-public/issues/1). Keep data fictional; never post logs, credentials or journal entries.

[R192 Linux](r192-quickstart.md) is a separate distribution. [Other distributions](start-here.md) · [Autres distributions](start-here.fr.md). The unsigned post1 wheel and its old requirements file are historical, not this release.

Copyright (c) 2026 Maher Daoud Brikci. MIT License.