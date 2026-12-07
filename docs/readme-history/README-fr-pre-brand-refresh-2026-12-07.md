<p align="center"><img src="assets/readme/v2/hero.svg" width="100%" alt="CTXVYR — Context infrastructure for AI"></p>

<p align="center"><strong>La continuité du contexte, au-delà des conversations.</strong></p>

<p align="center">
<a href="README.md">English</a> ·
<a href="https://ctxvyr-engine.maherdaoudbricki.workers.dev">Vitrine</a> ·
<a href="docs/cloud-qualification.md">Preuves techniques</a> ·
<a href="https://github.com/mmxb88/CTXVYR-public/releases/tag/r192-linux-preview">Versions</a> ·
<a href="LICENSE">MIT</a>
</p>

<p align="center">
<img alt="Local engine: alpha" src="https://img.shields.io/badge/Local_engine-alpha-364952?style=flat-square">
<img alt="Cloud MCP: staging" src="https://img.shields.io/badge/Cloud_MCP-staging-527a7d?style=flat-square">
<img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-364952?style=flat-square">
</p>

**CTXVYR est un moteur d'ingénierie du contexte pour assistants et agents IA.** Il conserve les connaissances d'un projet dans un journal versionné, récupère le contexte pertinent dans des limites explicites et expose des diagnostics de cohérence et de provenance. L'objectif : reprendre, inspecter et vérifier un travail de longue durée sans dépendre d'un historique de conversation sans cesse croissant.

> **Disponible aujourd'hui :** moteur local expérimental et pilote MCP local. **En développement :** connecteur MCP distant authentifié. Aucun serveur Cloud MCP public ni intégration approuvée dans les assistants n'est encore disponible.

## 01 / Le problème du contexte

Une conversation n'est pas un état de projet fiable. Les contraintes disparaissent, les hypothèses se confondent avec les faits et des opérations non confirmées peuvent être considérées comme terminées. CTXVYR sépare les connaissances enregistrées des inférences du modèle.

| Préserver | Récupérer | Vérifier |
| :--- | :--- | :--- |
| Faits, contraintes, décisions et provenance versionnés | Contexte borné et propre au projet plutôt que l'historique intégral | Comparaison aux preuves, contradictions et reprise des états validés |

<p align="center"><img src="assets/readme/v2/cloud-context.gif" width="100%" alt="Animation conceptuelle : requête de l'assistant, autorisation OAuth, récupération du journal et résultat structuré"></p>

*Illustration de l'expérience cloud visée, pas une capture réelle. Le moteur local est disponible séparément.*

## 02 / Une couche de contexte commune aux IA

L'expérience visée est un connecteur MCP sécurisé utilisable depuis les assistants compatibles, sans Python, exécutable ni ZIP pour l'utilisateur final. L'assistant appelle explicitement les outils CTXVYR ; le service n'intercepte pas automatiquement les conversations.

<img src="assets/readme/v2/architecture.svg" width="100%" alt="Architecture expérimentale : assistant, autorisation, moteur original et coffre chiffré">

| Outil MCP distant | Fonction |
| --- | --- |
| `list_projects` | Lister les projets actifs autorisés. |
| `describe` | Examiner le contexte et l'état du journal. |
| `lookup` | Retrouver les entrées à partir de leurs clés exactes. |
| `audit` | Examiner les règles et contradictions potentielles. |
| `inspect` | Analyser la stabilité et la cohérence logique. |

Le candidat distant fonctionne en lecture seule et retourne des données structurées avec une représentation textuelle. Le contexte ne constitue pas une autorisation d'agir. L'ancienne alpha locale expose quatre outils standards, et non les cinq outils du candidat distant.

**Écosystèmes visés :** ChatGPT · Claude · Gemini · Qwen · DeepSeek · Kimi · GLM · ERNIE.

Chaque client doit être qualifié indépendamment. Une intégration via API ne constitue pas une approbation dans un répertoire grand public. [Matrice des plateformes](docs/agent-platform-matrix.md) · [Qualification Cloud](docs/cloud-qualification.md).

## 03 / Architecture de sécurité

<p align="center"><img src="assets/readme/v2/vault-security.gif" width="100%" alt="Animation : validation du jeton, isolation des projets, lecture SQLite volatile et protection AES-256-GCM"></p>

*Illustration de l'architecture R12–R13, et non certification de sécurité.*

