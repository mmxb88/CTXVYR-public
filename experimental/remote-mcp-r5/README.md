# Remote MCP R5 — persistent project authorization

[Validation run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47769310716) · [Evidence](evidence.json) · [Logs](tests.log).

Four tests passed in 2.009 seconds with the original CTXVYR engine and locked R3 dependencies. Three operator-provisioned synthetic projects belong to two distinct subjects. The read-only catalog selects journals by verified subject and explicit project slug, with opaque internal identifiers. Five MCP tools: list_projects, describe, lookup, audit, inspect. The existing four original engine operations remain read-only.

Actual process restart preserved project values and SQLite digests; fresh authentication was required because the R4 fixture tokens are in memory. Live operator ACL disablement refused subsequent project reads and removed the project from the list. Cross-project, path and subject injection and unsafe directory permissions were refused.

**Do not expose publicly.** The storage uses plaintext SQLite in a trusted local directory. It does not qualify adversarial concurrent filesystem mutation, encryption at rest, persistent credentials, real users or public writes. Revocation applies to subsequent admissions, not necessarily in-flight reads. The R4 OAuth consent fixture is not an identity provider. Next gate: real external identity-provider integration and secure provisioning, followed by deployment review. No paid API calls or public deployment.
