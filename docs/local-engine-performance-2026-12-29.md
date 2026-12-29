# CTXVYR — private engine performance / performances du moteur privé
**2026-12-29 · local candidate research, not a public service release**

CTXVYR is testing ways to reduce repeated work during agent continuity, completion auditing, evidence review and loop detection, without changing the conclusions. These are deterministic fictional journal workloads executed with a local CPU and SQLite. The first three measurements concern projections over recovered snapshots; the fourth includes the SQLite read transaction. None measures Cloudflare request latency, production capacity, customer experience, model tokens or financial savings.

| Qualified local operation | Workload | Before → candidate | Independent repeat |
|---|---|---:|---:|
| Verify exact claim evidence | 256 claims, shared 128-record evidence chain | 22.18 → 5.82 ms | 21.53 → 5.99 ms |
| Diagnose repeated attempts | 128 receipts, 1,024 unrelated notes | 790.18 → 13.61 ms | 1,133.05 → 21.27 ms |
| Build context under exact byte budget | 256 optional entries, shared 128-record evidence chain | 36.24 → 8.39 ms | 32.74 → 8.31 ms |
| Retrieve exact keys with shared evidence | 256 requested keys, shared 128-record evidence chain | 62.82 → 22.81 ms | 59.94 → 30.34 ms |

For the first workload, 13 alternating old/new CPU measurements per size and repeat; for the second, 9; for the third, 11; for the fourth, 9. All include canonical output serialization. The candidates preserve exact output and evidence failures; 300, 144, 1,512 and 1,008 whole canonical comparisons respectively ran on real local SQLite journals with time visibility, expiry, supersession and explicit refusal tests. Separate local MCP SDK 1.29.0 fixture replays each produced identical results: 42 native reads, seven native writes, one context plan, six memory reads and five discoveries, with no leftover session registries. Authentication and commercial inputs in those fixtures are fictional.

These timings depend on the benchmark shape and host. They do not imply the same speedup on unrelated workloads, do not measure production under load, and do not replace real identity, subscription, consent, revocation or client qualification. The public beta remains unchanged. No customer payment or entitlement is claimed.

---

## Français

**Recherche locale du 29 décembre 2026, pas une nouvelle version publique.**

Le candidat diminue le travail répété dans la vérification des affirmations, la détection de stagnation, la construction du contexte et la récupération ciblée, tout en maintenant les verdicts, les preuves et les refus. Sur les journaux fictifs indiqués ci-dessus, la vérification passe de 22,18 à 5,82 ms (rejeu indépendant : 21,53 à 5,99 ms), et le contrôle de 128 tentatives avec 1 024 notes non pertinentes passe de 790,18 à 13,61 ms (rejeu : 1 133,05 à 21,27 ms). La construction du contexte sous budget exact, avec 256 entrées optionnelles et une chaîne partagée de 128 preuves, passe de 36,24 à 8,39 ms (rejeu : 32,74 à 8,31 ms). La récupération ciblée de 256 clés partageant une chaîne de 128 preuves passe de 62,82 à 22,81 ms (rejeu : 59,94 à 30,34 ms), lecture SQLite comprise. Toutes les mesures CPU incluent la sérialisation de la réponse; les trois premières portent sur le journal déjà récupéré. Les 300, 144, 1 512 et 1 008 comparaisons exactes et les rejeux locaux du SDK MCP ont réussi.

Les gains dépendent de la charge et du matériel ; aucune extrapolation vers les délais Cloudflare, les coûts ou la qualité client. La bêta publique n'a pas changé ; l'authentification réelle, les droits, la révocation et les clients MCP restent à qualifier dans le périmètre commercial.

[Qualification cloud distincte](cloud-qualification-2026-12-28.md) · [Capacités actuelles et limites](product-capabilities.md)