Le candidat distant expérimental utilise la validation de jetons signés, l'isolation des comptes et projets, un coffre persistant AES-256-GCM, des limites d'admission, TLS/HSTS en environnement local, et la rotation des clés et la récupération contrôlées par l'opérateur. SQLite est temporairement déchiffré dans un espace mémoire privé. La protection contre les retours en arrière suppose une référence de confiance séparée ; elle ne résiste pas à une restauration complète du système. OAuth réel, HTTPS public, exploitation en production et évaluation indépendante restent à qualifier.

[Limites de sécurité](docs/security.md) · [Preuves et critères Cloud](docs/cloud-qualification.md).

## 04 / Preuves de recherche

| Qualification | Résultat observé | Preuves |
| --- | ---: | --- |
| R10 coffre chiffré, tmpfs Linux réel | 5/5 | [Actions](https://github.com/mmxb88/CTXVYR-public/actions/runs/47773771122) |
| R11 HTTP local réel, moteur original | 3/3 | [Actions](https://github.com/mmxb88/CTXVYR-public/actions/runs/47775301607) |
| R12 rotation des clés et reprise du processus | 6/6 | [Actions](https://github.com/mmxb88/CTXVYR-public/actions/runs/47775701269) |
| R13 TLS local et contrôle d'admission | 4/4 | [Actions](https://github.com/mmxb88/CTXVYR-public/actions/runs/47776690543) |
| R14 découverte OAuth et profil fournisseur | 4/4 | [Actions](https://github.com/mmxb88/CTXVYR-public/actions/runs/47778754344) |

**83 réussites historiques de tests R1–R14**, au 7 décembre 2026. Évaluations distinctes et limitées, non une régression globale, une certification indépendante ou un benchmark de production. La préversion Linux R192 totalise séparément 204 contrôles. [Périmètres et limites](docs/cloud-qualification.md).

<p align="center"><img src="assets/readme/response-verification.gif" width="720" alt="Illustration synthétique : valeur enregistrée acceptée, valeur inventée refusée"></p>

*Illustration fondée sur les [preuves synthétiques du routeur natif](experimental/windows-native-r192/windows-integrated-router-evidence.json). Aucun gain universel de tokens ni élimination des hallucinations garantis.*

## 05 / Commencer

| Parcours disponible | Accès |
| --- | --- |
| Alpha Python locale | [PyPI](https://pypi.org/project/ctxvyr/0.1.0a6.post1/) · [Installation](docs/installation.md) |
| Pilote MCP local | [Guide](docs/start-here.fr.md#pilote-mcp) · [Configuration MCP](llms-install.md) |
| Préversion Linux R192 | [Version](https://github.com/mmxb88/CTXVYR-public/releases/tag/r192-linux-preview) · [Guide](docs/r192-quickstart.md) |
| Connecteur MCP hébergé | En qualification ; pas encore accessible publiquement. |

Les distributions locales sont gratuites sous MIT. Les démonstrations Windows sont historiques et ne constituent pas un parcours obligatoire pour le futur connecteur.

<details>
<summary>Distributions historiques, démonstration Windows et installation locale</summary>

[Guide local complet](docs/start-here.fr.md) · [Démo Windows](docs/start-here.fr.md#démonstration-graphique-windows) · [Pilote Linux R19](docs/r19-quickstart.md) · [Alpha a7](dist/0.1.0a7-linux/README.md) · [Preuves R192](docs/r192-preview.md).

```sh
python -m pip install ctxvyr==0.1.0a6.post1
ctxvyr --version
```

Utiliser un environnement isolé. L'alpha MCP locale nécessite un journal existant et une configuration de session valide.

[README public précédent conservé](docs/readme-history/README-fr-2026-12-07.md).

</details>

## 06 / Recherche ouverte et prochaines étapes

**À venir :** OAuth réel → HTTPS public stable → MCP Inspector et VerifyMCP externes → qualification par assistant → examen par les répertoires. Aucun score VerifyMCP n'est revendiqué. [FreeMCP](https://freemcp.in/servers/mmxb88-ctxvyr-public) référence l'ancienne alpha locale PyPI ; c'est un examen documentaire, pas une certification de sécurité ni l'approbation d'un connecteur distant.

[Architecture](docs/architecture.md) · [Critères Cloud](docs/cloud-qualification.md) · [Fiche produit](docs/product.md) · [Partager un retour](https://github.com/mmxb88/CTXVYR-public/issues/new?template=pilot-feedback.md) · [Soutien facultatif](docs/membership.md)

---

<p align="center"><strong>CTXVYR</strong><br>Créé par <strong>Maher Daoud Brikci</strong> · Copyright © 2026 · <a href="LICENSE">Licence MIT</a></p>
