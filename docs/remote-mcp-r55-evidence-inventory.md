# R55 — Inventaire vérifiable du candidat MCP distant

Date de revue : 2026-12-26. **Inventaire documentaire uniquement : aucune exécution R55 ni admission production.**

## Références contrôlées

- Dépôt : `mmxb88/CTXVYR-public`.
- Point de départ exact : `9391176f1db3658abfabb7eb9734833b11fd2ba5` (`review/remote-mcp-r51-approval-introspection` au moment de l'audit).
- Branche de revue : `review/remote-mcp-r55-evidence-inventory`.
- `main` observée : `ff0bc8f8061afaf9917d793119a4b60c11effdea`.
- Dépôt vitrine `mmxb88/CTXVYR`, `main` observée : `7977e1a356a80f1012c18f4330c1b27eca8ef2bf`.
- Issue de suivi : https://github.com/mmxb88/CTXVYR-public/issues/4

## Preuves disponibles dans le code (non réexécutées lors de cette revue)

- `experimental/remote-mcp-r33/test_r52_browser_introspection.py` : un serveur HTTPS loopback est lancé via uvicorn ; les appels OAuth du fournisseur sont simulés via `httpx.MockTransport`. Deux méthodes de test vérifient la révocation et le refus en cas de panne/réponse malformée, avec invariance du journal.
- `experimental/remote-mcp-r33/test_r54_staging.py` : précontrôle du certificat et de la configuration ; le test distingue explicitement `PREFLIGHT_ONLY` de la mise en service et vérifie que les indicateurs d'admission restent faux.
- `.github/workflows/remote-mcp-r51.yml` : déclencheur `push` limité à la branche `review/remote-mcp-r51-approval-introspection` et à certains chemins ; tests R50–R54 référencés. Sa présence n'établit **pas** qu'une exécution récente a réussi.
- `docs/cloud-qualification.md` sur `main` : document ancien, mis à jour le 2026-12-07, explicitement non-certifiant ; ne doit pas être traité comme l'état exhaustif des branches expérimentales.

## Limites et contrôles suivants

1. Relever le dernier run du workflow candidat, son SHA, sa conclusion, ses jobs et ses artefacts ; ne pas attribuer le succès d'un autre workflow à ce candidat.
2. Exécuter sur un SHA figé des cas négatifs HTTP/MCP : absence de jeton, signature invalide, expiration, séparation des organisations, panne IdP, révocation de droit ; publier les verdicts individuels assainis.
3. Distinguer rigoureusement HTTPS loopback réel, fournisseur OAuth simulé et fournisseur OAuth distant réel.
4. Vérifier le transport distant depuis un client MCP indépendant, le domaine/TLS public, la persistance et la reprise ; aucun de ces points n'est certifié par ce document.
5. Ne pas fusionner, déployer publiquement, activer la facturation ni annoncer une admission production sans autorisation et preuves correspondantes.

## Critère de clôture R55

Cet inventaire est clos uniquement après commit et relecture du fichier à son SHA. Il ne clôt **pas** l'issue R52 de qualification technique.
