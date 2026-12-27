# CTXVYR Cloud Pilot · ChatGPT · 2026-12-27

**FR** — Essai privé en lecture seule, réservé au propriétaire sur données fictives. Le connecteur CTXVYR Cloud Pilot a appelé le moteur distant via Cloudflare Workers et Durable Objects sans passer par le tunnel du poste local. Le service ouvre automatiquement une nouvelle fenêtre de 24 heures à 07 h 15 UTC. Les autorisations précédentes expirent. Une reconnexion peut être nécessaire. Limite de 100 requêtes POST authentifiées vers le moteur par fenêtre, initialisation comprise. Le connecteur historique CTXVYR est distinct.

**EN** — Owner-only, read-only test on fictional data. CTXVYR Cloud Pilot called the remote engine via Cloudflare Workers and Durable Objects without the local tunnel. Daily windows rotate at 07:15 UTC. Previous grants expire and sign-in may be required again. The owner has 100 authenticated engine POSTs per window including initialization. The legacy CTXVYR connector is separate.

[Gateway logic and tests / Code de la passerelle et tests](../cloud/owner-window.cjs) · `node cloud/owner-window.cjs`

365 simulated daily transitions. The first live rollover is still pending. Full gateway SHA-256: `665e37b4a45494f51db3fa9c981c57ed619fd349c2260f904a1b7bfc26f905af`

365 changements de journée simulés. Le premier changement réel reste à observer.

## verify_manifest_claims · LA-703

| Date | Claim / Affirmation | Verdict | Source |
|---|---|---|---|
| 2036-02-29 | crates = 19, hours = 2 | SUPPORTED (both / les deux) | proof-LA-703-1 |
| 2036-02-29 | crates = 20 | CONTRADICTED (19) | proof-LA-703-1 |
| 2036-02-26 | crates = 19, hours = 2 | DATA_ABSENT | — |

Evidence SHA-256 / Empreinte de la preuve : `d6be473733f641153d51c6fef0f76a3c1e47720f30a0ba3dc339a7046ac56f07`

No public signup, production availability, Claude or Gemini validation is implied by these results.

Ces résultats ne valident ni l’accès public, ni la production, ni Claude ou Gemini.
