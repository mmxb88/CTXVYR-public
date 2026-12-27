<p align="center"><img src="assets/readme/brand/hero.svg" width="100%" alt="CTXVYR — Un état de projet fiable pour l’IA"></p>

<p align="center"><a href="https://ctxvyr-engine.maherdaoudbricki.workers.dev">Site officiel</a> · <a href="https://ctxvyr-mcp.maherdaoudbricki.workers.dev/studio">Essayer l’atelier de contexte</a> · <a href="README.md">English</a> · <a href="docs/product-capabilities.md">Recherche et architecture</a> · <a href="docs/installation.md">Développeurs</a></p>

# CTXVYR — Plateforme de fiabilité des agents IA

**[Cinq outils MCP v2](docs/mcp-v2.md)** — Préparez un contexte, comparez des affirmations, repérez les dépendances bloquées et les actions répétées ou lancez un audit combiné. [Tester sur Cloudflare](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2?v=6).

**[MCP v2 en bêta publique](docs/mcp-v2.md)** — Le serveur applique les limites estimées en tokens et en USD au texte à copier. [Tester le moteur sur Cloudflare](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/v2).

**[Planifier un budget dans Studio](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/studio/?v=4)** — Fixez une limite de tokens et un montant en USD par demande. Studio estime le texte à copier, instruction comprise, et retire des notes facultatives si nécessaire. Le tarif de référence et le volume mensuel servent à simuler le coût des entrées API. Le décompte local est approximatif et commun aux modèles. Les réponses, outils, abonnements et historiques sont exclus. Le serveur MCP conserve son paramètre `budget_bytes`.

Un assistant IA raisonne à partir d'une conversation. **CTXVYR lui fournit un état de projet structuré sur lequel s'appuyer.** Son objectif : préserver les instructions essentielles entre sessions, réduire le contexte redondant, identifier les affirmations non étayées et reprendre le travail sans considérer les tâches inachevées comme terminées.


## Essayer CTXVYR sans compte

