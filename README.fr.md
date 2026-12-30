<p align="center"><img src="assets/readme/brand/hero.svg" width="100%" alt="CTXVYR — Contexte fiable pour les agents IA"></p>

<p align="center"><strong>Mémoire de projet. Contexte traçable. Agents IA plus fiables.</strong></p>
<p align="center"><a href="https://ctxvyr-engine.maherdaoudbricki.workers.dev/">Site officiel</a> · <a href="https://ctxvyr-mcp.maherdaoudbricki.workers.dev/studio/">Studio interactif</a> · <a href="https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2">Démonstration MCP v2</a> · <a href="README.md">English</a> · <a href="docs/product-capabilities.md">Documentation scientifique</a></p>

# CTXVYR — Infrastructure de contexte et de fiabilité pour agents IA

**CTXVYR est un moteur Model Context Protocol (MCP) conçu pour fournir aux assistants IA un contexte de projet structuré, limité et vérifiable.** Il préserve les objectifs et contraintes, compare les affirmations structurées, examine les dépendances et signale les répétitions ou les conclusions non étayées.

Il ne remplace pas le modèle IA : il lui fournit un **état de projet explicite** et des diagnostics. Il ne prouve pas qu'une action réelle a été exécutée uniquement parce qu'un agent le déclare.

> **Disponibilité :** une bêta publique Cloudflare, sans compte, propose **cinq outils MCP v2 en lecture seule**. Une préversion Python locale MIT fournit **quatre outils distincts**. La mémoire privée Cloudflare D1, les consentements OAuth et les contrôles d'accès sont en développement avancé et en qualification propriétaire, sans accès public général garanti.

**Qualification du 28 décembre :** le moteur complet a réussi 247 contrôles et 24/24 appels dans un environnement Cloudflare fermé avec des organisations fictives. [Périmètre, mesures et limites](docs/cloud-qualification-2026-12-28.md). La bêta publique V2 à cinq outils est distincte ; aucune disponibilité commerciale générale n’est annoncée.

**Qualification propriétaire du 29 décembre :** la connexion GitHub réelle, un abonnement d’essai Stripe **Test** avec facture à zéro, la réception de l’événement Checkout signé (HTTP 200 après correction vérifiée) et l’enregistrement d’un premier espace ont été observés. Une qualification Cloudflare fermée distincte a également validé la reprise signée du même espace sans remise à zéro des quotas. La fenêtre propriétaire a été fermée ; la révocation des droits commerciaux et l’exploitation multi-utilisateurs restent à qualifier. Aucun paiement réel ni droit public accordé.

**Qualification MCP propriétaire du 30 décembre :** le moteur Cloudflare privé authentifié a désormais retourné des réponses réelles pour **ses 10 outils de lecture découverts sur 10**, au cumul de fenêtres de qualification ChatGPT contrôlées. Ils couvrent les six modules de fiabilité et quatre lectures d’espace et d’usage. Après identification du plafond de requêtes réservé aux essais dans le journal durable, une continuation ponctuelle, signée et bornée a préservé l’historique et les limites mensuelles. Le dernier essai ChatGPT natif a réussi ses trois appels sans HTTP 429 : budget, optimiseur de contexte (1 705 / 4 096 octets) et auditeur de complétion (verdict `NOT_CONFIRMED` approprié pour une révision fictive non étayée). Les services temporaires et accès de test ont été fermés. [Périmètre et limites](docs/cloud-owner-qualification-2026-12-30.md). Il ne s’agit ni d’une qualification commerciale réelle des 24 outils, ni d'une disponibilité publique.

**Performances locales du candidat privé (29 décembre) :** accélération de la vérification des affirmations et du contrôle de stagnation sur journaux fictifs, à résultats identiques. [Mesures et limites](docs/local-engine-performance-2026-12-29.md). La bêta publique reste inchangée.

