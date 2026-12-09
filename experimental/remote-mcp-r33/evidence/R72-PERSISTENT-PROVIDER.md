# R72 — persistent provider qualification

Verified December 9, 2026. Workflow commit 83efddf12d330045af50e503defbc2043c6beea1, run 48410020414, job 148682725451, SUCCESS.

https://github.com/mmxb88/CTXVYR-public/actions/runs/48410020414

## Exact tested components

- Keycloak 26.8.2: quay.io/keycloak/keycloak@sha256:b12c63c23040beff917078db3d32acfefae21383dc96362cd4b47dd7a9e3ec43
- PostgreSQL 16.16: docker.io/library/postgres@sha256:ce81150802644ddfac1db4da9e63be6f2a3818aa6ee98a7a28838aeea65dc37a
- Application and systemd units: same pins as R70/R71.
- Database: named Docker volume, private Docker network, no host database ports. Provider published only on loopback with verified fixture TLS.

## Observed result

R72_PROVIDER_PERSISTENCE_GATE=PASS; real PostgreSQL volume reused, no realm reimport, existing identity and approved context recovered.

Both containers were removed and recreated, retaining the database volume. Real HTTPS login, PKCE refusal, signed resource audience, introspection, token revocation and owner isolation were exercised after recreation. The existing CTXVYR owner recovered the approved checkpoint after independent systemd service restarts. The encrypted snapshot and local anchor remained unchanged during readback. The workflow completed successfully including cleanup.

## Admission boundary

The test used disposable Linux, synthetic users, temporary certificates, and test credentials. No WSL2 installation, host cold boot, public TLS, production account migration, PostgreSQL disaster recovery, external MCP registration, or Stripe admission is established. Use exact image digests, not mutable tags, in any subsequent local deployment proposal. Preserve existing R47 and existing user data.
