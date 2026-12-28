# Owner browser session integration

Unmounted candidate for the single-owner pilot. Run node --test cloud/memory/*.test.mjs with Node 24 and Python 3. The browser tests use SQLite and a simulated Worker binding.

In the existing authority Durable Object expose issueBrowser(p,key,end) and resolveBrowser(key) delegating to browserStore(this).issue(p,key,end) and browserStore(this).resolve(key). Keep the existing synchronous allowed check. The SQL table lives in the same account store as sessions.

After completeAuthorization succeeds and before returning the redirect, call attachBrowser(t.headers, authority, p, t.request.scope, window). Preserve all OAuth headers. Failure to attach must leave memory closed and must not replay the OAuth callback.

Mount browserRoute only at /memory and /memory/read using the sole configured owner from server state. Bind MEMORY_CONSENT to ReadConsent, set the private gateway issuer and consent origin to the pilot HTTPS issuer, and bind MEMORY_READ to OAuthMemoryRead. Only pre-enrolled members can consent. Do not enable public enrollment. Open /memory in the same browser after login. The cookie lasts at most fifteen minutes. The OAuth authority must revoke the session on logout.

Before activation verify redirect cookies in real clients, the same-browser navigation, logout and the read routing alongside existing MCP tools. No deployed Worker changes are included.
