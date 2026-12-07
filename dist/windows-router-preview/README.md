# CTXVYR R192 - Windows synthetic router demo

Experimental research demonstration, NOT a Windows product, installer, sandbox or production release. MIT license. Uses original R192 a7 core and router via a fixed authenticated Job Object worker. Synthetic region/budget/missing keys only; no user journal, model call or general command interface.

## Recommended: one ZIP / Recommandé : un ZIP

[Download the complete Quick Demo](https://raw.githubusercontent.com/mmxb88/CTXVYR-public/main/dist/windows-quick-demo/CTXVYR-R192-Windows-Quick-Demo.zip) · [Published checksum](../windows-quick-demo/SHA256SUMS.txt) · [Guide](../../docs/start-here.fr.md#démonstration-graphique-windows). The separate archives and launcher below remain available as an alternative.

## Start with the graphical demo / Commencer par l'interface graphique

[English step-by-step guide](../../docs/start-here.md#windows-graphical-demonstration) · [Guide français](../../docs/start-here.fr.md#démonstration-graphique-windows).

The GUI is the suggested path for new users who want to try the three fixed synthetic scenarios. The CLI procedure below is an alternative. Both use the same pinned demo and R192 ZIPs.

## English — command-line alternative

1. Verify the demo ZIP SHA-256 against the published receipt before extracting into a new trusted, non-shared local directory. Use an ordinary account without elevation.
2. Download the [original R192 archive](https://github.com/mmxb88/CTXVYR-public/releases/download/r192-linux-preview/CTXVYR-R192-distribution-preview.zip), 372858 bytes, SHA-256 `4eddd6b22ed595b226138b8f592c70abebcf4b4510d4db0f45e357b12985dba6`. Verify and save it as `R192.zip` in the demo directory. Do not extract this second ZIP or run its Linux installer.
3. With native CPython 3.13 x64 already installed, open PowerShell in the demo directory:

   ```powershell
   py -3.13 -I -B demo_windows.py lookup
   py -3.13 -I -B demo_windows.py verify-correct
   py -3.13 -I -B demo_windows.py verify-incorrect
   ```

   If the launcher is unavailable, use your trusted Python 3.13 executable instead of `py -3.13`. No pip install, elevated privileges or external SDK downloads required. Do not add extra files to the kit.
4. The commands report JSON. The first two accept expected data; the third deliberately refuses an invented value. Exit 0 means expected behavior, including intentional refusal; exit 2 means failure/refusal of the demo itself. Each run creates its own temporary synthetic journal, checks its main database digest inside the worker and closes the job. Failure may leave temporary files.

## Francais

1. Verifier le SHA-256 du ZIP de demonstration dans le recu publie. Extraire dans un nouveau dossier de confiance non partage, avec un compte ordinaire.
2. Telecharger l'archive R192 originale indiquee ci-dessus, verifier son empreinte et l'enregistrer sous `R192.zip` dans le dossier. Ne pas extraire cette deuxieme archive ni lancer son installateur Linux.
3. Avec CPython 3.13 Windows x64 deja installe, ouvrir PowerShell dans le dossier et executer les trois commandes ci-dessus. Aucun pip install ni SDK externe necessaire.
4. Les deux premieres commandes acceptent les donnees attendues; la troisieme refuse une valeur inventee. Le code 0 indique le comportement attendu, le code 2 un echec/refus de la demonstration. Resultats JSON. Aucun journal personnel utilise.

## Scope / Limites

Eight original integration tests passed on Windows Server 2025 x64 / CPython 3.13.17: https://github.com/mmxb88/CTXVYR-public/actions/runs/47748460754. Package-specific evidence is separate. Desktop Windows 10/11 compatibility, full installation, filesystem/network isolation, production key protection and actual user-journal access remain unqualified. Same-account worker uses authenticated but unencrypted IPC. A digest manifest detects inconsistent bytes, not hostile replacement of both manifest and files. Trusted directory, interpreter and operator required; no race-free filesystem or hostile-code guarantee. Do not use for confidential or production data. Original Linux archive unchanged.

## Optional graphical launcher / Lanceur graphique facultatif

[Download GUI source](gui_windows_demo.py) · [Evidence](windows-gui-evidence.json) · [Native tests](https://github.com/mmxb88/CTXVYR-public/actions/runs/47750534127).

Save `gui_windows_demo.py` in a trusted directory **outside** the extracted CLI kit. Keep both original ZIPs unextracted. With native CPython 3.13 x64 and Tk installed, run `py -3.13 -I -B gui_windows_demo.py --lang fr` (or `--lang en`). Select the two ZIPs and choose one of the three demonstration buttons. Both archive digests are pinned in the GUI; the unchanged CLI demo runs from a new temporary directory. No downloads or installation are performed by the GUI. Do not add this script to the strict CLI kit directory. An ordinary account and trusted TEMP directory are required. Eight automated tests passed on Windows Server 2025; three real Tk button invocations executed the original router worker. The GUI uses synthetic data only and is not a product installer or sandbox. Desktop Windows 10/11, human usability, double-click launch and native file dialogs remain untested.

FR : enregistrer le script dans un dossier de confiance distinct du kit CLI, conserver les deux ZIP sans les extraire, lancer la commande ci-dessus, sélectionner les deux archives et utiliser les boutons. Les résultats attendus sont affichés en français et le détail technique en JSON. Aucun journal personnel, téléchargement automatique ou installation. La compatibilité Windows 10/11 n'est pas encore qualifiée.
