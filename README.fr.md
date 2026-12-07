<p align="center"><img src="assets/readme/hero.svg" alt="CTXVYR — ingénierie locale du contexte" width="100%"></p>

<p align="center"><b>Préserver la continuité du contexte entre les sessions d'IA.</b></p>
<p align="center"><a href="README.md">English</a> · <a href="https://ctxvyr-engine.maherdaoudbricki.workers.dev">Site officiel</a> · <a href="docs/start-here.fr.md">Commencer</a> · <a href="docs/architecture.md">Architecture</a> · <a href="LICENSE">MIT</a></p>

CTXVYR est un moteur expérimental d'ingénierie locale du contexte pour les agents IA. Il conserve un journal versionné, récupère un contexte borné, suit les preuves et vérifie les réponses structurées par rapport aux connaissances enregistrées. Il complète les modèles de langage sans remplacer leur jugement.

## Priorité produit : plugiciel IA

CTXVYR est désormais orienté vers un connecteur MCP distant pour ChatGPT, Claude, Gemini, Qwen, DeepSeek, Kimi, GLM, ERNIE et les agents compatibles, sans installation Windows ni ZIP côté utilisateur. Le serveur MCP local existant est la base technique ; le connecteur distant et les publications dans les répertoires restent à réaliser et à valider. Le développement de l'exécutable Windows est suspendu ; les démonstrations existantes sont conservées.

[Feuille de route et critères de publication](docs/agent-plugin-roadmap.md) · [Plateformes ciblées](docs/agent-platform-matrix.md)

## Commencer

**Choisissez un parcours selon votre objectif.** Toutes les distributions publiques sont gratuites et expérimentales.

