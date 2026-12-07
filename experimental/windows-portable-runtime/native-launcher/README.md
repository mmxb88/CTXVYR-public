# CTXVYR — Native Windows launcher (experimental)

**Network fix 1 (2026-12-07):** the latest `CTXVYR.exe` explicitly uses TLS 1.2 in its own process and reports the failing HTTPS endpoint plus nested network error types/status. No certificate checks disabled or Windows settings changed. Six CI scenarios passed; the reported Windows 10 desktop issue remains to be retested. [Current network-fix receipt](network-fix-evidence.json) · [CI](https://github.com/mmxb88/CTXVYR-public/actions/runs/47764744735). The [first version](https://github.com/mmxb88/CTXVYR-public/tree/797595b9d4ada123178827dd0eaed94cbf3074b7/experimental/windows-portable-runtime/native-launcher) is historical.

[Initial validation receipt (historical)](native-launcher-evidence.json) · [SHA-256](SHA256SUMS.txt) · [Source](Launcher.cs) · [Native tests](https://github.com/mmxb88/CTXVYR-public/actions/runs/47763966080).

## Français

1. Téléchargez `CTXVYR.exe` depuis ce dossier GitHub et vérifiez son SHA-256 publié avant toute exécution.
2. Placez-le dans un nouveau dossier local de confiance non partagé. Windows x64 avec .NET Framework et ses assemblies standard est nécessaire. Aucun Python préinstallé ni droit administrateur demandé.
3. Ouvrez le programme si votre politique de sécurité l'autorise. Choisissez **Préparer et ouvrir**, puis autorisez les téléchargements manquants si vous êtes d'accord : Python officiel depuis python.org et CTXVYR depuis GitHub (31,6 Mo au total).
4. Le lanceur vérifie les tailles et SHA-256 des archives et ouvre la démo graphique. Les prochains lancements peuvent utiliser **Ouvrir hors ligne**. Le cache conserve les ZIP originaux; chaque lancement extrait dans un dossier de travail neuf et le nettoie à la fermeture.
5. En cas de corruption, le lanceur refuse le cache. Ne contournez pas les contrôles. Le lanceur n'est pas signé : ne désactivez pas SmartScreen ou les règles de votre organisation.

## English

Verify the published SHA-256, place the executable in a fresh trusted non-shared local directory, and open it only if allowed by your Windows security policy. A compatible .NET Framework installation on Windows x64 is required. Choose **Prepare and open** and explicitly approve missing downloads. After preparation, **Open offline** disables launcher downloads. No Python installation, pip, registry modifications or PowerShell execution required by the launcher. No third-party runtime binaries rehosted.

## Validation and limits

Five scenarios passed on Windows Server 2025, including real upstream downloads, three real synthetic engine GUI modes on cached archives, refusal gates and bilingual WinForms controls. The test harness references the exact compiled EXE assembly. The actual graphical consent dialog, Explorer double-click, clean host without Python, and Windows 10/11 desktop usability have not been independently tested. Unsigned experimental binary, not a production installer or sandbox. Trusted folder and exclusive operator control required. Offline mode is not OS-level network isolation. The fixed official runtime version is not a claim of latest security patch. Existing Quick Demo and PowerShell bootstrap remain available. CTXVYR source MIT; upstream components retain their own notices.

The native build uses the installed x64 .NET Framework compiler with references to System.Net.Http, System.IO.Compression, System.IO.Compression.FileSystem, System.Windows.Forms and System.Drawing. See the preserved CI workflow for the exact compile command.

## Manual cache preparation / Préparation manuelle du cache

If automatic HTTPS retrieval fails but downloads work in your browser, close CTXVYR, create a `cache` directory beside the EXE and save these two original ZIPs inside it without extracting or renaming them:

- [python-3.13.17-amd64.zip](https://www.python.org/ftp/python/3.13.17/python-3.13.17-amd64.zip) — SHA-256 `b26ca4b4ee51e157836049934d2b8eabd55939be296f3130254251b6df96ec2f`.
- [CTXVYR-R192-Windows-Quick-Demo.zip](https://raw.githubusercontent.com/mmxb88/CTXVYR-public/0e407fb8ba94170133d15e6b9672688c938b8795/dist/windows-quick-demo/CTXVYR-R192-Windows-Quick-Demo.zip) — SHA-256 `b61dfa34a7126fb18a569b1eab0cf038163848071fdb007421ba4235271a5a07`.

Open the verified EXE and select **Open offline / Ouvrir hors ligne**. The same size and SHA-256 checks are performed before any archive extraction. No GitHub login required. Do not bypass certificate errors or Windows protection. If the browser download fails too, report the error. This route is based on the tested offline cache path; desktop browser downloads are not independently verified.
