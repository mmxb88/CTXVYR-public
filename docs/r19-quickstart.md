# CTXVYR R19 — Quickstart / Démarrage rapide

**Free experimental Linux pilot — no account, payment or model API key needed for the local synthetic lookup.** This is the R19 GitHub distribution, not the PyPI package or standalone a7 alpha.

**[Download R19 ZIP](https://github.com/mmxb88/CTXVYR-public/raw/refs/heads/main/dist/linux-pilot-r19/CTXVYR-R19-Linux-Pilot-CANDIDAT.zip)** · [Archive checksum and tested scope](../dist/linux-pilot-r19/README.md)

## 1. Prerequisites / Prérequis

- Linux x86-64, trusted Python 3.13.5 with venv and pip, unzip, sha256sum. Other environments are not qualified.
- A fresh workspace with independent network and resource isolation. This kit does not provide an OS sandbox.
- Synthetic data only; never use real project journals or secrets.

Utilisez un environnement Linux x86-64 isolé, Python 3.13.5 de confiance avec venv et pip, unzip et sha256sum. Ne désactivez aucune protection. Aucune donnée réelle.

## 2. Install and prepare the demonstration / Installer et préparer la démo

Download the ZIP and compare its SHA-256 with the release notice before extracting. From the download directory in the isolated environment, run these commands in Bash; stop at any failure.

```bash
set -euo pipefail
printf '%s  %s\n' '6998727b1668549e765a110f6402b7b75cf7effce0b75950ee35124d05d3adfc' 'CTXVYR-R19-Linux-Pilot-CANDIDAT.zip' | sha256sum -c -
mkdir ctxvyr-r19-evaluation
unzip CTXVYR-R19-Linux-Pilot-CANDIDAT.zip -d ctxvyr-r19-evaluation
cd ctxvyr-r19-evaluation
sha256sum -c SHA256SUMS.txt
python3 -m venv .venv
.venv/bin/python -m pip --disable-pip-version-check install --no-index --no-deps ./ctxvyr-0.1.0a7-py3-none-any.whl ./ctxvyr_router-0.1.0a1-py3-none-any.whl
.venv/bin/python -m pip check
KIT="$PWD"
WORK=$(mktemp -d)
"$KIT/.venv/bin/python" -I -B "$KIT/prepare_demo.py" "$WORK/demo" "$KIT/bridge.py"
```

The destination must be new. The final command prints the demo directory and creates synthetic journals and two JSON configuration examples. The files remain local. If any step fails, stop and report the stage rather than changing isolation or overwriting a directory.

Le dernier script crée les journaux fictifs et deux exemples de configuration JSON. Arrêtez en cas d'échec ; ne réutilisez pas un dossier existant.

## 3. Evaluate the local lookup / Évaluer la recherche locale

An optional independent local check, without an AI account, uses the included test_prepare.py. Run only in a new temporary working directory under the same independent safeguards:

```bash
CHECK=$(mktemp -d)
(cd "$CHECK" && "$KIT/.venv/bin/python" -I -B "$KIT/test_prepare.py" "$KIT/prepare_demo.py" "$KIT/bridge.py")
```

This reference check verifies the generated configuration, direct SDK lookup and refusal to overwrite the demo. It is not an end-to-end test of an external MCP client or model.

For a separate experimental MCP client trial, follow the bundled bilingual README instructions. Merge the generated server entry into the appropriate client settings without overwriting existing settings. Review trust, permissions, isolation and possible external model-provider disclosure before starting the bridge. VS Code and Copilot have not yet been qualified; no hosted MCP endpoint exists.

Expected synthetic lookup (region, lease, missing):

| Key | Status | Value |
| --- | --- | --- |
| region | available | Quebec |
| lease | expired | null |
| missing | missing | null |

Expected action_authorized: false. Observation time intentionally historical. Close the server after testing.

## 4. Feedback / Retours

[Report a sanitized pilot result / Signaler un résultat anonymisé](https://github.com/mmxb88/CTXVYR-public/issues/new?template=pilot-feedback.md). Share your Linux/Python version, whether setup and lookup succeeded, and the main difficulty. No secrets, real journals, private paths or personal information. Feedback is optional and public.

## Scope and archive status / Périmètre et état de l'archive

The immutable archive's bundled README predates its publication and R20 clean-install check. The [current release notice](../dist/linux-pilot-r19/README.md) supersedes those status statements: the original ZIP is published, and R20 passed a clean offline installation and five official Go SDK reference-client checks under Linux x86-64 Python 3.13.5. This guide restates the verified kit's documented commands; it does not report a new execution. No production, third-party AI agent, Windows or macOS qualification. No guarantee of universal token savings, accuracy or hallucination elimination.

MIT software remains free. Optional supporter membership is separate.

Copyright (c) 2026 Maher Daoud Brikci — MIT.
