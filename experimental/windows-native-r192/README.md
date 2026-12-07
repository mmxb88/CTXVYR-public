# CTXVYR R192 — Windows native research candidate

Status: native Windows target probe and binary dependency acquisition verified. Engine installation, runtime and isolation remain unqualified.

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

12 unit tests passed under Linux CPython 3.13.5 with simulated target data. The actual local diagnostic exited 3 because the environment is Linux. A subsequent native Windows Server 2025 x64 / CPython 3.13.17 runner passed the target probe. See [tests](tests.log) and [local report](local-probe.json).

## Français

Premier diagnostic de la cible Windows x64 / CPython 3.13. Aucun téléchargement ni installation. Les tests initiaux étaient simulés ; le diagnostic Windows natif et l'acquisition de 30 roues ont ensuite réussi. L'installation et les protections adaptées restent à qualifier. Ne pas contourner les contrôles Linux.

## Native dependency evidence

[Windows Actions run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47729556052) obtained all 30 binary wheels using native Windows Server 2025 x64 and CPython 3.13.17. All filenames and downloaded SHA-256 digests matched official non-yanked PyPI release metadata. All 25 universal baseline wheels matched the Linux manifest byte digests; four Windows-specific binary alternatives were selected at unchanged versions. MCP required pywin32>=310 and the resolver selected 312. Colorama was not selected by the resolver for this exact environment and package set. The resolver checked dependencies with native environment markers; the separate metadata check covers base requirements (empty extra marker). The full product wheel dependency closure has not yet been inspected.

[Inventory receipt](windows-wheel-inventory.json) · [Candidate hash-pinned third-party lock](windows-sdk-candidate.lock) · [Wheel checksum manifest](windows-wheel-SHA256SUMS.txt). This lock is a research candidate, scoped to this Windows x64 CPython 3.13 target. It excludes the 12 CTXVYR project wheels and must not be used as proof of engine installation, Windows 10 support, security or production readiness. The wheel bytes were downloaded on an ephemeral runner but were not retained as a public artifact. No installation took place. Do not reuse the Linux installer.

## Internal component review

[Static portability audit](portability-audit.md): exact 12 R192 wheels and 184 Python files inspected. Windows-specific file-trust, IPC and process isolation work remains mandatory. No runtime portability claim. The candidate dependency versions cover the exact declared project-wheel metadata requirements.

## Windows path syntax gate

[Module](windows_path_policy.py) · [Tests](windows-path-policy-tests.log) · [Receipt](windows-path-policy-evidence.json). Nine local Linux unit tests passed. The conservative lexical gate accepts only ASCII restricted component names and absolute drive-letter paths, rejects ambiguous names and supplied reparse/device attributes. It deliberately does not establish filesystem trust. Drive mapping, real NTFS attributes, hardlinks, owner SID, DACL, handle identity and races remain outside this module. No Windows-native execution or integration into the engine. The next gate is a read-only Windows handle-based filesystem probe, not a permission bypass.

## Native NTFS handle snapshot

[Module](windows_handle_probe.py) · [Native test receipt](windows-handle-probe-evidence.json) · [Run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47731133981). Seven real Windows Server 2025 x64 / CPython 3.13.17 tests passed in 0.035 s on temporary NTFS fixtures. The probe uses CreateFileW with OPEN_EXISTING and OPEN_REPARSE_POINT, inspects each path prefix, compares handle-based volume and final path metadata, refuses reparse points, hardlinked regular files, unexpected object types and non-descendant paths. See Microsoft Win32 API documentation for CreateFileW, GetVolumeInformationByHandleW and GetFinalPathNameByHandleW. This is a read-only snapshot on a quiescent filesystem, not a race-proof traversal or authorization mechanism. It closes handles before returning. Owner SID, DACL, effective access, drive substitution, concurrent adversaries, process isolation and real engine integration remain unqualified. The next gate is read-only owner/DACL inspection on actual handles.

## Native Windows owner SID and DACL snapshot

