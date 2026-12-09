# R53.4 — preflight before service admission

R53.3 tested commit f3e5fcbad4a87c1b0044509592ae573d74c7be06 passed 53/53 Python tests on https://github.com/mmxb88/CTXVYR-public/actions/runs/48364297159. R53.4 is a new candidate and must pass its own regression suite.

On the isolated authorized WSL2 host, using the candidate's pinned Python environment, run:

```bash
python staging.py /absolute/private/mcp.json preflight \
  --tls-cert /absolute/private/mcp-cert.pem --tls-key /absolute/private/mcp-key.pem \
  --approval-config /absolute/private/approval.json \
  --browser-config /absolute/private/browser.json \
  --approval-cert /absolute/private/approval-cert.pem \
  --approval-key /absolute/private/approval-key.pem
```

Paths are examples, not existing host paths. The command validates private configuration and credentials, parses the TLS certificate, checks its matching key, exact DNS SAN and validity dates, opens the encrypted vault without application writes, and performs verified HTTPS discovery/JWKS checks. Vault recovery may promote an already committed pending snapshot and clean its own volatile workspace. No listener, public route, payment or service installation is created. The certificate check does not establish public trust chain validity; that requires independent HTTPS client verification. Metadata discovery does not verify login or introspection credentials against the provider. The receipt explicitly leaves these gates false. Do not use PREFLIGHT_ONLY as deployment approval.

Real Keycloak browser login/revocation, Stripe signed webhook, WSL2 restart/recovery and public client qualification remain separate gates.
