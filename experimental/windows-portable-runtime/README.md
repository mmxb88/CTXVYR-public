# Windows portable runtime research

Status: **relocation probe passed; public portable distribution not released**.

[Native run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47756607143) · [Receipt](runtime-relocation-evidence.json) · [Test log](runtime-relocation-tests.log).

The existing Quick Demo remains the supported experimental download path and requires preinstalled CPython 3.13 x64 with Tk. Python's documented embeddable ZIP excludes Tcl/Tk: https://docs.python.org/3.13/using/windows.html#the-embeddable-package. This research copies the necessary full-runtime components from the trusted CI interpreter into a fresh relocated directory, omitting site-packages and bytecode. It is not a claim that the official embedded ZIP contains Tk.

On Windows Server 2025 x64 / CPython 3.13.17, four tests passed in 4.649 s. 3,404 staged files (78,834,217 uncompressed bytes) were inventoried and rehashed unchanged. A system-only PATH and removal of Python/Tcl environment overrides were used. The local interpreter prefixes, six relevant module origins, Tcl/Tk script library locations and loaded Python/Tcl/Tk/SQLite DLL paths matched the relocated runtime. All three real GUI modes of the unchanged SHA-pinned Quick Demo executed successfully. The manifest digest is recorded; the full inventory and binary runtime are not distributed.

## Release gates

1. Obtain runtime components from authenticated official release material rather than treating a CI cache copy as a redistributable product. Preserve exact source hashes and version information.
2. Review applicable PSF, Tcl/Tk, SQLite, Microsoft runtime and other bundled-component notices and redistribution conditions. Do not label third-party binaries as CTXVYR MIT code.
3. Build a relocatable package with a local-interpreter launcher and complete manifest. Test on a clean target with no installed Python, including dependency provenance, GUI, child interpreter origins and failure behavior.
4. Qualify desktop Windows 10/11 separately. Retain synthetic-only scope; no production isolation or actual user-journal access claim.

No registry changes, installer, runtime binary publication or changes to the existing Quick Demo were made. The build script is research-only and assumes a trusted CI source and destination; it is not an end-user installer.

## Official full runtime qualification — 2026-12-07

The follow-up uses the official [Python 3.13.17 release](https://www.python.org/downloads/release/python-31317/) and [Windows manifest](https://www.python.org/ftp/python/3.13.17/windows-3.13.17.json), rather than copying the CI cache. The full x64 ZIP listed under pythoncore-3.13-64 includes Tcl/Tk. Both manifest and ZIP hashes matched the pinned publisher values; the extracted python.exe Authenticode result was Valid, signer Python Software Foundation. The ZIP is 31,162,518 bytes; 3,161 extracted files total 114,598,411 bytes. All files rehashed unchanged after four tests (5.027 s), including three real GUI modes. Selected module/DLL origins resolved inside the extracted runtime. The first run failed closed because the expected manifest SHA-256 was transcribed incorrectly; the corrected run passed without weakening checks.

[Evidence](official-runtime-evidence.json) · [Notice inventory](official-runtime-notices.json) · [Run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47761486412).

### Distribution decision

The archive includes Python's LICENSE.txt and additional third-party notice candidates (46 file paths, including pip and Tk). Preserve upstream bytes and notices. This is a filename/hash inventory, not legal clearance or a full SBOM. [PSF license and incorporated components](https://docs.python.org/3.13/license.html), [Tcl/Tk licensing](https://www.tcl-lang.org/about/support.html), and [Microsoft C++ redistribution terms](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files) require component-specific review before CTXVYR republishes a runtime. No third-party binary has been published in this step. Prefer a consent-based first-launch download directly from python.org with exact pinned digest, original notices and a local runtime launcher, rather than rehosting Microsoft or other third-party files. Keep the existing Quick Demo available. Test on a clean desktop Windows host without installed Python before claiming autonomous desktop compatibility.

## Consent-based first launch

[Bootstrap script and guide](bootstrap/README.md) · [Evidence](bootstrap/bootstrap-evidence.json) · [Native run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47762407795).

Five scenarios passed on Windows Server 2025: empty offline cache, declined consent, authorized first launch, offline execution of three real synthetic GUI modes, and corrupt cache refusal. The script downloads exact upstream Python and the existing Quick Demo, verifies size and SHA-256, extracts both into a new work directory per launch, and cleans it afterward. It does not redistribute Python or change execution policies. This is an experimental PowerShell entry point, not an unsigned-policy workaround, clean desktop certification or double-click launcher. The existing Quick Demo remains unchanged.
