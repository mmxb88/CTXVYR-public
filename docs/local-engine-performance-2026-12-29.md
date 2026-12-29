# CTXVYR — private engine performance / performances du moteur privé
**2026-12-29 · local candidate research, not a public service release**

CTXVYR is testing ways to reduce repeated work during agent continuity, completion auditing, evidence review and loop detection, without changing the conclusions. These are deterministic fictional journal workloads executed with a local CPU and SQLite. Measurements concern the projection over a recovered snapshot, not Cloudflare request latency, production capacity, customer experience, model tokens or financial savings.

| Qualified local operation | Workload | Before → candidate | Independent repeat |
|---|---|---:|---:|
| Verify exact claim evidence | 256 claims, shared 128-record evidence chain | 22.18 → 5.82 ms | 21.53 → 5.99 ms |
| Diagnose repeated attempts | 128 receipts, 1,024 unrelated notes | 790.18 → 13.61 ms | 1,133.05 → 21.27 ms |

For the first workload, 13 alternating old/new CPU measurements per size and repeat; for the second, 9. Both include canonical output serialization. The candidates preserve exact output and evidence failures; 300 and 144 whole canonical comparisons respectively ran on real local SQLite journals with time visibility, expiry, supersession and explicit refusal tests. Separate local MCP SDK 1.29.0 fixture replays each produced identical results: 42 native reads, seven native writes, one context plan, six memory reads and five discoveries, with no leftover session registries. Authentication and commercial inputs in those fixtures are fictional.

These timings depend on the benchmark shape and host. They do not imply the same speedup on unrelated workloads, do not measure production under load, and do not replace real identity, subscription, consent, revocation or client qualification. The public beta remains unchanged. No customer payment or entitlement is claimed.

---

## Français

**Recherche locale du 29 décembre 2026, pas une nouvelle version publique.**

Le candidat diminue le travail répété dans la vérification des affirmations et la détection de stagnation, tout en maintenant les verdicts, les preuves et les refus. Sur les journaux fictifs indiqués ci-dessus, la vérification passe de 22,18 à 5,82 ms (rejeu indépendant : 21,53 à 5,99 ms), et le contrôle de 128 tentatives avec 1 024 notes non pertinentes passe de 790,18 à 13,61 ms (rejeu : 1 133,05 à 21,27 ms). Ces mesures CPU incluent la sérialisation de la réponse, après récupération du journal. Les 300 et 144 comparaisons exactes et les rejeux locaux du SDK MCP ont réussi.

Les gains dépendent de la charge et du matériel ; aucune extrapolation vers les délais Cloudflare, les coûts ou la qualité client. La bêta publique n'a pas changé ; l'authentification réelle, les droits, la révocation et les clients MCP restent à qualifier dans le périmètre commercial.

[Qualification cloud distincte](cloud-qualification-2026-12-28.md) · [Capacités actuelles et limites](product-capabilities.md)