- **Windows :** [essayer la démo graphique](docs/start-here.fr.md#démonstration-graphique-windows) — un seul ZIP, trois scénarios synthétiques, sans installation complète.
- **Linux :** [préparer R192](docs/start-here.fr.md#préversion-linux-r192) — la préversion locale consolidée.
- **MCP :** [intégrer le pilote local](docs/start-here.fr.md#pilote-mcp).
- **Python :** [installer l'ancienne alpha PyPI](docs/start-here.fr.md#alpha-pypi).

[Guide pas à pas complet](docs/start-here.fr.md) · [English](docs/start-here.md)

## 01 — Le problème

Les projets de longue durée perdent des contraintes, confondent faits et hypothèses et risquent de répéter des opérations non confirmées. CTXVYR vise à préserver un état de projet reproductible.

## 02 — Architecture et continuité du contexte

<img src="assets/readme/architecture.svg" alt="Journal, récupération bornée, vérification en lecture seule et résultat structuré" width="100%">

<p align="center"><img src="assets/readme/context-continuity.gif" alt="Illustration : enregistrer un fait, récupérer le contexte, reprendre un état validé" width="720"></p>

*Illustration pédagogique du cycle de contexte, pas une capture d'exécution.*

| Fonction | Principe |
| --- | --- |
| Continuité | Objectifs, contraintes, faits, hypothèses et décisions versionnés dans un journal transactionnel. |
| Récupération bornée | Respect des limites explicites de ressources ; signalement d'un budget insuffisant. |
| Preuves | Provenance, révisions, expiration et contradictions structurées. |
| Reprise | Reconstruction du dernier état validé ; opérations non confirmées laissées en attente. |
| Intégration | MCP local via stdio, avec journal existant et configuration valide. |

## 03 — Vérification des réponses

<p align="center"><img src="assets/readme/response-verification.gif" alt="Exemple synthétique : Québec correspond au journal ; une valeur inventée est refusée" width="720"></p>

*Illustration fondée sur les [tests natifs du routeur Windows](experimental/windows-native-r192/windows-real-router-evidence.json). Les tests réels vérifient les valeurs disponibles et manquantes, refusent une valeur inventée et une injection d'autorisation. Le contexte ne constitue jamais une permission d'exécution.*

## 04 — Essayer CTXVYR

| Distribution | Périmètre | Accès |
| --- | --- | --- |
| **R192 Linux** | Tableau de bord local, CLI et reprise ; Linux x86-64 / Python 3.13 | [ZIP](https://github.com/mmxb88/CTXVYR-public/releases/download/r192-linux-preview/CTXVYR-R192-distribution-preview.zip) · [Guide](docs/r192-quickstart.md) |
| **Démo Windows** | Routeur original supervisé, lecture seule et données synthétiques ; interface graphique séparée | [ZIP unique](https://raw.githubusercontent.com/mmxb88/CTXVYR-public/main/dist/windows-quick-demo/CTXVYR-R192-Windows-Quick-Demo.zip) · [Guide](docs/start-here.fr.md#démonstration-graphique-windows) |
| **Alpha PyPI** | 0.1.0a6.post1, moteur expérimental distinct | [PyPI](https://pypi.org/project/ctxvyr/0.1.0a6.post1/) · [Installation](docs/installation.md) |
| **Pilote MCP R19** | Évaluation MCP locale synthétique | [Guide](docs/r19-quickstart.md) |
| **Alpha Linux a7** | Ancienne distribution GitHub expérimentale | [Téléchargement](dist/0.1.0a7-linux/README.md) |

Logiciel public gratuit sous MIT. R192 Linux nécessite les dépendances épinglées séparées. Le kit Windows regroupe les deux ZIP et l'interface ; Python 3.13 x64 avec Tk reste nécessaire. Ce n'est pas un installateur complet.

Pour l'ancienne alpha PyPI, dans un environnement Python isolé :

```sh
python -m pip install ctxvyr==0.1.0a6.post1
ctxvyr --version
```

## 05 — Preuves reproductibles

| Qualification | Résultat observé | Preuve |
| --- | --- | --- |
| Candidat Linux R192 original | 204 contrôles réussis | [Périmètre](docs/r192-preview.md) |
| Acquisition Linux légère | 114 fichiers vérifiés ; 41 paquets installés | [Installation neuve](dist/r192-distribution/evidence/2026-12-06-pypi-linux-x86_64) |
| Routeur Windows supervisé | 8/8 tests natifs synthétiques | [Reçu](experimental/windows-native-r192/windows-integrated-router-evidence.json) |
| Démo graphique Windows | 8/8 tests automatisés ; 3 modes réels | [Reçu](dist/windows-router-preview/windows-gui-evidence.json) |

Ces résultats concernent des périmètres distincts, non une certification indépendante ou un score global. Aucun gain universel de tokens ni élimination des hallucinations garantis. Windows 10/11 de bureau, la distribution complète Windows/macOS, l'isolation de production et les journaux utilisateurs dans la démo Windows restent non qualifiés.

## 06 — Documentation et participation

[Architecture](docs/architecture.md) · [Sécurité et limites](docs/security.md) · [MCP](llms-install.md) · [Assistant Linux](dist/r192-distribution/assistant/README.md) · [Notes R192](docs/r192-release-notes.md) · [Registres](docs/registry/README.md) · [Fiche produit](docs/product.md).

[FreeMCP](https://freemcp.in/servers/mmxb88-ctxvyr-public) référence l'alpha PyPI et ses quatre outils standards. Il s'agit d'un examen documentaire, non d'une certification indépendante. [Décision](https://github.com/strbbrn/freemcp-registry/issues/71#issuecomment-7454613853).

[Partager un retour de test](https://github.com/mmxb88/CTXVYR-public/issues/new?template=pilot-feedback.md) · [Soutien facultatif](docs/membership.md). Aucun abonnement requis pour utiliser le logiciel.

<details>
<summary>Historique des distributions et anciens README</summary>

[README anglais conservé](docs/readme-history/README-en-2026-12-06.md) · [README français conservé](docs/readme-history/README-fr-2026-12-06.md). Les anciennes mentions sont historiques ; les sections actuelles prévalent.
</details>

---

Créé par **Maher Daoud Brikci** · Copyright (c) 2026 · [Licence MIT](LICENSE)
