<p align="center"><img src="assets/readme/brand/hero.svg" width="100%" alt="CTXVYR — Un contexte durable pour les assistants IA"></p>

<p align="center"><a href="https://ctxvyr-engine.maherdaoudbricki.workers.dev">Site officiel</a> · <a href="README.md">English</a> · <a href="docs/architecture.md">Architecture</a> · <a href="docs/installation.md">Développeurs</a> · <a href="LICENSE">MIT</a></p>

# Infrastructure de contexte pour l'IA

**CTXVYR donne aux flux de travail IA un contexte de projet durable et structuré.** Préservez les décisions, faits et contraintes essentiels ; récupérez les connaissances pertinentes plutôt que de rejouer une conversation entière ; examinez ce qui est étayé par les preuves enregistrées.

Conçu pour la recherche, l'ingénierie et les projets de longue durée, CTXVYR complète les modèles de langage sans les remplacer.

## La couche de contexte

<img src="assets/readme/brand/lifecycle.svg" width="100%" alt="Cycle du contexte CTXVYR : journal, sélection pertinente et vérification des preuves">

| Préserver | Récupérer | Vérifier |
| --- | --- | --- |
| Connaissances de projet transactionnelles, versionnées et traçables. | Sélection par projet sous limites explicites de ressources. | Cohérence structurée et reprise depuis les états validés. |

CTXVYR distingue les connaissances actuelles des entrées remplacées et des hypothèses. Le contexte reste séparé de l'autorisation d'agir : une information récupérée ne donne pas silencieusement la permission d'exécuter une opération.

## Un moteur, plusieurs écosystèmes IA

La direction Cloud de CTXVYR est un connecteur MCP indépendant des modèles, destiné aux assistants compatibles. Le candidat distant expose cinq outils en lecture seule : `list_projects`, `describe`, `lookup`, `audit` et `inspect`. Il s'appuie sur un accès par compte et projet, des résultats structurés et une architecture de stockage protégée.

**Intégrations visées :** ChatGPT · Claude · Gemini · Qwen · DeepSeek · Kimi · GLM · ERNIE.

Le moteur local est disponible sous MIT. Le connecteur hébergé est en développement ; l'accès public et les intégrations aux plateformes ne sont pas encore disponibles. [Feuille de route des intégrations](docs/agent-platform-matrix.md).

## Accès contrôlé dès la conception

Le moteur local utilise un journal transactionnel. L'architecture distante de préproduction ajoute la vérification des jetons signés, l'isolation des projets, les instantanés persistants AES-256-GCM, les espaces SQLite temporaires en mémoire, la rotation des clés et les limites de requêtes. Ces capacités expérimentales ont un périmètre défini ; le déploiement, OAuth externe et la sécurité opérationnelle restent à qualifier.

[Architecture](docs/architecture.md) · [Sécurité](docs/security.md) · [Qualification Cloud](docs/cloud-qualification.md)

## Développer avec CTXVYR

[Paquet Python](https://pypi.org/project/ctxvyr/0.1.0a6.post1/) · [Intégration locale](llms-install.md) · [Documentation développeur](docs/start-here.fr.md) · [Archives des versions](https://github.com/mmxb88/CTXVYR-public/releases)

Le moteur public est une alpha locale expérimentale. L'ancienne interface MCP standard expose quatre outils ; l'interface à cinq outils appartient au candidat distant. Les preuves techniques, l'historique des distributions et les limites sont conservés séparément dans la documentation.

---

**CTXVYR** · Créé par Maher Daoud Brikci · Copyright © 2026 · [Licence MIT](LICENSE)
