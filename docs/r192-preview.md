# CTXVYR R192 — consolidated Linux preview / Aperçu Linux consolidé

Status as of 2026-12-06: **published experimental Linux prerelease (lightweight distribution)**. The existing public PyPI 0.1.0a6.post1, Linux a7 and R19 downloads are unchanged. R192 is not a stable release or a new PyPI package. Earlier experimental source changes through R191 are visible in the [development branch at its pinned commit](https://github.com/mmxb88/CTXVYR/tree/cafe17b7e73af2b0cfd7be8bfb2137b8e83256b8/experimental/merkle-migration/r191). That branch is a partial source synchronization, not a self-contained installer.

## What is consolidated

R188 offline installer and operational components, R189 catalog renewal, R190 administration CLI, R191 native local Tk dashboard. Dedicated Linux identities, separate project directories, a read-only MCP broker, authenticated context, explicit restart approvals and recovery mechanisms from prior experimental lots.

## Fresh-install qualification

- Linux x86-64, CPython 3.13.5; 114 kit files verified; 41 hash-pinned wheels installed; pip check passed.
- 134 unit/regression tests, 44 CLI integration checks, 26 native Tk widget integration checks: 204 passed.
- 24 exact synthetic context rows through the official MCP SDK in the CLI test.
- GUI test uses Xvfb with TCP disabled and programmatically driven confirmation. Not human usability testing.
- Installation and CLI tests ran under a Unix-only socket guard. GUI test did not use seccomp.

Original locally qualified bundled archive (not distributed): `CTXVYR-R192-Linux-preview.zip` (10,104,701 bytes).
SHA-256: `7192624456b4c97d71b84d6f35dcb1eb75ff4b74b5c7a2e7fefd37abe24cf075`.

**Public lightweight release:** [GitHub Releases](https://github.com/mmxb88/CTXVYR-public/releases/tag/r192-linux-preview) · [Download ZIP](https://github.com/mmxb88/CTXVYR-public/releases/download/r192-linux-preview/CTXVYR-R192-distribution-preview.zip). The original bundled archive remains a local qualification artifact.

## FR — état du candidat

R192 regroupe les améliorations jusqu'à R191, incluant l'administration, le renouvellement des catalogues et l'interface graphique locale. Installation neuve réussie avec 41 paquets, 114 fichiers contrôlés et 204 tests/contrôles réussis. La variante légère est publique sur GitHub Releases ; l'archive originale incluant les dépendances tierces reste un artefact local. Le moteur MIT reste gratuit. Aucun changement au tarif du soutien facultatif.

## Limitations

Synthetic data, no real-model or new crash/reboot qualification on R192, no native Windows/macOS, no runtime systemd test, no production or independent security certification. Trusted installation, operator and dedicated Linux service UID required. Third-party wheels are omitted from the public archive. No paid placement or new commercial promise.

Created by Maher Daoud Brikci. CTXVYR application sources under MIT; third-party wheels retain their own terms.

## Lightweight distribution candidate — 2026-12-06

A separate candidate preserves the exact 12 CTXVYR wheels and original application files, omitting 29 third-party SDK wheels. The [preparation code and tests](../dist/r192-distribution) are publicly available; the lightweight archive is now published.

- Published archive: `CTXVYR-R192-distribution-preview.zip`, 372858 bytes.
- SHA-256: `4eddd6b22ed595b226138b8f592c70abebcf4b4510d4db0f45e357b12985dba6`.
- 7 local preparation tests passed, including reconstruction of all 114 original kit files with exact hashes using the retained original wheel cache. Missing, changed and extra files are refused.
- PyPI acquisition and fresh installation verified on Debian WSL2 x86-64 / CPython 3.13.5. [Evidence](https://github.com/mmxb88/CTXVYR-public/tree/71b09e80ff50436e7c0f3ea04b3abd2452009cfd/dist/r192-distribution/evidence/2026-12-06-pypi-linux-x86_64). Do not substitute newer dependencies or bypass the pinned manifest.
- All 41 original wheels contain license files. This is a metadata and notice inventory, not a complete legal or native dependency review. The lightweight candidate excludes all 29 third-party SDK wheels; CTXVYR wheels retain their MIT notices.

GitHub release metadata confirms the exact size and SHA-256; the maintainer's PC reported a successful anonymous download with matching bytes. Existing R192 qualification and public alpha downloads are unchanged. No production certification or new PyPI release.

**FR :** une variante légère de 373 Ko a été construite et testée. Elle reconstitue les 114 fichiers originaux depuis un cache exact. La publication et le téléchargement anonyme ont été confirmés ; l'acquisition PyPI et l'installation neuve ont depuis été vérifiées sous Debian WSL2 x86-64 / CPython 3.13.5.