[Tester le moteur public](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/) · [Confidentialité](https://ctxvyr-mcp.maherdaoudbricki.workers.dev/privacy) · [Code Python](cloud/native/)

Dans un client MCP compatible, ajoutez **CTXVYR** comme serveur HTTP distant sans authentification. Utilisez uniquement des données non sensibles.

`https://ctxvyr-mcp.maherdaoudbricki.workers.dev/mcp`

Demandez à `build_project_context` de conserver l’objectif et les contraintes d’un projet dans un budget en octets. Les notes sont facultatives. Le journal est temporaire. Cette bêta publique ne donne aucun accès aux données du propriétaire. L’ajout manuel est distinct de la publication en annuaire.

## Six modules en développement

- **Agent Memory** — Mémoire durable des objectifs, contraintes, décisions et preuves.
- **Agent Handoff** — Reprise vérifiable à partir de révisions et de dépendances enregistrées.
- **Completion Auditor** — Distingue travail confirmé, échoué, obsolète et non confirmé.
- **Agent Watchdog** — Diagnostic des répétitions et de la stagnation à partir des tentatives enregistrées ; aucune interruption automatique.
- **Context Optimizer** — Sélectionne le contexte sous budget ; un candidat privé refuse la transmission si des preuves requises manquent.
- **Evidence & Claim Verification** — Vérifie les affirmations structurées face aux preuves ; s’abstient quand elles sont insuffisantes.

Les modules avancés sont distincts des quatre outils de la préversion locale. Qualification fermée ne signifie pas accès public.

## Dernière qualification — 27 décembre 2026

12 parcours sur données fictives, en français et en anglais, dans six secteurs, exécutés dans un cloud fermé ; 36 empreintes de résultats concordantes et six refus attendus. Les 12 parcours ont aussi été rejoués dans un navigateur local. Dans une expérience distincte (84 cas), à 4 096 octets, le moteur a conservé les éléments requis avec 63–77 % d’octets en moins que le contexte de référence. Un adaptateur privé a accepté 38 cas et refusé 46 cas incomplets ou trop contraints, sans transmettre de contexte incomplet. Ce ne sont ni des économies de tokens ou de coûts mesurés chez un client, ni une qualification de production.

[Methods and limitations / Méthode et limites](docs/agent-reliability-2026-12-27.md)

[Fiabilité MCP Cloud — correction vérifiée, mémoire privée et limites](docs/cloud-mcp-reliability-2026-12-27.md)


## Pilote de reprise des pull requests GitHub

Quand un collègue reprend une PR après un nouveau commit, CTXVYR Handoff affiche la révision précédente et les résultats de CI disponibles sur la révision actuelle. Cette préversion MCP gratuite utilise un journal local partagé sur un même poste. Nous cherchons trois équipes pour mesurer le temps de reprise et la justesse des décisions. [Participer au pilote](https://github.com/mmxb88/CTXVYR-MCP-Local/blob/main/handoff/PILOTE.md).

## Pourquoi CTXVYR

| Problème | Approche CTXVYR |
| --- | --- |
| Des instructions essentielles disparaissent | Préserver objectifs, contraintes et preuves nécessaires ; refuser un budget insuffisant. |
| L'historique répétitif consomme des tokens | Sélection déterministe des connaissances pertinentes sous limites explicites. |
| L'IA confond hypothèses et faits | Suivre provenance, révisions, expiration et contradictions structurées. |
| Une tâche est déclarée terminée sans preuve | Exiger des preuves et révisions de dépendances pour les tâches structurées ; signaler une complétion devenue obsolète. |
| L'assistant répète des tentatives infructueuses | Diagnostiquer les cycles et la stagnation à partir des tentatives enregistrées. |

<img src="assets/readme/brand/lifecycle.svg" width="100%" alt="Intelligence du contexte : état du projet, sélection, vérification des preuves">

## Au-delà de la mémoire

La recherche CTXVYR associe **optimisation du contexte, intégrité cognitive et récupération contrôlée**. Son validateur expérimental compare les réponses structurées du modèle aux valeurs exactes du journal et refuse les valeurs incorrectes, manquantes ou dupliquées plutôt que de les corriger silencieusement. Le planificateur adaptatif étudie les requêtes complexes sous budget ; la récupération segmentée authentifiée étudie l'accès vérifiable aux connaissances à grande échelle.

## Résultats de recherche significatifs

| | Contexte brut | Contexte résolu |
| --- | ---: | ---: |
| Réponses correctes acceptées | 4/24 | **24/24** |
| Réponses incorrectes acceptées | 20/24 | **0/24** |
| Tokens d'entrée | 5 241 | **2 674 (−49,0 %) ** |

[Expérience contrôlée R66](https://github.com/mmxb88/CTXVYR/blob/fec97edb17304f6d1e0daaace903b040ad57bfbb/experiments/a7-r5/paired-holdout/r66-complete-result.json) : 24 cas synthétiques par groupe, un modèle local réel SmolLM2-360M, quatre domaines. Le contexte résolu inclut une résolution déterministe. Résultats propres à l'expérience, pas une garantie générale ni un benchmark Cloud.

Une [recherche distincte sur la récupération authentifiée](https://github.com/mmxb88/CTXVYR/blob/fec97edb17304f6d1e0daaace903b040ad57bfbb/experiments/a7-r5/adaptive-mcp-r121/r121-million-autonomous-result.json) a porté sur **1 million de feuilles synthétiques indexées** : 224 lignes exactes pour 24 requêtes SDK officielles, médiane annoncée de **4,69 ms** pour les requêtes locales acceptées. Aucun appel de modèle ; hors construction de l'index et requêtes refusées. Ce n'est pas une latence globale d'assistant ou du Cloud.

[Méthodes, code et limites](docs/product-capabilities.md)

## Une couche de contexte pour les usages IA

- **Recherche :** distinguer les hypothèses des faits étayés et conserver les preuves.
- **Ingénierie :** maintenir les contraintes, dépendances et progrès vérifiés entre sessions.
- **Agents IA :** récupérer uniquement le contexte autorisé et séparer les données de l'autorisation d'agir.

Le candidat de recherche Cloud MCP, indépendant des modèles, étend la récupération par projet à la construction de contexte structuré, au suivi de progression, au diagnostic des boucles, à la reprise de projet, à la vérification des réponses, à la planification des ressources et aux propositions d'ingestion non persistantes nécessitant une approbation distincte. Le [kit de qualification R37 épinglé](https://github.com/mmxb88/CTXVYR-public/blob/aceccc4236247d43d6d73f4b7f20c4c49bb8a240/experimental/remote-mcp-r37/README.md) cible douze outils MCP avec isolation des comptes ; ce kit a été qualifié localement sur données synthétiques ; les essais Cloud fermés plus récents sont distincts d’un service public. Écosystèmes visés : ChatGPT, Claude, Gemini, Qwen, DeepSeek, Kimi, GLM et ERNIE.

**Disponibilité :** le [paquet local MIT gratuit](docs/installation.md) fonctionne via stdio. Les guides [Codex CLI](docs/codex-post4.md) et [Cline](docs/cline-post4.md) décrivent les configurations réellement testées. Le connecteur hébergé et les prototypes de recherche avancés ne font pas partie de cette version.

### Démarrer le MCP local

**La version `0.1.0a6.post4`** est une préversion MIT de MCP en local via stdio, avec quatre outils (`audit`, `describe`, `inspect`, `lookup`). Essaie-la avec les données fictives intégrées, sans compte ni fichier de session.

```sh
uvx ctxvyr==0.1.0a6.post4 mcp
```

[Configurer Codex CLI en local (Debian WSL2, quatre outils testés)](docs/codex-post4.md)

**Choisis ton installation :** [kit Windows/Linux](https://github.com/mmxb88/CTXVYR-public/releases/tag/kit-local-post4-r125) · [Apple Silicon : roue Python testée](docs/installation.md#macos-apple-silicon) · [Cline : Windows + Debian WSL2](docs/cline-post4.md). Le kit Windows/Linux n’a pas été testé sur macOS.

Utilise cette commande dans un client MCP local compatible stdio. Consulte la [version GitHub et son SHA-256](https://github.com/mmxb88/CTXVYR-public/releases/tag/v0.1.0a6.post4). La [fiche du registre officiel](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.mmxb88%2Fctxvyr/versions/0.1.0a6.post4). [Appel à testeurs volontaires](https://github.com/mmxb88/CTXVYR-public/issues/1). [Deux démos courtes](docs/demo-post4.md). Cette préversion n’inclut aucun serveur MCP hébergé.

[Architecture](docs/architecture.md) · [Sécurité](docs/security.md) · [Capacités et recherche](docs/product-capabilities.md) · [Paquet Python](https://pypi.org/project/ctxvyr/0.1.0a6.post4/) · [Guide développeur](docs/installation.md)

---

CTXVYR · Créé par **Maher Daoud Brikci** · © 2026 · [MIT](LICENSE)


## Point de qualification — 16 décembre 2026

**Périmètre de diffusion :** la préversion locale stdio installable décrite ci-dessus est distincte des travaux de recherche et de qualification du service CTXVYR non publiés. **La mise en production n'est pas autorisée.** Les résultats suivants proviennent de comptes rendus de laboratoire internes : ils ne constituent ni un audit indépendant ni des fonctionnalités garanties du paquet publié.

Lors de l'évaluation locale C25, deux modèles extractifs ont répondu chacun à 24 questions par langue sur des journaux fictifs. Réponses entièrement exactes : DistilBERT **7/24 en français, 24/24 en anglais** ; CamemBERT **10/24 en français, 18/24 en anglais**. Chaque modèle a produit un JSON conforme pour **48/48** réponses et reconnu **8/8** cas d'information absente sur les deux langues. L'exhaustivité en français reste insuffisante ; un JSON valide ne garantit pas une réponse exacte. Ces tests ne prouvent ni l'existence d'un service hébergé qualifié ni un paiement client réel.

**Travaux internes ultérieurs (C26–C31.1) :** le seuil neuronal français visé en C26 n'a pas été atteint. Les essais suivants ont révélé un blocage de reconnaissance des requêtes. Un prototype distinct de requêtes structurées, non publié, a obtenu **24/24 décisions correctes en français et 24/24 en anglais** sur un corpus de laboratoire indépendant et gelé (C29) ; la compréhension libre n'est pas qualifiée. Deux installations privées propres et des contrôles d'identité et d'autorisation Keycloak ont été rapportés en C30, sans validation par un second opérateur humain ni service MCP distant. En C31.1, l'essai de panne du fournisseur d'identité s'est arrêté avant que Keycloak soit prêt : panne, redémarrage et reprise des requêtes restent non qualifiés. **Ces résultats ne sont pas des fonctions du paquet public post4.** Aucune source privée, archive de preuves ou trousse d'essai n'est proposée au téléchargement.

- [FreeMCP](https://freemcp.in/servers/mmxb88-ctxvyr-public) — historical local preview / préversion locale historique.
