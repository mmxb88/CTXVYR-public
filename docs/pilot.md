# CTXVYR — Early developer evaluation / Évaluation développeur

**Status:** free experimental Linux evaluation, not a production release or a paid service. CTXVYR maintains versioned project context in a local journal and retrieves selected knowledge. Two experimental Linux downloads are available. The steps below apply to the standalone a7 alpha, not to the R19 kit.

## R19 Linux pilot / Pilote Linux R19

**[Download / Télécharger R19](https://github.com/mmxb88/CTXVYR-public/raw/refs/heads/main/dist/linux-pilot-r19/CTXVYR-R19-Linux-Pilot-CANDIDAT.zip)** · [Scope and SHA-256 / Périmètre et SHA-256](../dist/linux-pilot-r19/README.md). For the experimental local MCP workflow, start with the [bilingual R19 quickstart](r19-quickstart.md) and the README included in the ZIP. / Consultez le [guide de démarrage R19](r19-quickstart.md). Utilisez uniquement des données fictives, dans un environnement isolé ; aucun abonnement requis.

## English — First evaluation

1. Download the [a7 release archive](../dist/0.1.0a7-linux/CTXVYR-0.1.0a7-Linux-alpha.zip) and [archive checksum](../dist/0.1.0a7-linux/SHA256SUMS.txt). Compare the digest with the [release notice](../dist/0.1.0a7-linux/README.md).
2. On Linux x86-64, in an isolated workspace containing only these downloads, run:

       sha256sum -c SHA256SUMS.txt
       unzip CTXVYR-0.1.0a7-Linux-alpha.zip -d ctxvyr-evaluation
       cd ctxvyr-evaluation
       sha256sum -c SHA256SUMS.txt
       python3 -m venv .venv
       .venv/bin/python -m pip --disable-pip-version-check install --no-index --no-deps ./ctxvyr-0.1.0a7-py3-none-any.whl
       .venv/bin/python -I -B demo.py

   Stop if any verification or command fails. Use a trusted Python and pip installation, independent resource and network isolation, and synthetic data only. These are the bundled proposed evaluation steps, not a claim of new execution or universal platform compatibility. The demo uses a raw JSON-RPC stdio client; the official MCP SDK is not included.
3. Record the Python version, whether installation and the demo completed, and the most confusing step. Share sanitized feedback using the [feedback instructions](#feedback--retours).

## Français — Première évaluation

1. Téléchargez [l'archive a7](../dist/0.1.0a7-linux/CTXVYR-0.1.0a7-Linux-alpha.zip) et [son empreinte](../dist/0.1.0a7-linux/SHA256SUMS.txt). Comparez-la à la [notice officielle](../dist/0.1.0a7-linux/README.md).
2. Sous Linux x86-64, dans un espace de travail isolé contenant uniquement les téléchargements, utilisez les commandes ci-dessus. Arrêtez en cas d'échec. Utilisez Python et pip de confiance, une isolation réseau et des limites de ressources indépendantes, ainsi que des données fictives exclusivement. La démo utilise un client JSON-RPC brut sur stdio, sans SDK MCP officiel.
3. Notez la version de Python, le résultat de l'installation et de la démo, puis les difficultés rencontrées.

## Feedback / Retours

Voluntary feedback template (FR/EN accepted):

- Version of CTXVYR / Version :
- Linux distribution and Python version / Distribution Linux et version Python :
- Installation: completed or blocked / Installation : réussie ou bloquée :
- Demo: completed or blocked / Démonstration : réussie ou bloquée :
- Intended use case, without project data / Usage envisagé, sans données de projet :
- Main difficulty or suggested improvement / Difficulté principale ou amélioration :

Use the maintainer's contact route in the [security policy](../SECURITY.md) for security concerns; ordinary feedback may be shared using the [bilingual public pilot feedback form](https://github.com/mmxb88/CTXVYR-public/issues/new?template=pilot-feedback.md). Public issues are visible to everyone. Do not publish secrets, project journals, personal information, full environment dumps or unredacted logs. Feedback is optional; no telemetry or payment is required for this evaluation.

## Scope / Périmètre

The separate PyPI prerelease is [0.1.0a6.post1](https://pypi.org/project/ctxvyr/0.1.0a6.post1/). Do not mix distributions. Native Windows/macOS, official third-party agent integration and production security remain unqualified. CTXVYR does not guarantee accuracy, universal token savings or elimination of hallucinations.

The MIT software remains free. Supporter membership is separate and optional; this evaluation does not depend on checkout. No exclusive features or support SLA are promised.

Copyright (c) 2026 Maher Daoud Brikci — MIT.
