# CTXVYR R192 — preparation / préparation

Free experimental preview, MIT CTXVYR components. No account or subscription required. / Préversion expérimentale gratuite, composants CTXVYR sous MIT. Aucun abonnement nécessaire.

[Start here](start-here.md) · [Commencer](start-here.fr.md). This page is the detailed Linux-only preparation and installation reference. For native Windows, use the separate [synthetic graphical demonstration](start-here.fr.md#démonstration-graphique-windows).

## 1. Scope / Périmètre

Tested acquisition and fresh installation: Debian under WSL2, x86-64, CPython 3.13.5. The preparation script requires unprivileged Linux x86-64 Python 3.13, with a trusted pip installation. Native Windows/macOS, production and systemd operation are not qualified.

Environnement testé : Debian sous WSL2 x86-64, CPython 3.13.5. Utilisez un Python et pip de confiance et un environnement isolé, sans données réelles. Ne pas utiliser directement sous Windows natif.

## 2. Download and verify / Télécharger et vérifier

Download [the unchanged R192 ZIP](https://github.com/mmxb88/CTXVYR-public/releases/download/r192-linux-preview/CTXVYR-R192-distribution-preview.zip) into a fresh trusted workspace. Compare the archive with the [published receipt](r192-release-notes.md) before extracting. Run from that workspace:

```sh
printf '%s  %s\n' '4eddd6b22ed595b226138b8f592c70abebcf4b4510d4db0f45e357b12985dba6' 'CTXVYR-R192-distribution-preview.zip' | sha256sum -c -
unzip CTXVYR-R192-distribution-preview.zip -d r192-extracted
```

Stop if the checksum fails or extraction reports an error; do not execute files until verified. / Arrêtez en cas d'échec. Inspectez l'archive dans un environnement isolé.

### Optional bounded extraction / Extraction contrôlée facultative

Review the separate [experimental extraction helper](../dist/r192-distribution/extract_r192.py). As an unprivileged Linux user, run `python3.13 -B extract_r192.py CTXVYR-R192-distribution-preview.zip /absolute/new/extracted` instead of the unzip step above, using a fresh destination under a trusted parent directory that is not concurrently modified. The helper verifies the pinned size and SHA-256 before opening the same bytes, checks member paths and types, rejects collisions, limits expansion to 32 MiB and 512 members, and writes files without inherited executable permissions. Exit 0 indicates extraction only, 2 failure, and 3 unsupported or privileged environment. A failure may leave partial output; inspect and discard it manually, and never use incomplete output. Verify DISTRIBUTION-SHA256SUMS.txt afterwards as before.

L'outil reste expérimental : douze tests locaux sur des ZIP synthétiques ont réussi ; l'extraction de l'archive R192 réelle a ensuite réussi dans le parcours CLI intégré. Aucun téléchargement ni installation n'est effectué. Utiliser un répertoire privé de confiance. [Evidence](../dist/r192-distribution/evidence/extract-r192-unit.json).

### Optional preflight / Prévalidation facultative

Download and review the separate [preflight helper](../dist/r192-distribution/preflight_r192.py) from this repository before use. Run `python3.13 -B preflight_r192.py CTXVYR-R192-distribution-preview.zip` in a trusted workspace. Exit 0 means archive integrity and basic platform prerequisites passed; 2 means archive verification failed; 3 means platform prerequisites are not met. The helper does not extract, install, check pip availability, download dependencies or establish isolation. It does not replace the pinned manifest or operator review. / Cet outil ne fait qu'une vérification préalable, sans installation.

Eight local unit tests passed on CPython 3.13.5 using synthetic bytes and mocked readiness outcomes. No new real archive download or installation was performed for this helper.

### Environment diagnostics / Diagnostic de l'environnement

Review and run the separate [diagnostic helper](../dist/r192-distribution/diagnose_r192.py) with `python3.13 -B diagnose_r192.py`. It probes pip and Tcl with bounded subprocesses and reports platform and namespace hints in JSON. Save the report with shell redirection if desired. Exit 0 means basic preparation prerequisites and the pip probe passed; exit 3 means one or more are unmet. Tkinter/Tcl availability, display variables and namespace hints do not establish GUI operation or functional isolation. No download, extraction or installation is performed. The script does not prove that pip can retrieve wheels or that all operator requirements are met.

L'outil fournit un diagnostic JSON sans installation. Il distingue les prérequis de préparation des preuves de fonctionnement graphique et d'isolation. Ne contournez aucun contrôle. [Local test evidence](../dist/r192-distribution/evidence/diagnose-r192-unit.json).

## 3. Reconstruct the kit / Reconstituer le kit

Locate the extracted directory containing `prepare.py` and `DISTRIBUTION-SHA256SUMS.txt`. From that directory:

```sh
sha256sum -c DISTRIBUTION-SHA256SUMS.txt
python3.13 -B prepare.py /absolute/new/kit --download
```

Replace the example destination with a fresh, canonical absolute path under your trusted workspace; it must not already exist. Run as an unprivileged user, never as root. This downloads only the pinned binary wheels from official PyPI and checks the resulting exact inventory. Expected success: `Verified original R192 kit files: 114`. Failed output must be discarded manually. No substitution or bypass.

Le script télécharge les 29 dépendances tierces épinglées et refuse les fichiers manquants, ajoutés ou modifiés. Le répertoire de destination doit être nouveau. Arrêtez si un contrôle échoue.

### Experimental integrated preparation / Préparation intégrée expérimentale

A separate [preparation assistant](../dist/r192-distribution/prepare_assistant_r192.py) combines diagnostics, archive verification, extraction and pinned dependency preparation. Obtain and review the assistant and its three sibling helpers (diagnose_r192.py, extract_r192.py, prepare.py) from the same trusted repository revision. As an unprivileged Linux x86-64 CPython 3.13 user, with a trusted parent directory owned by that user and not writable by group or others, run:

```sh
python3.13 -B prepare_assistant_r192.py /absolute/R192.zip /absolute/new-workspace --download
```

Use --cache /absolute/trusted-cache instead of --download for the exact offline cache. The command requires canonical paths and a fresh workspace. It reports the completed stages and final inventory; dependency output may appear on stdout and the JSON summary on stderr. Exit 0 means preparation verified only, 2 a failed stage, 3 unmet prerequisites. Never reuse incomplete output. No privileged installation, service startup, or production qualification is performed. The twelve local unit tests used mocked helper calls; a subsequent real CLI preparation passed on Ubuntu 24.04 x86-64, Python 3.13.18: seven stages, 29 pinned downloads, 114 verified files. [Run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47724552377). No installation was performed.

Douze tests locaux d'orchestration avec composants simulés ont réussi. La préparation CLI sur l'archive réelle a depuis réussi sur Ubuntu 24.04, Python 3.13.18 ; la préparation graphique a également réussi sur ce même environnement de référence. L'assistant ne procède pas à une installation privilégiée. [Evidence](../dist/r192-distribution/evidence/prepare-assistant-r192-tests.log).

### Experimental graphical preparation / Préparation graphique expérimentale

[Download the separate assistant bundle / Télécharger l’assistant](../dist/r192-distribution/assistant/README.md). It contains the seven matching helpers, license, bilingual launch instructions and checksum manifest; obtain the R192 engine ZIP separately. Verify both published receipts before execution.

The [Tk graphical front end](../dist/r192-distribution/gui_prepare_r192.py) uses the preparation assistant and its three sibling helpers from the same trusted revision. Review all five files and run `python3.13 -B gui_prepare_r192.py` as an unprivileged Linux user with a working Tk display. Enter absolute archive, new workspace and optional cache paths. Offline cache is the default; online PyPI retrieval requires explicit confirmation. The activity indicator is indeterminate; completed stages appear only when the subprocess returns. Closing through the window manager is refused while preparation is active. The interface never elevates privileges or installs the kit. English is the default. For the French interface, run `python3.13 -B gui_prepare_r192.py --lang fr`. Native OS file dialog language and stable machine-readable JSON keys may remain English. The localized revision passed 16 local tests (including four French widget tests). The real integration proof below refers to the earlier English revision; the localized revision has not repeated the real download. [Localization tests](../dist/r192-distribution/evidence/gui-fr-tests.log).

The subsequent real GUI integration on Ubuntu 24.04 x86-64, CPython 3.13.18 and Tk 8.6 used the unmodified preparation subprocess, the hash-pinned public archive and 29 actual PyPI wheels. The seven stages and 114-file inventory passed. Xvfb provided the display; widget input and download confirmation were scripted. No installation was performed. [Run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47725264832) · [Recorded result](../dist/r192-distribution/evidence/real-gui-2026-12-07.json).

Les 12 tests locaux initiaux comprenaient quatre tests de widgets Tk avec moteur simulé. La qualification graphique réelle ultérieure a confirmé les sept étapes, les 29 dépendances et les 114 fichiers. Le clic et la confirmation étaient automatisés sous Xvfb. Aucune installation ni validation d'utilisation humaine. L'interface reste expérimentale. [Journal initial](../dist/r192-distribution/evidence/gui-prepare-r192-tests.log).

## 4. Operator-controlled installation / Installation contrôlée

This is not a one-command installer for a personal host. The original installer requires a trusted operator, a root-controlled kit directory and the dedicated Linux identities described in the reconstructed kit's `R192-README.md`. Verify the complete original manifest before handing off. Follow that guide in a disposable isolated Linux environment; do not run privileged installation from a mutable user directory. Do not disable ownership or isolation checks.

L'installation requiert un opérateur de confiance et les identités Linux dédiées indiquées dans la notice incluse. Ne contournez pas les contrôles de sécurité. L'installation réussie publiée a utilisé un environnement temporaire isolé, pas une installation privilégiée sur l'hôte utilisateur.

### Guided integrity handoff / Remise contrôlée à l'opérateur

Review the [read-only handoff verifier](../dist/r192-distribution/verify_handoff_r192.py) from the trusted repository revision. Use a trusted, quiescent filesystem without concurrent writers. Run:

```sh
python3.13 -B verify_handoff_r192.py /absolute/prepared/kit
```

The verifier checks the pinned original manifest and all 114 listed files (plus the manifest itself), rejects unexpected files, symlinks, hardlinked files and nonregular files, and reports the result in JSON. Exit 0 means integrity verified only; exit 2 means refused, exit 3 means unsupported platform. Empty directories are not part of the file inventory. Do not interpret the result as an installation, isolation or production approval.

After the trusted operator has independently staged the kit in a root-controlled, quiescent location according to the original instructions, the same verifier can be run with `--operator-snapshot` to additionally check root ownership and absence of group/other write bits on the kit, its files, subdirectories and ancestors. This mode neither changes ownership nor elevates privileges. It is a point-in-time check, not protection against concurrent changes, and does not assess ACLs, mounts, namespaces, service identity or installer admission. The operator must still follow the original R192-README.md and preserve all safeguards.

L'outil vérifie le kit avant sa remise à l'opérateur. Il ne copie ni n'installe le moteur et ne modifie pas les permissions. Douze tests synthétiques locaux ont réussi ; la vérification du kit réel a ensuite réussi dans le parcours CLI intégré ; sept contrôles supplémentaires ont ensuite validé le cas positif et les refus de permissions avec des droits Linux réels sur un kit synthétique de 114 fichiers, dans un conteneur de travail isolé. Le cas positif sur le vrai kit R192 reste à qualifier. [Preuves](../dist/r192-distribution/evidence/operator-snapshot-tests.log). [Journal des tests](../dist/r192-distribution/evidence/verify-handoff-r192-tests.log).

## 5. Evidence and feedback / Preuves et retours

[Recorded PyPI acquisition and installation](https://github.com/mmxb88/CTXVYR-public/tree/71b09e80ff50436e7c0f3ea04b3abd2452009cfd/dist/r192-distribution/evidence/2026-12-06-pypi-linux-x86_64): 29 third-party wheels, 114 files, 41 installed distributions, clean pip check. This guide is a documentation of the verified preparation procedure; the exact commands as assembled here have not been rerun as a new end-to-end test.

[Report success or failure / Signaler un succès ou un blocage](https://github.com/mmxb88/CTXVYR-public/issues/new?template=pilot-feedback.md). Share synthetic sanitized data only. For a vulnerability use [SECURITY.md](../SECURITY.md).

Copyright (c) 2026 Maher Daoud Brikci. MIT.
