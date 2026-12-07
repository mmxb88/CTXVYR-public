# R192 Windows portability audit

The exact public Linux archive and all 12 internal wheel SHA-256 values were verified. 117 Python source files in wheels and 67 external app/installer Python files were parsed (184 total). 76 files have at least one heuristic finding. The 12 project wheel metadata requirements were compared with the 12 project wheels and 30 third-party Windows candidate versions: 24/24 exact declared requirements have matching versions. This is a metadata comparison, not a Windows installation or a complete extras-resolution proof.

| Component | Python files | POSIX imports | Platform API references | Linux literals | Semantics review |
|---|---:|---:|---:|---:|---:|
| ctxvyr | 47 | 1 | 6 | 2 | 9 |
| ctxvyr-adaptive-mcp | 4 | 1 | 2 | 0 | 1 |
| ctxvyr-adaptive-sdk | 6 | 1 | 2 | 0 | 1 |
| ctxvyr-broker | 3 | 1 | 13 | 0 | 9 |
| ctxvyr-cognitive | 7 | 1 | 11 | 0 | 8 |
| ctxvyr-local-mcp | 6 | 0 | 0 | 0 | 0 |
| ctxvyr-merkle-mcp | 12 | 4 | 8 | 1 | 8 |
| ctxvyr-router | 4 | 0 | 0 | 0 | 0 |
| ctxvyr-segmented-mcp | 12 | 1 | 8 | 0 | 8 |
| ctxvyr-service | 7 | 3 | 19 | 1 | 18 |
| ctxvyr-watchdog | 7 | 4 | 9 | 1 | 13 |
| ctxvyr-watchdog-mcp | 2 | 0 | 0 | 0 | 1 |

## Next design gates

- File trust: handle-based inspection of reparse points, DACL/owner validation, atomic updates and locking. No no-op substitute for fcntl, UID or no-follow checks.
- IPC: authenticated local named-pipe design with explicit security descriptors and peer identity verification. Do not equate loopback TCP or mere AF_UNIX availability with the existing Unix peer-credential boundary.
- Process lifecycle: Job Objects, limits, descendant containment and cancellation, independently evaluated before equivalence claims.
- Scope: router and local MCP had no direct heuristic hits but depend on components with findings. A pure-data subset may be investigated separately; no wheel is certified portable.
- Keep the existing Linux installation and isolation guards unchanged.

Evidence: [successful run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47730037347), [initial failed run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47729961104). Initial audit stopped on a root-relative path matching assumption, then passed after correction. [Machine summary](portability-audit.json), [per-file findings](portability-findings.json). No product execution, installation or wheel changes. No new Windows qualification claim.
