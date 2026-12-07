# CTXVYR R192 — Windows native research candidate

Status: diagnostic prototype only. Native Windows remains unqualified.

Target selected for investigation: Windows x64, CPython 3.13 x64 with pip. This does not change the Linux R192 target or the previously released preparation assistant.

From a trusted checkout, run the read-only probe with the intended interpreter:
```powershell
python -B windows_probe_r192.py
```
Exit 0 means only basic target prerequisites passed; exit 3 means they did not. The probe runs pip's version command without installing or downloading anything. Tk module presence is not a GUI test. It does not assess actual Windows wheel compatibility, privileges, ACLs, isolation, or installation.

## Qualification gates

1. Native Windows target probe and evidence on real Windows.
2. Separate wheel inventory and hash-pinned Windows lock, including platform-specific conditional dependencies. Never reuse the Linux lock as a Windows lock.
3. Inspect all 12 project wheels for OS-specific assumptions and identify the subset portable without modifications.
4. Establish Windows path, file ownership/ACL, local IPC, service identities and isolation threat model. Do not treat a Windows ACL or named pipe as an automatically equivalent substitute for the Linux Unix socket guard, UID checks or namespaces.
5. Qualify a nonprivileged isolated portable candidate; only then consider a distinct installation workflow, independent safety evidence and GUI integration.

The Linux installer is not authorized for native Windows. No product package has been modified, no Windows installation attempted, and no Windows support claim is made.

## Evidence

12 unit tests passed under Linux CPython 3.13.5 with simulated target data. The actual local diagnostic exited 3 because the environment is Linux. See [tests](tests.log) and [local report](local-probe.json).

## Français

Premier diagnostic de la cible Windows x64 / CPython 3.13. Aucun téléchargement ni installation. Les tests Windows sont simulés ; une qualification native, un inventaire des dépendances propre à Windows et des protections adaptées restent nécessaires. Ne pas contourner les contrôles Linux.
