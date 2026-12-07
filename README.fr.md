# CTXVYR

[English](README.md) · Français

**Optimisation locale du contexte et intégrité cognitive pour les agents IA.**

CTXVYR (anciennement AI Context Optimizer) est un moteur expérimental conçu pour préserver la continuité des projets, organiser les preuves et reconstruire le contexte pertinent pour les assistants IA. Il complète les modèles de langage sans remplacer leur jugement.

[![Listed on FreeMCP](https://freemcp.in/badges/listed.svg)](https://freemcp.in/servers/mmxb88-ctxvyr-public)

**CTXVYR est référencé sur [FreeMCP](https://freemcp.in/servers/mmxb88-ctxvyr-public) depuis le 6 décembre 2026**, pour la version PyPI 0.1.0a6.post1 et ses quatre outils MCP en mode standard. Documentation examinée et preuves du mainteneur reconnues séparément. [Décision publique](https://github.com/strbbrn/freemcp-registry/issues/71#issuecomment-7454613853) · [Preuves reproductibles](https://github.com/mmxb88/CTXVYR-public/blob/f26086cb0142a117d08256ec6323095bbd2b8442/docs/freemcp-a6/README.md). Ce référencement ne constitue pas une certification indépendante de sécurité ou de production.

**[Site officiel](https://ctxvyr-engine.maherdaoudbricki.workers.dev) · [Essayer la préversion Linux R192 gratuite](docs/r192-quickstart.md) · [Alpha PyPI](https://pypi.org/project/ctxvyr/0.1.0a6.post1/) · [Soutenir le développement](https://buy.stripe.com/fZu4gAfulgdE2nl6do3oA05) · [Partager CTXVYR](docs/launch.md)**

**Dernière préversion Linux (R192) :** [Télécharger le ZIP (373 Ko)](https://github.com/mmxb88/CTXVYR-public/releases/download/r192-linux-preview/CTXVYR-R192-distribution-preview.zip) · [Publication GitHub](https://github.com/mmxb88/CTXVYR-public/releases/tag/r192-linux-preview) · [Qualification et installation](docs/r192-preview.md). Inclut l'interface graphique locale et la CLI d'administration. Acquisition PyPI et installation neuve vérifiées sous Debian WSL2 x86-64 / CPython 3.13.5 ; version distincte de PyPI, non certifiée pour la production.

## À quoi sert CTXVYR ?

- Conserver les objectifs, contraintes, faits, hypothèses et décisions dans un journal transactionnel isolé par projet.
- Sélectionner du contexte dans des limites explicites de ressources.
- Suivre les révisions, la provenance, les expirations et les contradictions structurées.
- Reprendre un projet depuis un point de contrôle validé.
- Intégrer localement des outils MCP via stdio avec un journal existant et une configuration préparée.

**Nouvel assistant graphique :** [Télécharger et vérifier le ZIP FR/EN de 33,8 Ko](dist/r192-distribution/assistant/README.md). La version anglaise précédente a préparé le kit réel sous Ubuntu 24.04 (29 dépendances épinglées, 114 fichiers vérifiés). Widgets français testés localement. Linux x86-64, Python 3.13, pip et Tk requis ; aucune installation privilégiée automatique.

**Vous découvrez CTXVYR ?** Consultez le [guide de préparation R192](docs/r192-quickstart.md) pour la dernière préversion Linux, ou le [démarrage rapide gratuit R19](docs/r19-quickstart.md) pour un pilote MCP local. Nous recherchons des [testeurs indépendants](https://github.com/mmxb88/CTXVYR-public/issues/1), y compris pour signaler des installations bloquées. Aucun abonnement requis.

## Commencer

Version publique expérimentale : **0.1.0a6.post1**, sous licence MIT.

Dans un environnement Python isolé :

```sh
python -m pip install ctxvyr==0.1.0a6.post1
ctxvyr --version
```

[Guide d'installation](docs/installation.md) · [Architecture](docs/architecture.md) · [Sécurité et limites](docs/security.md).

L'interface MCP nécessite un journal local existant et une configuration de session valide. La qualification native Windows et macOS est incomplète. CTXVYR n'est pas certifié pour la production et ne garantit pas l'élimination des hallucinations ni un gain universel de tokens.

## Pilote Linux R19 expérimental (GitHub uniquement)

**[Télécharger le ZIP du pilote R19](https://github.com/mmxb88/CTXVYR-public/raw/refs/heads/main/dist/linux-pilot-r19/CTXVYR-R19-Linux-Pilot-CANDIDAT.zip)** · [Périmètre et SHA-256](dist/linux-pilot-r19/README.md) · [Démarrage rapide et retours](docs/r19-quickstart.md). Pilote MIT gratuit, distinct de l’alpha autonome a7 et de PyPI. Démo MCP locale avec données fictives ; non qualifié pour la production.

## Alpha autonome Linux expérimentale (GitHub uniquement)

**[CTXVYR 0.1.0a7 — Alpha Linux x86-64](dist/0.1.0a7-linux/README.md)** · [Télécharger le ZIP](dist/0.1.0a7-linux/CTXVYR-0.1.0a7-Linux-alpha.zip). Distribution gratuite sous licence MIT, distincte de la version PyPI. Windows, macOS, l'évaluation a7 sur modèles IA réels et la sécurité en production ne sont pas qualifiés. Consultez la notice et vérifiez le SHA-256 avant installation. Le SDK MCP officiel n'est pas inclus.

## Soutenir le projet

**Le logiciel public reste gratuit.** CTXVYR Premium est un abonnement facultatif de soutien au développement, sans fonctionnalité exclusive ni prestation de support garantie actuellement comprise.

- 30 premiers jours gratuits.
- Ensuite, 0,99 $ US par mois, plus taxes applicables, avec renouvellement automatique jusqu'à résiliation.
- Moyen de paiement requis. Annulez avant la fin de l'essai pour éviter le premier prélèvement.

**[Commencer l'essai gratuit](https://buy.stripe.com/fZu4gAfulgdE2nl6do3oA05)** · [Gérer ou résilier](https://billing.stripe.com/p/login/aFa14obe5e5we637hs3oA00) · [Conditions de l'abonnement](docs/membership.md).

## Auteur

Maher Daoud Brikci.

Copyright (c) 2026 Maher Daoud Brikci

[Licence MIT](LICENSE). Les données de recherche et journaux privés ne sont pas inclus dans les paquets publics.
