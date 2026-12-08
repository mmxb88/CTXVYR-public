# CTXVYR — Agent-native plugin roadmap

Decision (2026-12-07): prioritize a hosted MCP connector usable from AI assistants, including ChatGPT, Claude, Gemini, Qwen, DeepSeek, Kimi, GLM and ERNIE. Windows executable development is suspended; existing local distributions, research artifacts and evidence are retained. No new executable is required for the intended user experience.

## Current verified baseline

The existing public MCP alpha 0.1.0a6.post1 uses local stdio and requires an operator-prepared session configuration and journal. Its documented standard-mode tools are describe, lookup, audit and inspect. The R192 engine and router demonstrations are separate experimental distributions. None is a deployed remote CTXVYR endpoint or an approved ChatGPT/Claude directory listing. Do not advertise either until independently verified.

## Operational status — 2026-12-08

Product Hunt launch 1344617 is live according to the launch API. The launch is the free R192 Linux preview, not a hosted service; the MCP endpoint field is empty. Do not advertise a public MCP connection or active subscription until externally verified.

The remote candidate has advanced beyond the historical R1–R5 entries below. The [R39 deployment handoff](https://github.com/mmxb88/CTXVYR-public/blob/c8d751c2f3aa750ea3a92a57fe6478f8dfb0f9ca/experimental/remote-mcp-r39/README.md) pins the engine, authorization, billing integrity, runtime, tunnel configuration and verification components. The [R37 external verifier](https://github.com/mmxb88/CTXVYR-public/blob/aceccc4236247d43d6d73f4b7f20c4c49bb8a240/experimental/remote-mcp-r37/README.md) targets twelve remote tools and two isolated synthetic identities; it has not yet been run against a deployed public endpoint. The [R44 integrated host admission](https://github.com/mmxb88/CTXVYR-public/blob/d3c5670f343a01346430902db9c17df884d4d95b/experimental/remote-mcp-r43/INTEGRATION-R44.md) passed 26 synthetic tests and correctly refused the unqualified execution container. It does not demonstrate admission on the intended WSL2 host.

**Next operational gate:** qualify the actual Linux/WSL2 host, using the pinned R39 and R44 instructions. Preserve existing vaults, anchors and keys. Real identity-provider and named-tunnel inputs, trusted TLS, service persistence, external two-account tests and a separately authorized Stripe sandbox are still required. Do not create a public route, accept customer data or charge real funds before the corresponding release gates. No extra fees without owner approval.

The separate local post2 packaging qualification is tracked in [draft PR #3](https://github.com/mmxb88/CTXVYR-public/pull/3). It is not a remote deployment or a new PyPI release. The two workstreams must not be conflated.

## Release gates (in order)

1. Adapt the existing real engine and MCP implementation to a Streamable HTTP endpoint using a supported MCP SDK. Start with isolated synthetic fixtures and read-only tools; no fake responses, automatic execution or arbitrary filesystem paths. Keep local behavior and release packages unchanged.
2. Establish protocol interoperability using initialize, tools/list and tools/call, real engine evidence and bounded inputs, cancellation, resource limits and refusal tests. No public access to real project data.
3. Establish authenticated user and project isolation. Use standards-based OAuth with audience, issuer, expiry and scope validation, consent, revocation, per-user storage, explicit project selection, secure defaults, deletion/export procedures, and tests for cross-account access and malicious input. Never expose the existing local configuration or shared personal journals through a public endpoint. Keep writes disabled until separately reviewed and tested.
4. Select a stable public HTTPS hosting endpoint on an existing free service if technically suitable; no paid service or plan change without authorization. Static showcase hosting is not proof of a working MCP backend. Deploy only after security admission; preserve rollback and validate the actual deployed version.
5. Verify actual connections and real tool calls in ChatGPT, Claude, Gemini and other qualified clients, with explicit test consent and synthetic data. Prepare privacy policy, support, developer identity, logo, descriptions, scopes, test prompts, review evidence and domain ownership as required. Submit through each platform's official review workflow. A custom connection is distinct from directory approval.
6. Publish only after the corresponding platform approves. Test installation and connection from the directory separately. Retain truthful limitations; no promise of automatic capture of all conversations, global memory access, autonomous continuous invocation, universal token savings, or hallucination elimination.

## Product experience

Connect CTXVYR inside the assistant, select a project, retrieve recorded context, inspect constraints and verify structured responses. Future controlled writes require user consent, provenance and isolation. The assistant decides when it calls available tools subject to its platform rules; CTXVYR is not a transparent interceptor of every message. No local installer or user-facing ZIP in the target hosted experience. The service will process only data explicitly submitted through authorized calls.

## Cross-platform coverage

See the [integration matrix](agent-platform-matrix.md) for Google Gemini and Chinese model ecosystems (Qwen, DeepSeek, Kimi, GLM and ERNIE). Use the same MCP core; qualify each client and distinguish consumer app listings from developer API adapters.

## Platform documentation

- OpenAI: https://developers.openai.com/plugins/deploy/submission
- OpenAI review: https://developers.openai.com/plugins/deploy/app-review
- Claude: https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp
- MCP: https://py.sdk.modelcontextprotocol.io/run/authorization/

Current work: [R1 loopback Streamable HTTP proof](../experimental/remote-mcp-r1/README.md) passed four tests against the original engine. Public deployment, authentication, user/project isolation, provider clients and directory review remain pending. The existing public software remains free under its existing license. Hosting and future commercial service terms are separate decisions.

### R2 qualification (2026-12-07)

[Authenticated synthetic loopback](../experimental/remote-mcp-r2/README.md): 13 tests passed, two concurrent fixed subjects and eight successful original engine calls. Signed bearer validation is a test resource-server gate, not OAuth login or persistent tenant isolation. Public deployment remains blocked pending production authorization, dependency admission and operational controls.

### R3 qualification (2026-12-07)

[Locked environment and bounded admission](../experimental/remote-mcp-r3/README.md): 30 wheels pinned and verified; no-index hash-checked installation; six tests including five controlled worker-admission scenarios and one real concurrent HTTP regression. No production exposure. Next gate: real OAuth authorization and protected resource metadata.

### R4 qualification (2026-12-07)

[OAuth protocol fixture](../experimental/remote-mcp-r4/README.md): eight tests passed with SDK discovery, authorization-code/PKCE, simulated consent, refresh rotation, revocation and real engine reads by two synthetic identities. This remains loopback-only; production identity integration and durable per-user project authorization are required before hosting.

### R5 qualification (2026-12-07)

[Persistent project authorization](../experimental/remote-mcp-r5/README.md): four tests passed, three persistent synthetic projects, two subjects, five MCP tools, actual process restart and live ACL disablement. Real identity provider, secure account provisioning and deployment remain pending.
