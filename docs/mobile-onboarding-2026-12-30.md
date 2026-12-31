# Mobile onboarding and language continuity — 30 December 2026

Base: eb8f966bf04cbacb5ec9bf98b940bb1a85f5b872 (Codex PR #9).

Native Chrome 159 on Windows: the live FR and EN storefronts returned HTTP 200 at 390×844 touch emulation; FR also at 320×720, and EN at 1440×900. No horizontal overflow. Both connection anchors reached the public five-tool endpoint instructions. Both Studio links returned HTTP 200 without overflow, but the EN storefront opened Studio in French when the browser language was French. This was observed on the deployed site, not inferred from source.

Fix: both storefronts pass their explicit FR/EN choice to Studio. Studio accepts only those two values and falls back to the browser language otherwise. The UI script URL is versioned to avoid stale cached JS. No MCP protocol, limits, auth, billing or private memory changes.

Local candidate: both actual Chrome touch-emulated journeys now preserve the page language; the test served the exact bundled Worker sources on loopback, rewriting only the Studio destination origin for isolation. 35 Node tests passed (site, protocol, Studio route and comparison suites); the new locale test covers six combinations. Both embed checks passed after normalizing the isolated Windows checkout's CRLF to repository LF. Initial console output failed on Windows encoding after the live test recorded its receipt; rerun with UTF-8 succeeded. Initial local browser selector was corrected and rerun successfully.

[Receipt](evidence/mobile-onboarding-2026-12-30.json). No sign-in, payment, physical phone, hosted assistant registration or authenticated commercial access was tested. This candidate was not deployed at the time of these observations.

## FR
La vitrine publique a été vérifiée sur Chrome en émulation tactile. Le passage de la vitrine anglaise à Studio perdait la langue sélectionnée. Le candidat corrige ce défaut sans modifier le moteur, ses quotas ni les accès privés. Les deux parcours locaux et les 35 tests passent. La qualification sur téléphone physique et la vérification après déploiement restent distinctes.