[Module](windows_acl_probe.py) · [Test receipt](windows-acl-probe-evidence.json) · [Run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47731636507). Nine native tests passed in 0.043 s on Windows Server 2025 x64 / CPython 3.13.17. GetSecurityInfo reads the owner and DACL from a file handle opened with READ_CONTROL and FILE_READ_ATTRIBUTES. The prototype checks an optional expected owner SID, refuses absent or NULL DACLs, and reports SDDL and object identity. It does not change security descriptors; one test intentionally sets a NULL DACL on a disposable fixture only. This is a single-file snapshot, not an ancestor inspection, ACL policy evaluator or authorization mechanism. DACL protection is reported, not enforced. Effective access, ACE evaluation, trusted identity policy, concurrent mutation resistance and engine integration remain unqualified. Keep raw SDDL/SID reports local. Next gate: conservative ACL policy evaluation with native denial tests and explicit trusted principals, without claiming Linux equivalence.

## Restrictive native DACL snapshot policy

[Module](windows_acl_policy.py) · [Receipt](windows-acl-policy-evidence.json) · [Run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47732729287). Thirteen tests passed in 0.021 s under Windows Server 2025 x64 / CPython 3.13.17. The prototype uses native SDDL conversion and ACE inspection. It requires an explicit protected nonempty DACL with simple explicit allow ACEs, rejects unsupported/inherited/deny ACEs, and permits only a narrow read-rights mask for trustees other than the configured account-like owner SID and SYSTEM. One actual disposable NTFS file was tested first with restricted read rights for Everyone and then with write rights for Everyone; the latter snapshot was refused. The first run had one fixture-preparation failure due to an unavailable Windows PowerShell security module; native token-based fixture preparation resolved it without changing the policy source. This is a snapshot policy, not effective-access verification or a general ACL evaluator. Account-like SID format alone cannot distinguish a user from a group; trusted principal identity must be established independently. Ancestor ACLs, delete-child permissions, privileges and races remain unqualified. No product integration. Next gate: independent trusted-account verification and a combined path/ACL handle contract, followed by native locking.

## Native exclusive file lock

[Module](windows_file_lock.py) · [Receipt](windows-file-lock-evidence.json) · [Run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47734727443). Eight native tests passed in 0.365 s on Windows Server 2025 x64 / CPython 3.13.17. The module uses LockFileEx and UnlockFileEx for a fixed nonblocking exclusive one-byte range on an existing ordinary single-link NTFS file; no file content is written. Actual child processes confirmed contention, independent files, release after exception and release after forced termination. Missing files are not created. The primitive is not an authorization decision, a race-proof path open or a general replacement for POSIX flock. Callers require a trusted quiescent path and a stable file identity; ancestor ACL composition and trusted principal verification remain open. Next gates include composing the file trust contract and native authenticated IPC. No engine integration or Windows 10 qualification.

## Native process-token user binding

[Module](windows_identity.py) · [Receipt](windows-identity-evidence.json) · [Run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47734988667). Five real Windows Server 2025 x64 tests passed in 0.009 s. The prototype reads TokenUser from the current process token, compares its SID exactly with the configured account-like owner SID, refuses broad or mismatched SIDs, and refuses the calling thread if an impersonation token is present. A genuine self-impersonation/reversion test confirms refusal and subsequent recovery. No privilege adjustment or account lookup. This proves a narrow process-user binding, not a trusted-account enrollment policy, effective access, token privilege restriction or filesystem authorization. No raw SID values appear in test evidence. Next gate: compose the identity, path and DACL checks into a retained-handle contract and test ancestor trust before product integration.

## Composed retained-handle lock contract

