# Start here

[Français](start-here.fr.md) · [Product overview](../README.md) · [Security](security.md)

CTXVYR is free experimental software. Choose one path; the packages are separate and are not interchangeable. Start with synthetic data.

## 1. Choose your goal

| Goal | Path |
| --- | --- |
| Try the original router with buttons on Windows | [Windows graphical demonstration](#windows-graphical-demonstration) |
| Explore the consolidated local Linux engine | [Linux R192 preview](#linux-r192-preview) |
| Evaluate a local MCP integration | [MCP developer pilot](#mcp-developer-pilot) |
| Install the older Python alpha | [PyPI alpha](#pypi-alpha) |

## Windows graphical demonstration

**Scope:** three fixed synthetic demonstrations, not a full Windows installation. Verified on Windows Server 2025 x64, CPython 3.13.17 and Tk 8.6. Desktop Windows 10/11 remains unqualified.

### Experimental option without preinstalled Python

[**CTXVYR.exe graphical launcher**](../experimental/windows-portable-runtime/native-launcher/README.md): retrieves the pinned upstream archives after consent, then supports offline reuse. Requires compatible x64 .NET Framework; unsigned, tested on Windows Server 2025, not yet qualified on Windows 10/11 desktop. Do not bypass OS security warnings or policies. The ZIP below remains the reference path for users with Python already installed.

### Recommended: one download

1. Ensure trusted native CPython 3.13 x64 with Tk and the `py` launcher are installed. No administrator rights needed.
2. [Download Windows Quick Demo](https://raw.githubusercontent.com/mmxb88/CTXVYR-public/main/dist/windows-quick-demo/CTXVYR-R192-Windows-Quick-Demo.zip) (399,458 bytes).
3. Before extracting, verify its SHA-256 in PowerShell:

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\CTXVYR-R192-Windows-Quick-Demo.zip
```

Expected: `b61dfa34a7126fb18a569b1eab0cf038163848071fdb007421ba4235271a5a07`. [Published receipt](../dist/windows-quick-demo/package-receipt.json). Stop on mismatch.
4. Extract the complete ZIP into a new trusted, non-shared local directory. Double-click `Start-CTXVYR.cmd`. Both bundled archives are verified and preselected.
5. Choose a demonstration: retrieve context, verify a correct answer or reject an invented value. The intended rejection counts as a successful demo.

No additional CTXVYR download or pip installation. If `py` is missing, use the full path to your trusted Python 3.13 x64 interpreter with `-I -B launch.py --lang en`. Python is not bundled. Both CMD scripts were tested in preflight mode; interactive double-click and Windows 10/11 remain unqualified. [Evidence](../dist/windows-quick-demo/package-tests.log).

<details>
<summary>Alternative: use three separate files</summary>

1. Use a trusted native CPython 3.13 x64 with Tk and an ordinary user account. Create a new trusted, non-shared folder.
2. Save these three files in that folder. Keep both ZIPs unextracted.

   - [Windows demo ZIP](https://github.com/mmxb88/CTXVYR-public/raw/7d8939aeb9d1f7de002bfd2801476a2d01d70746/dist/windows-router-preview/CTXVYR-R192-Windows-Router-Demo.zip) — 33,020 bytes.
   - [Original R192 ZIP](https://github.com/mmxb88/CTXVYR-public/releases/download/r192-linux-preview/CTXVYR-R192-distribution-preview.zip) — 372,858 bytes.
   - [Graphical launcher](https://github.com/mmxb88/CTXVYR-public/raw/ce4e4968b8ba8e6d5c08a4275e22c45e5bfea6de/dist/windows-router-preview/gui_windows_demo.py) — save as `gui_windows_demo.py`.

3. Verify SHA-256 before executing anything. Open PowerShell in the folder and run `Get-FileHash -Algorithm SHA256 -LiteralPath .\gui_windows_demo.py` and the same command for each downloaded ZIP. Compare with the table.

| File | SHA-256 |
| --- | --- |
| Windows demo ZIP | `8c2e1fb2382112e3cef7b8aa705b43965ee533eb547f43886bf5aca9b2b4ad11` |
| Original R192 ZIP | `4eddd6b22ed595b226138b8f592c70abebcf4b4510d4db0f45e357b12985dba6` |
| GUI script | `0a97ec4a171f7d1f3ea3505de0a88fdd375473a26127136b9022880242eeda47` |

4. Run:

```powershell
py -3.13 -I -B gui_windows_demo.py --lang en
```

If the Python launcher is unavailable, substitute the full path to your trusted CPython 3.13 executable. Select both ZIPs in the window and choose a button.

| Button | Expected result |
| --- | --- |
| Retrieve context | Quebec and synthetic budget returned; absent key reported missing |
| Verify correct answer | Accepted |
| Reject invented answer | Refused, displayed as a successful demonstration |

All modes use temporary synthetic data. No action is authorized. A failed checksum, unexpected result or platform error is a reason to stop, not bypass the check. Use a trusted local TEMP directory. No administrator access or pip installation is needed for the demonstration.

[Command-line alternative and limitations](../dist/windows-router-preview/README.md) · [GUI evidence](../dist/windows-router-preview/windows-gui-evidence.json).

</details>

## Linux R192 preview

**Scope:** consolidated experimental Linux x86-64 / CPython 3.13 distribution, including CLI and local dashboard. Preparation and installation are different steps.

1. [Download R192](https://github.com/mmxb88/CTXVYR-public/releases/download/r192-linux-preview/CTXVYR-R192-distribution-preview.zip) and the [preparation assistant ZIP](https://github.com/mmxb88/CTXVYR-public/raw/6023ad9a01202a7e815cc966668fe701f8589282/dist/r192-distribution/assistant/CTXVYR-R192-preparation-assistant.zip).
2. Verify both archives against the [R192 receipt](r192-release-notes.md) and [assistant receipt](../dist/r192-distribution/assistant/README.md).
3. Extract only the assistant into a trusted workspace; verify its internal manifest. Run from the assistant directory as an unprivileged user with Python 3.13, pip and Tk:

```sh
python3.13 -B gui_prepare_r192.py --lang en
```

4. Select the original R192 ZIP and a fresh absolute workspace. Use the exact offline cache or explicitly confirm the pinned PyPI download. A successful preparation verifies 114 files; it does not install the engine.
5. For installation, follow the operator-controlled handoff and bundled guide in an isolated Linux environment. Never bypass the original trust or ownership requirements.

[Detailed R192 preparation and installation](r192-quickstart.md) · [Qualification](r192-preview.md).

## MCP developer pilot

For a focused synthetic local MCP evaluation, use [R19 quickstart](r19-quickstart.md). The public alpha's standard MCP interface instead requires an existing project journal and valid session JSON; see [agent-assisted MCP setup](../llms-install.md). Neither is a hosted remote endpoint.

For the exact PyPI alpha indexed in the MCP Registry, follow the [synthetic session setup and recorded MCP exchanges](https://github.com/mmxb88/CTXVYR-public/blob/f26086cb0142a117d08256ec6323095bbd2b8442/docs/freemcp-a6/README.md). The launch command must include the prepared session: `uvx ctxvyr==0.1.0a6.post1 mcp --config /absolute/path/to/session.json`. On Linux, the pinned package [listed four tools with the prepared session and refused to start without it](registry/README.md#local-startup-comparison-2026-12-08-utc). This is local evidence, not a new VerifyMCP scan.

## PyPI alpha

Separate experimental version 0.1.0a6.post1. Use an isolated Python environment and the [installation guide](installation.md), including the hash-pinned option.

```sh
python -m pip install ctxvyr==0.1.0a6.post1
ctxvyr --version
```

This checks the installed version, not full functionality or platform qualification.

## Feedback

[Report success or a blocker](https://github.com/mmxb88/CTXVYR-public/issues/new?template=pilot-feedback.md). Do not share secrets or personal journals.

This guide reorganizes previously documented procedures; it has not been rerun as a new end-to-end qualification. No production certification.
