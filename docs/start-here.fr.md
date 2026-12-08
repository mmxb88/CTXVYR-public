# Commencer avec CTXVYR

[English](start-here.md) · [Présentation](../README.fr.md) · [Sécurité](security.md)

CTXVYR est gratuit et expérimental. Choisissez un seul parcours : les distributions sont distinctes et non interchangeables. Commencez avec des données synthétiques.

## 1. Choisir son objectif

| Objectif | Parcours |
| --- | --- |
| Essayer le routeur avec des boutons sous Windows | [Démonstration graphique Windows](#démonstration-graphique-windows) |
| Explorer le moteur local consolidé sous Linux | [Préversion Linux R192](#préversion-linux-r192) |
| Évaluer une intégration MCP locale | [Pilote MCP](#pilote-mcp) |
| Installer l'ancienne alpha Python | [Alpha PyPI](#alpha-pypi) |

## Démonstration graphique Windows

**Périmètre :** trois démonstrations synthétiques fixes, pas une installation Windows complète. Tests sous Windows Server 2025 x64, CPython 3.13.17 et Tk 8.6. Windows 10/11 de bureau reste non qualifié.

### Option expérimentale sans Python préinstallé

[**Lanceur graphique CTXVYR.exe**](../experimental/windows-portable-runtime/native-launcher/README.md) : récupère les deux archives officielles après consentement, puis permet leur réutilisation hors ligne. Nécessite .NET Framework x64 compatible ; non signé, testé sur Windows Server 2025, pas encore qualifié sur Windows 10/11 de bureau. Ne contournez pas les avertissements ou politiques de sécurité. Le kit ZIP ci-dessous reste le parcours de référence si Python est déjà installé.

### Parcours recommandé : un seul téléchargement

1. Vérifiez que CPython 3.13 x64 avec Tk et le lanceur `py` sont installés et de confiance. Aucun droit administrateur nécessaire.
2. [Téléchargez le kit Windows Quick Demo](https://raw.githubusercontent.com/mmxb88/CTXVYR-public/main/dist/windows-quick-demo/CTXVYR-R192-Windows-Quick-Demo.zip) (399 458 octets).
3. Avant extraction, vérifiez le SHA-256 du ZIP dans PowerShell :

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\CTXVYR-R192-Windows-Quick-Demo.zip
```

Empreinte attendue : `b61dfa34a7126fb18a569b1eab0cf038163848071fdb007421ba4235271a5a07`. [Reçu publié](../dist/windows-quick-demo/package-receipt.json). Arrêtez si elle diffère.
4. Extrayez tout le ZIP dans un nouveau dossier local de confiance non partagé. Double-cliquez sur `Demarrer-CTXVYR.cmd`. Les deux archives incluses sont vérifiées et présélectionnées.
5. Cliquez sur une démonstration : récupérer le contexte, vérifier une réponse correcte ou refuser une valeur inventée. Le refus attendu compte comme une réussite.

Aucun téléchargement CTXVYR supplémentaire, aucune installation pip. Si le lanceur `py` manque, utilisez votre interpréteur Python 3.13 x64 de confiance avec `-I -B launch.py --lang fr`. Python n'est pas inclus. Les deux fichiers CMD ont été testés en mode de prévalidation ; le double-clic interactif et Windows 10/11 restent à qualifier. [Preuves](../dist/windows-quick-demo/package-tests.log).

<details>
<summary>Alternative : utiliser les trois fichiers séparés</summary>

1. Utilisez CPython 3.13 x64 natif avec Tk, installé depuis une source de confiance, et un compte ordinaire. Créez un nouveau dossier local de confiance, non partagé.
2. Enregistrez les trois fichiers ci-dessous dans ce dossier. **Ne décompressez pas les ZIP.**

   - [ZIP de démonstration Windows](https://github.com/mmxb88/CTXVYR-public/raw/7d8939aeb9d1f7de002bfd2801476a2d01d70746/dist/windows-router-preview/CTXVYR-R192-Windows-Router-Demo.zip) — 33 020 octets.
   - [ZIP R192 original](https://github.com/mmxb88/CTXVYR-public/releases/download/r192-linux-preview/CTXVYR-R192-distribution-preview.zip) — 372 858 octets.
   - [Lanceur graphique](https://github.com/mmxb88/CTXVYR-public/raw/ce4e4968b8ba8e6d5c08a4275e22c45e5bfea6de/dist/windows-router-preview/gui_windows_demo.py) — nommez-le `gui_windows_demo.py`.

3. Vérifiez les empreintes avant toute exécution. Dans PowerShell ouvert dans ce dossier, lancez `Get-FileHash -Algorithm SHA256 -LiteralPath .\gui_windows_demo.py`, puis la même commande pour chacun des deux ZIP. Comparez aux valeurs ci-dessous.

| Fichier | SHA-256 |
| --- | --- |
| ZIP de démo Windows | `8c2e1fb2382112e3cef7b8aa705b43965ee533eb547f43886bf5aca9b2b4ad11` |
| ZIP R192 original | `4eddd6b22ed595b226138b8f592c70abebcf4b4510d4db0f45e357b12985dba6` |
| Script graphique | `0a97ec4a171f7d1f3ea3505de0a88fdd375473a26127136b9022880242eeda47` |

4. Lancez :

```powershell
py -3.13 -I -B gui_windows_demo.py --lang fr
```

Si le lanceur Python est absent, remplacez `py -3.13` par le chemin complet de votre exécutable CPython 3.13 de confiance. Sélectionnez les deux ZIP dans la fenêtre et choisissez un bouton.

| Bouton | Résultat attendu |
| --- | --- |
| Récupérer le contexte | Québec et budget synthétique ; clé absente signalée |
| Vérifier une réponse correcte | Acceptée |
| Refuser une valeur inventée | Refusée ; démonstration réussie |

Chaque mode utilise des données synthétiques temporaires. Aucune action n'est autorisée. Arrêtez en cas d'empreinte incorrecte, de résultat inattendu ou d'erreur de plateforme. Ne contournez pas les vérifications. Le dossier TEMP doit être de confiance. Aucun accès administrateur ni installation pip nécessaire pour cette démo.

[Alternative en ligne de commande et limites](../dist/windows-router-preview/README.md) · [Preuves graphiques](../dist/windows-router-preview/windows-gui-evidence.json).

</details>

## Préversion Linux R192

**Périmètre :** distribution Linux x86-64 / CPython 3.13 expérimentale consolidée, avec CLI et tableau de bord local. La préparation et l'installation sont deux étapes distinctes.

1. [Téléchargez R192](https://github.com/mmxb88/CTXVYR-public/releases/download/r192-linux-preview/CTXVYR-R192-distribution-preview.zip) et le [ZIP de l'assistant de préparation](https://github.com/mmxb88/CTXVYR-public/raw/6023ad9a01202a7e815cc966668fe701f8589282/dist/r192-distribution/assistant/CTXVYR-R192-preparation-assistant.zip).
2. Vérifiez les deux archives selon le [reçu R192](r192-release-notes.md) et le [reçu de l'assistant](../dist/r192-distribution/assistant/README.md).
3. Décompressez uniquement l'assistant dans un espace de confiance, vérifiez son manifeste interne. Depuis son dossier, avec Python 3.13, pip et Tk, sans privilèges administrateur :

```sh
python3.13 -B gui_prepare_r192.py --lang fr
```

4. Sélectionnez le ZIP R192 original et un nouvel espace de travail absolu. Utilisez le cache exact ou confirmez explicitement le téléchargement PyPI épinglé. Une préparation réussie vérifie 114 fichiers ; elle n'installe pas le moteur.
5. Pour installer, suivez la remise contrôlée à l'opérateur et la notice incluse dans un environnement Linux isolé. Ne contournez pas les exigences de confiance et de propriété.

[Guide R192 détaillé](r192-quickstart.md) · [Qualification](r192-preview.md).

## Pilote MCP

Pour une évaluation synthétique MCP locale, utilisez le [guide R19](r19-quickstart.md). L'interface standard de l'alpha publique nécessite quant à elle un journal existant et un JSON de session valide : [configuration MCP](../llms-install.md). Aucun des deux n'est un serveur distant hébergé.

Pour l’alpha PyPI exacte référencée au registre MCP, suivez le [guide de préparation d’une session fictive et ses échanges MCP enregistrés](https://github.com/mmxb88/CTXVYR-public/blob/f26086cb0142a117d08256ec6323095bbd2b8442/docs/freemcp-a6/README.md). Lancez ensuite `uvx ctxvyr==0.1.0a6.post1 mcp --config /chemin/absolu/session.json` avec le chemin de la session préparée. Sur Linux, le paquet épinglé [a listé quatre outils avec cette session et a refusé de démarrer sans elle](registry/README.md#local-startup-comparison-2026-12-08-utc). C’est une preuve locale, pas un nouveau scan VerifyMCP.

## Alpha PyPI

Version expérimentale distincte 0.1.0a6.post1. Utilisez un environnement Python isolé et le [guide d'installation](installation.md), notamment l'option avec empreinte imposée.

```sh
python -m pip install ctxvyr==0.1.0a6.post1
ctxvyr --version
```

Cette commande confirme la version installée, pas la qualification complète.

## Retours

[Signaler un résultat ou un blocage](https://github.com/mmxb88/CTXVYR-public/issues/new?template=pilot-feedback.md). Ne partagez ni secrets ni journaux personnels.

Ce guide réorganise les procédures déjà documentées ; il n'a pas été rejoué comme nouvelle qualification de bout en bout. Aucune certification de production.