Le dernier essai Cloudflare fermé à treize rôles, sur le moteur exact sans instrumentation, a réussi **324/324 contrôles, les 11 étapes du cycle et 24/24 appels moteur chronométrés** entre deux organisations fictives. Il a exercé les six modules, 13 outils annoncés, le consentement et l’isolation D1, les renouvellements signés fictifs, l’annulation, la déconnexion et le refus des jetons OAuth révoqués. Les ressources temporaires ont toutes été retirées. Les refus intermittents HTTP 401/403 antérieurs restent documentés ; ils ne se sont pas reproduits dans cet essai. Les vrais fournisseurs d’identité, Stripe Test et les clients MCP externes restent à qualifier séparément ; aucun paiement client ni ouverture commerciale n’est annoncé.

**Vérification publique V2 (28 décembre, 23 h 42 UTC) :** le contrôle navigateur du serveur public déployé a réussi les 12 vérifications, couvrant les cinq outils consultatifs réels, les estimations tokens/coûts, le budget minimal, le comptage fournisseur désactivé et les deux alias V2. [Relancer le même contrôle sur données fictives](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2). Il s’agit d’un appel réel navigateur-vers-cloud. Un essai indépendant ultérieur, réalisé par le mainteneur avec le SDK Python MCP 1.29.0, a exécuté les cinq outils sur les deux alias V2 (10/10). Claude Code et Gemini CLI ont chacun effectué cinq appels publics réels, avec décisions de modèle scriptées localement (pas de raisonnement de modèle hébergé) ; les captures décodées concordent lors d’un rejeu hors ligne séparé. Le refus antérieur HTTP 403/1010 ne s’est pas reproduit pendant cet essai, mais sa cause reste inconnue. Ces résultats concernent la bêta publique anonyme ; la qualification ChatGPT authentifiée distincte du 30 décembre couvre désormais dix outils de lecture, sans accès public. Les écritures authentifiées, la vérification positive de complétion avec des sources réelles et la qualification commerciale interclients restent ouvertes.

## Découvrir le produit

| Accès | Utilité | Statut |
| --- | --- | --- |
| [Studio CTXVYR](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/studio/) | Préparer un contexte et estimer le budget en tokens et USD | Bêta publique |
| [Démonstration MCP v2](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2) | Tester les cinq outils avec des données fictives | Bêta publique |
| [Connexion MCP distante](docs/mcp-v2.md) | Ajouter le moteur à un client compatible Streamable HTTP | Bêta publique |
| [Installation locale](docs/installation.md) | Utiliser la version Python stdio | Préversion MIT |
| [Architecture et résultats](docs/product-capabilities.md) | Examiner les méthodes, preuves et limites | Documentation |

**Confidentialité :** n'envoyez aucune donnée personnelle, aucun secret ni document confidentiel à la bêta anonyme. Son journal est temporaire et ne constitue pas une mémoire persistante.

## Ce que CTXVYR apporte

| Fonction | Résultat attendu | Disponibilité |
| --- | --- | --- |
| **Context Optimizer** | Conserver l'objectif et les contraintes, sélectionner les notes facultatives sous budget | Public v2 |
| **Claim Comparison** | Détecter les désaccords entre affirmations structurées | Public v2 |
| **Task Review** | Détecter dépendances manquantes, cycles et complétions sans preuve déclarée | Public v2 |
| **Loop Diagnostics** | Repérer les motifs d'actions répétées | Public v2 |
| **Project Audit** | Regrouper les trois diagnostics sur un état cohérent | Public v2 |
| **Agent Memory** | Mémoriser et récupérer les révisions de projet sous identité et consentement | Privé, en qualification |
| **Agent Handoff** | Reprendre une tâche depuis ses révisions, dépendances et preuves | Pilote local / recherche |
| **Evidence Controls** | Refuser un contexte critique incomplet ou non autorisé | Recherche / qualification privée |

<img src="assets/readme/brand/lifecycle.svg" width="100%" alt="Cycle de vie CTXVYR : état, sélection de contexte et contrôle des preuves">