[Module](windows_guarded_lock.py) · [Receipt](windows-guarded-lock-evidence.json) · [Run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47735354321). Nine native Windows Server 2025 x64 tests passed in 0.192 s. The prototype composes process-token identity, fixed NTFS volume and path-prefix snapshots, restrictive DACL evaluation of the configured root and descendants, and an exclusive one-byte lock on an existing dedicated file. All opened handles remain retained during the context, and the same protected handles are checked again after lock acquisition. Native tests cover unsafe root/file write rights, unsafe parent delete-child rights, incorrect identity, hardlink and junction refusal, process contention and exception release. No product file contents are written. External ancestors require independent operator trust; the prototype does not establish effective access, complete filesystem trust, atomic traversal or resistance to concurrent ACL/namespace mutation. No integration or Windows 10 qualification. Next: authenticated local IPC research with explicit named-pipe security and peer identity tests, followed by process containment; retain the open filesystem-trust gates before any production use.

## One-shot local named pipe identity probe

[Module](windows_named_pipe.py) · [Receipt](windows-named-pipe-evidence.json) · [Run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47735913031). Eight native Windows Server 2025 x64 tests passed in 0.316 s. A local inbound named pipe uses an explicit protected DACL for the configured process user and SYSTEM, first-instance creation, nonblocking message mode and PIPE_REJECT_REMOTE_CLIENTS. The server reads only a fixed bounded handshake, obtains the actual client token user SID with ImpersonateNamedPipeClient, reverts impersonation and compares the SID. Failure to revert terminates the process; this is a standalone experimental probe, not a library for production use. Actual subprocess tests cover same-user success, anonymous refusal, malformed and oversized messages, first-instance collision, invalid remote name, owner refusal and timeout. No remote SMB connection or distinct-user connection was tested. No mutual server authentication, same-SID executable authentication, resistance to handle delegation, application protocol, DoS qualification, engine integration or Windows 10 qualification. Next gate: Job Objects containment and further IPC trust tests. See [CreateNamedPipeW](https://learn.microsoft.com/en-us/windows/win32/api/namedpipeapi/nf-namedpipeapi-createnamedpipew) and [ImpersonateNamedPipeClient](https://learn.microsoft.com/en-us/windows/win32/api/namedpipeapi/nf-namedpipeapi-impersonatenamedpipeclient).

## Native Job Object lifecycle primitive

[Module](windows_job_object.py) · [Receipt](windows-job-object-evidence.json) · [Run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47736920677). Seven tests passed in 0.263 s on native Windows Server 2025 x64 with CPython 3.13.17. Synthetic Python workers start suspended, are assigned to a fresh unnamed Job Object, checked for membership, then resumed. Active process limit, configured memory limit readback, bounded wait, normal exit code and primary worker kill-on-close were tested. The one-slot limit prevents a successful child exit in the tested scenario; two slots permit it. Memory pressure enforcement, live descendant termination and adversarial breakaway remain untested. The prototype is not a sandbox, inherits the process environment/token, and does not restrict network or filesystem access. Do not run untrusted scripts with it. All eight research security primitives now have prototypes, not a complete Windows product. Next gates: strengthen lifecycle tests, resolve outstanding file trust and IPC authentication gaps, then consider integration with an explicitly scoped Windows engine candidate.

## Actual Job Object resource enforcement

[Additional tests](test_windows_job_enforcement.py) · [Receipt](windows-job-enforcement-evidence.json) · [Run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47737436266). Three additional tests passed in 0.184 s on native Windows Server 2025 x64 / CPython 3.13.17, using the unchanged SHA-pinned Job Object primitive. A synthetic 160 MiB allocation was committed and touched with a 256 MiB job cap (exit 42); the identical script caught MemoryError with a 128 MiB cap (exit 73). One live direct descendant was opened with query/synchronize-only rights and checked for membership in the same job. Both retained process handles were unsignaled before job close and signaled after it. This closes the narrow memory-pressure and direct-descendant test gaps, not the aggregate-memory, adversarial escape, deeper-tree or sandbox gates. Earlier seven tests were not replayed. No product integration or Windows 10 qualification. Next gate: bounded resource and lifecycle tests complete for this scope; prioritize mutual IPC authentication and filesystem trust composition before integrating a Windows engine candidate.
