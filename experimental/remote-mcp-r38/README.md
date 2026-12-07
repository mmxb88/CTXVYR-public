# R38 — CTXVYR remote distribution readiness
Status: not a submitted or publicly reachable cloud service. Preserve the existing local PyPI listing under io.github.mmxb88/ctxvyr and its version. Proposed separate remote namespace io.github.mmxb88/ctxvyr-cloud is subject to maintainer ownership verification and registry acceptance. Do not publish a placeholder URL, duplicate the existing local record, or claim independent certification.
 
## Observed external status — 2026-12-07
VerifyMCP https://verifymcp.io/servers/mmxb88-ctxvyr/ctxvyr displays 40/100 for PyPI ctxvyr 0.1.0a6.post1 (+15 from previous repo report 25). Supply chain 100, provenance 48. Five runtime categories unverified because sandbox launch did not capture the tool surface; required --config is missing from generated installation example. Build provenance missing. This is not a remote score. Official registry direct API response unavailable in web review; the read-only workflow below checks actual public records and never publishes. Third-party listing is not proof of official directory acceptance.
 
## Platform routes (documentation checked 2026-12-07)
| Target | Documented route | CTXVYR status |
|---|---|---|
| Official MCP Registry | remote Streamable HTTP metadata, authenticated namespace publishing | Await real endpoint and qualification |
| VerifyMCP | remote endpoint evaluation | Existing local score only; remote not scored |
| ChatGPT | remote MCP plugin submission through With MCP, OAuth and review | Not submitted; provider, demo, privacy and commerce gates open |
| Claude | custom remote connector, separate directory review | Not connected or submitted |
| Gemini | custom connected app in Gemini web app, availability varies | Not connected; public directory submission not established |
| Qwen | Alibaba Model Studio MCP API | Transport and OAuth compatibility untested; no consumer listing claimed |
| Grok | xAI API remote MCP tools | Untested; no consumer directory claim |
| ERNIE | Baidu Qianfan agent/tool MCP infrastructure | Untested; no consumer directory claim |
| DeepSeek, Kimi, GLM | investigate supported official client surfaces separately | Unconfirmed, not submitted |
 
## Mandatory gates
1. Actual private R35 supervisor readiness, named tunnel validation, public CA HTTPS, exact host, no redirects on HTTPS MCP endpoint, HSTS, HTTP to HTTPS redirect and DNSSEC where supported. Do not weaken authentication to accommodate a scanner.
2. Real provider OAuth authorization code + PKCE, exact resource audience, compatible predefined client / CIMD / DCR registration, bounded refresh/revocation policy. Confirm real provider capabilities and client IDs before changing allowlists. R37 checks signed identities and tools, not the login ceremony. No unrestricted dynamic client admission.
3. Real R37 result with 12 tool discovery and isolated test accounts; independently witness browser sign-in, consent, session renewal, approval, restart and data isolation. Actual sandbox Stripe check only, no live billing.
4. Published accurate privacy policy (data categories, purposes, recipients, retention, rights/controls); deletion/export procedures and retention must be implemented and tested before promising them. Context tools must use only explicitly supplied relevant data, not reconstruct entire chat histories or collect restricted data. Review demo accounts with synthetic data, credentials shared only via the official review portal. Terms/support and accurate plugin metadata. Review required permissions and tool descriptions.
5. ChatGPT commerce: external existing paid account sign-in is permitted by the current guidelines, but plugin must not display plans, initiate subscriptions, upsell or route users to purchase. Stripe checkout remains separate from plugin tool surface and reviewer flow. No automatic checkout or subscription CTA in any ChatGPT-facing experience. Review the complete current policy before submission; do not assume an external billing site guarantees acceptance.
6. Generate a real remote-only server.json from the proposed template after endpoint verification. Fill a real public HTTPS URL ending /mcp/, confirm version and namespace, validate against official schema, check existing exact records, authenticate with official publisher, then submit only with operator approval. Never use the template directly. Official registry acceptance does not guarantee any consumer app listing.
7. Run VerifyMCP against real remote, record observed score, correct genuine deficiencies without bypassing security. Record separate approval links and actual tool calls for each client. No paid placement.
 
## Official sources
- https://github.com/modelcontextprotocol/registry/blob/main/docs/modelcontextprotocol-io/remote-servers.mdx
- https://github.com/modelcontextprotocol/registry/blob/main/docs/modelcontextprotocol-io/quickstart.mdx
- https://developers.openai.com/plugins/deploy/submission
- https://developers.openai.com/plugins/plugin-guidelines
- https://developers.openai.com/plugins/build/auth
- https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp
- https://support.google.com/gemini/answer/17209137
- https://www.alibabacloud.com/help/en/model-studio/mcp
- https://docs.x.ai/developers/pricing
- https://intl.cloud.baidu.com/en/product/qianfan
- https://verifymcp.io/docs/remote
 
The read-only registry workflow queries existing records on push to this review branch; no publisher, secret, OIDC token, submission or registry mutation. An HTTP failure or incomplete result is an inconclusive lookup, not evidence of absence. No infrastructure access or cost.
