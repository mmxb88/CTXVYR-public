# CTXVYR Windows first-launch bootstrap (experimental)

This source-only bootstrap obtains the exact official CPython 3.13.17 x64 full archive (31,162,518 bytes) directly from python.org and the unchanged 399,458-byte CTXVYR Quick Demo from its pinned GitHub commit. No third-party binaries are rehosted by CTXVYR. No administrator, Python installation, pip, registry changes or execution-policy changes are requested.

Use a new trusted, non-shared local directory and an ordinary account on native x64 Windows. Keep the bootstrap script and its cache under your exclusive control. Verify the script against the published source hash before execution. From PowerShell run:

```powershell
powershell.exe -NoProfile -File .\Start-CTXVYR.ps1 -Language fr
```

Approve the missing downloads by typing OUI (French) or YES (English). The program verifies the exact size and SHA-256 before extraction, keeps original ZIPs and notices in cache, and extracts into a fresh work directory on every launch. Do not delete the cache if you wish to use offline mode. For an offline launch add `-Offline`; it refuses an incomplete or corrupt cache instead of making network requests. No automatic repair or replacement of a bad cache. `-Check` checks the local engine prerequisites without showing the GUI; `-SelfTest` exercises the three synthetic modes automatically. `-Consent` is an explicit noninteractive approval of the fixed downloads, for automated tests.

FR : enregistrer le script dans un dossier de confiance. Ouvrir PowerShell dans ce dossier, lancer la commande ci-dessus, puis taper OUI si vous acceptez les téléchargements. Aux démarrages suivants ajouter -Offline pour interdire les téléchargements du lanceur. Aucune installation Python globale. Si une stratégie PowerShell interdit le script, ne la contournez pas : utilisez le Quick Demo existant avec votre Python de confiance ou demandez l'approbation à votre administrateur.

This is not a sandbox or a production product. The host OS still provides its system libraries. No hostile concurrent writer protection, OS-level network isolation, signature validation on every launch, independent clean desktop qualification or assurance of current patch status. Tests use synthetic data only. Existing Quick Demo remains unchanged. CPython is downloaded under its own license and original notices; CTXVYR's source is MIT.
