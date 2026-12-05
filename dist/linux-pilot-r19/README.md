# CTXVYR R19 — Experimental Linux developer pilot

**Distribution status: staging only. The archive is not yet published. Do not treat this directory as an available download until the maintainer verifies the uploaded archive.**

The intended archive is CTXVYR-R19-Linux-Pilot-CANDIDAT.zip (91,121 bytes). SHA-256:
`6998727b1668549e765a110f6402b7b75cf7effce0b75950ee35124d05d3adfc`.

It combines the unchanged MIT CTXVYR 0.1.0a7 runtime, ctxvyr-router 0.1.0a1, an experimental read-only MCP stdio bridge, configuration generator, synthetic examples and bilingual documentation. It is separate from the existing standalone Linux alpha and PyPI prerelease.

## Verified scope

A subsequent R20 check of the exact local archive verified all 11 manifest entries, clean offline installation under Linux x86-64 Python 3.13.5, all 51 installed Python sources, and five protocol checks with a reference client using official Go MCP SDK v1.0.0. Synthetic journal bytes remained unchanged. This is a bounded laboratory check, not general qualification of MCP, commercial AI agents, VS Code/Copilot, Windows/macOS or production security.

When the archive is published and verified, compare its digest to this notice, run `sha256sum -c SHA256SUMS.txt` in the download directory, extract to an isolated workspace and follow the bundled instructions. Use synthetic data only and independent resource/network isolation. Do not weaken safeguards. The bridge is not an authentication boundary. No guarantee of hallucination elimination, universal savings or correctness is made.

## Français

**Préparation de la diffusion : archive non publiée à ce stade.** Le kit pilote Linux x86-64 associe le moteur a7 inchangé, le SDK complémentaire et la passerelle MCP expérimentale. Le contrôle R20 a validé l'installation hors ligne et cinq échanges avec un client de référence basé sur le SDK Go officiel. Aucune qualification d'un agent commercial tiers, de Windows/macOS ou de production n'est revendiquée. Après publication et vérification de l'archive, suivez les instructions intégrées dans un espace isolé, exclusivement sur données fictives.

L'évaluation gratuite actuellement disponible demeure [l'alpha autonome a7](../0.1.0a7-linux/README.md). Le logiciel MIT reste gratuit ; aucun abonnement n'est nécessaire.

[Retours utilisateurs / Feedback](https://github.com/mmxb88/CTXVYR-public/issues/new?template=pilot-feedback.md). Do not include sensitive data or journals. Ne transmettez aucune donnée sensible.

Copyright (c) 2026 Maher Daoud Brikci — MIT.