## Architecture cloud

```text
Assistant IA / client MCP
          |
          v
Passerelle MCP Cloudflare
          |
          +--> Bêta publique : contexte + diagnostics
          |       - budgets estimés tokens / USD
          |       - contradictions, dépendances, boucles
          |       - refus explicites si nécessaire
          |
          +--> Espace privé (qualification)
                  - identité OAuth et consentement lié à la session
                  - contrôle d'appartenance et quotas
                  - mémoire de projet Cloudflare D1
```

La présence du code privé et de tests sur le compte propriétaire **ne signifie pas** une disponibilité commerciale. Les autorisations d'accès aux données restent distinctes du droit d'exécuter des actions.

## Performances démontrées

Résultats **rapportés par le mainteneur**, obtenus dans des protocoles distincts sur données synthétiques. Il ne s'agit ni de garanties universelles ni de niveaux de service certifiés.

| Mesure | Résultat observé | Périmètre |
| --- | --- | --- |
| **Réduction du contexte** | **63 à 77 % d'octets en moins** | 84 cas synthétiques, budget de 4 096 octets ; aucun appel de modèle |
| **Réponses exactes acceptées** | **24/24 contre 4/24** | Expérience comparative de 24 cas par groupe avec SmolLM2-360M et résolution déterministe |
| **Tokens d'entrée** | **5 241 → 2 674 (−49,0 %)** | Même expérience contrôlée ; pas une économie client garantie |
| **Recherche indexée** | **224 lignes exactes sur 24 requêtes SDK** | Index expérimental de 1 million d'éléments synthétiques |
| **Latence médiane** | **4,69 ms** | Requêtes locales acceptées ; hors réseau, indexation et modèle IA |
| **Parcours d'utilisation** | **12/12 scénarios rejoués** | Six secteurs, français/anglais, cloud fermé et navigateur local |
| **Reprise cloud propriétaire** | **1 110 / 1 300 octets** | Un appel réussi via le connecteur ChatGPT propriétaire après correction des quotas |

**Attention :** les octets ne sont pas des tokens. Le budget USD de Studio est une estimation de coût d'entrée, pas une limite de facturation du fournisseur. La latence locale n'est pas celle de l'agent complet.

