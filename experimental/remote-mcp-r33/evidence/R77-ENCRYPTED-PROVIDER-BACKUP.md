# R75 / R77 — provider recovery evidence

Verified December 9, 2026.

- R75: https://github.com/mmxb88/CTXVYR-public/actions/runs/48417469969, job 148709353549, commit 987af7fad26a15bbdb932863678ad233f2bb6d34, SUCCESS.
- R77: https://github.com/mmxb88/CTXVYR-public/actions/runs/48418381150, job 148712587469, commit fb583f789fa63377d76bd90767f0d2faf419ad07, SUCCESS.
- Backup filter source commit: e317ce24cba577d7bc96350b5757f0303a160e14.
- Keycloak and PostgreSQL image pins: evidence/R72-PERSISTENT-PROVIDER.md.

R75 restored a custom PostgreSQL dump to a distinct initially empty volume. R77 repeated the actual restore using a bounded AES-256-GCM encrypted envelope with independent random 32-byte key. It refused a wrong key, tampered and truncated ciphertext and insecure key permissions, with no decrypted output. Authentication, PKCE, resource audience, introspection, revocation and CTXVYR checkpoint retrieval passed after recovery. The original vault ciphertext and anchor were unchanged by readback.

The R77 fixture streamed the dump through the filter instead of writing a plaintext dump file. It did not establish resistance to host swap, process memory inspection, or privileged access; the filter holds up to 64 MiB of plaintext input in process memory and additional cryptographic buffers. The CI key was temporary, not independently retained off-host. No production backup schedule, atomic publication, backup retention, disaster recovery SLA or rollback protection for the identity database is claimed. In particular, restoring an old database can restore outdated identity state; require a separate operator review of account changes and revocations before admitting users after a real restore.

R77 is a separate operations candidate, not part of the R70 source archive. Do not retain CI dumps, keys or credentials. No actual user PC deployment, production Stripe payment or public endpoint is established.
