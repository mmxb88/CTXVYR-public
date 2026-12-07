# CTXVYR — Native Windows launcher (experimental)

[Validation receipt](native-launcher-evidence.json) · [SHA-256](SHA256SUMS.txt) · [Source](Launcher.cs) · [Native tests](https://github.com/mmxb88/CTXVYR-public/actions/runs/47763966080).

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