[Protocoles et limites](docs/agent-reliability-2026-12-27.md) · [Expérience contrôlée](https://github.com/mmxb88/CTXVYR/blob/fec97edb17304f6d1e0daaace903b040ad57bfbb/experiments/a7-r5/paired-holdout/r66-complete-result.json) · [Recherche indexée](https://github.com/mmxb88/CTXVYR/blob/fec97edb17304f6d1e0daaace903b040ad57bfbb/experiments/a7-r5/adaptive-mcp-r121/r121-million-autonomous-result.json) · [Qualification cloud](docs/cloud-mcp-reliability-2026-12-27.md)

## Comment l'utiliser

### 1. Sans installation

Ouvrez [Studio](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/studio/), saisissez un **projet fictif**, son objectif, ses contraintes et des notes facultatives. Définissez un budget en tokens et USD. Examinez les notes retenues, les exclusions et les estimations. Testez ensuite les [diagnostics MCP v2](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2).

**Comparer les révisions localement :** sélectionnez un ancien projet JSON exporté pour comparer l'objectif, la tâche, la langue, les budgets, les notes ajoutées/retirées et leur ordre. Aucune application automatique, transmission, mémoire cloud ou preuve indépendante de complétion ; l'export de la comparaison reste à votre initiative.

### 2. Depuis un client MCP distant

Dans un client compatible **Streamable HTTP**, ajoutez cette adresse :

```text
https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2/mcp
```

Exemple d'arguments de l'outil `build_project_context` :

```json
{
  "project": "Atlas",
  "objective": "Publier un site de documentation",
  "constraints": ["Aucun service payant", "Français et anglais"],
  "notes": ["Prévoir une navigation simple"],
  "language": "fr",
  "max_tokens": 1000,
  "max_usd": 0.01
}
```

Le moteur peut refuser une demande si les contraintes essentielles ne tiennent pas dans le budget. Ne relevez pas silencieusement ce budget. L'ancien endpoint `/mcp` utilise un budget en octets, distinct de `/v2/mcp`.

[Schémas, cinq outils, erreurs et limites](docs/mcp-v2.md)

### 3. En local

```sh
uvx ctxvyr==0.1.0a6.post4 mcp
```

Cette préversion MIT locale expose `audit`, `describe`, `inspect` et `lookup` via stdio ; elle n'inclut pas les cinq outils cloud v2 ni la mémoire privée.

[Guide d'installation](docs/installation.md) · [Codex CLI](docs/codex-post4.md) · [Cline](docs/cline-post4.md) · [Version GitHub](https://github.com/mmxb88/CTXVYR-public/releases/tag/v0.1.0a6.post4)

## Feuille de route

| Étape | Priorité | Condition de validation |
| --- | --- | --- |
| **Bêta publique** | Contexte sous budget, diagnostics et démonstrations | Stabilité, documentation, tests reproductibles |
| **Espace privé** | Finaliser la mémoire D1, OAuth, consentement, reprise et isolation | Essais multi-utilisateurs, révocation et sécurité de bout en bout |
| **Fiabilité des agents** | Audit des preuves, diagnostic des boucles et reprise contrôlée | Refus sûrs, traçabilité et fraîcheur des dépendances |
| **Produit commercial** | Onboarding, administration, intégrations et facturation | Validation de production, utilisateurs externes, support et métriques opérationnelles |

La feuille de route n'est pas une promesse de date. Les essais Stripe Test ne constituent pas une facturation commerciale en service.

## Documentation technique

[Architecture](docs/architecture.md) · [Sécurité](docs/security.md) · [MCP v2](docs/mcp-v2.md) · [Capacités scientifiques](docs/product-capabilities.md) · [Fiabilité cloud](docs/cloud-mcp-reliability-2026-12-27.md) · [Méthodes d'évaluation](docs/agent-reliability-2026-12-27.md)

## Référencement

[![Listed on FreeMCP](https://freemcp.in/badges/listed.svg)](https://freemcp.in/servers/mmxb88-ctxvyr-public)
[![AllMCPs listing badge](https://allmcps.com/api/badge/ctxvyr)](https://allmcps.com/mcp/ctxvyr?verify=a7e59575-a087-4c40-a0d4-5e091821495c)
[![M8ven Score](https://m8ven.ai/badge/mcp/mmxb88/ctxvyr-public)](https://m8ven.ai/mcp/mmxb88/ctxvyr-public?s=readme)
[![Listed on getmcpindex](https://getmcpindex.com/badge/listed/io-github-mmxb88-ctxvyr.svg)](https://getmcpindex.com/s/io-github-mmxb88-ctxvyr)
[![VerifyMCP trust score for CTXVYR](https://verifymcp.io/badge/mmxb88-ctxvyr/ctxvyr.svg)](https://verifymcp.io/servers/mmxb88-ctxvyr/ctxvyr)

[Registre MCP](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.mmxb88%2Fctxvyr/versions/0.1.0a6.post4) · [PyPI](https://pypi.org/project/ctxvyr/) · [Product Hunt](https://www.producthunt.com/posts/ctxvyr) · [FreeMCP](https://freemcp.in/servers/mmxb88-ctxvyr-public) · [VerifyMCP](https://verifymcp.io/servers/mmxb88-ctxvyr/ctxvyr) · [Toolpulse](https://toolpulse.avanciq.com/servers/p/119/)

Ces référencements ne sont ni des audits de sécurité indépendants ni des certificats de disponibilité cloud.

---

<p align="center"><strong>CTXVYR</strong> · Maher Daoud Brikci · © 2026 · <a href="LICENSE">Préversion locale sous licence MIT</a></p>
