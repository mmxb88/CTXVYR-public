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
