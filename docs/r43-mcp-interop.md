# R43 — Experimental MCP interoperability result

Date: 2026-12-05. CTXVYR R19 Linux pilot remains unchanged.

## Scope

A separately modified build of the third-party MCP Tools CLI (upstream f/mcptools v0.7.1, commit `6dbbc7ed94db36f4a540a5c8e04292eeecaee7dc`) was compiled with mark3labs/mcp-go v0.35.0 and explicit initialization fields. The build also adapts the upstream mock transport to the SDK interface. The resulting client identifies itself as 0.7.1-r42. It is **not an official upstream release**, and its broader functionality has not been qualified.

- [Build workflow at the exact commit](https://github.com/mmxb88/CTXVYR-public/blob/50993c74349e9ac2836e1864508f52c843dcc9d0/.github/workflows/build-mcptools-interop-r41.yml)
- [Successful build run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47513308139)
- Original R19 archive SHA-256: `6998727b1668549e765a110f6402b7b75cf7effce0b75950ee35124d05d3adfc`.
- Candidate binary SHA-256: `bb9a72d494e5a710c86edaa1066e209f823a6ab8a04c9ae06836746ca7a3375a`.

The original client failed initialization. The modified client was evaluated in a fresh offline Linux x86-64 workspace with Python 3.13.5 and the existing independent resource and network restrictions unchanged. All 11 R19 manifest entries and six client artifact manifest entries matched. The generated demo configuration supplied the server command and arguments.

## Observed results

| Check | Observed |
| --- | --- |
| MCP tools/list | Successful; ctxvyr_lookup discovered |
| MCP tools/call | Successful; exact synthetic response |
| Unauthorized lookup key | Rejected; exit 1, Lookup refused |
| Journal and configuration bytes | Unchanged |
| Original R19 archive and client build archive | Unchanged |

The three requested synthetic results were region = available / Quebec; lease = expired / null; missing = missing / null. The returned action_authorized flag was false.

This is a bounded interoperability result with a **modified third-party CLI** using a different MCP library. It is not a claim of unmodified upstream client support, commercial AI agent integration, model accuracy, production security, Windows or macOS qualification. No model calls or new package publication. Private raw receipts are not distributed.

## Français

Le candidat MCP Tools modifié 0.7.1-r42 a découvert l'outil CTXVYR, retourné exactement les trois valeurs fictives attendues et refusé une clé non autorisée. Les journaux, configurations, archives et protections sont restés inchangés. Ce résultat ne qualifie ni le client officiel non modifié, ni un agent IA tiers, ni une utilisation en production.

[Free original R19 pilot / Pilote R19 original gratuit](../dist/linux-pilot-r19/README.md).

Copyright (c) 2026 Maher Daoud Brikci — MIT.
