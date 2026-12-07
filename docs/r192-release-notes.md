# CTXVYR R192 — Linux distribution preview

**Release status:** published on 2026-12-06 at 22:38:33 UTC as a public prerelease. [Release](https://github.com/mmxb88/CTXVYR-public/releases/tag/r192-linux-preview) · [Download ZIP](https://github.com/mmxb88/CTXVYR-public/releases/download/r192-linux-preview/CTXVYR-R192-distribution-preview.zip). GitHub asset ID 842852951 reports 372858 bytes and the exact SHA-256 below. The maintainer's PC reported an anonymous HTTP 200 download with matching size and hash.

## Candidate

- File: `CTXVYR-R192-distribution-preview.zip`
- Size: 372858 bytes
- SHA-256: `4eddd6b22ed595b226138b8f592c70abebcf4b4510d4db0f45e357b12985dba6`
- Target: Linux x86-64, CPython 3.13.
- Includes administration CLI, local graphical dashboard, authenticated catalog renewal and the experimental broker and recovery components.
- Original consolidated R192 qualification: 204 checks. Separate preparation variant: 7 local tests using the exact retained wheel cache.
- [Static archive audit](../dist/r192-distribution/release-audit.json): 102 manifest entries, 12 pure-Python MIT CTXVYR wheels and 173 wheel RECORD entries verified. Targeted checks for private-key headers and common GitHub, Stripe and AWS access-token formats found no matches. This is not a comprehensive security, provenance or license audit.
- **Separate preparation assistant:** [FR/EN helper bundle](../dist/r192-distribution/assistant/README.md), 33.8 kB. Actual CLI and earlier English GUI preparation passed on Ubuntu 24.04 / CPython 3.13.18 with all 29 pinned dependencies and 114 files verified. [CLI evidence](../dist/r192-distribution/evidence/real-assistant-2026-12-07.json) · [GUI evidence](../dist/r192-distribution/evidence/real-gui-2026-12-07.json). No installation was performed by these helpers. French widgets tested locally; native Windows/macOS and production remain unqualified.

- 29 third-party wheels are omitted and must be acquired with the original pinned hashes. PyPI acquisition and fresh installation verified on Debian WSL2 x86-64 / CPython 3.13.5. [Evidence](https://github.com/mmxb88/CTXVYR-public/tree/71b09e80ff50436e7c0f3ea04b3abd2452009cfd/dist/r192-distribution/evidence/2026-12-06-pypi-linux-x86_64).

## Historical publication procedure (completed; do not repeat)

1. Use a trusted copy of the archive above. Verify its size and SHA-256 before upload.
2. Review redistribution rights and the stated limitations. Preserve the archive unchanged.
3. In [GitHub Releases](https://github.com/mmxb88/CTXVYR-public/releases/new), create a new **pre-release**, suggested tag `r192-linux-preview` (check that the tag does not already exist). Target the public documentation repository commit containing this release notice and audit. This tag identifies the distribution notice, not a reproducible source build of all twelve wheels.
4. Attach the exact ZIP and include its SHA-256 and the experimental status in the release notes. Keep the original PyPI alpha and R19 downloads available.
5. Download the published asset independently, verify its exact hash and size, then update the public README, product.json, llms.txt and site with the confirmed link. This publication has now been completed; do not create a duplicate.

No paid services, automatic PyPI publication, or claim of production certification are required. Do not upload the 10.1 MB bundled-SDK archive instead. Do not generalize the verified acquisition and subsequent offline installation to other platforms, or claim external adoption or independent security certification.

## Tested transfer helper

[Publication script](../dist/r192-distribution/publish_r192.py) · [Eight local tests](../dist/r192-distribution/test_publish_r192.py). The script pins the exact archive and documentation commit `f6ea54e403621f42a03cdad40a66383e8b8bb2e4`. It checks the release and tag inventory, creates a draft only, and verifies the downloaded bytes before an explicit separate publish operation. Both authenticated readbacks are required; independent anonymous download verification remains a separate step. The eight tests were rerun successfully on December 6, 2026 with simulated GitHub calls. The real upload has since been completed from the maintainer's PC. Do not rerun stage or publish for the existing release. Use a trusted authenticated GitHub CLI environment; never place a token in the script.

## FR

R192 est un aperçu Linux expérimental avec interface graphique locale et CLI. Le candidat léger préserve les composants CTXVYR et omet les dépendances tierces. Les vérifications statiques de l'archive ont réussi, le téléchargement public a été confirmé ; Acquisition PyPI et installation neuve vérifiées sous Debian WSL2 x86-64 / CPython 3.13.5. Le moteur MIT demeure gratuit ; aucun changement au soutien facultatif.

[Qualification et limitations](r192-preview.md) · [Préparation et tests](../dist/r192-distribution)
