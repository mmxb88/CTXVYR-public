# Remote MCP R1 — validated loopback candidate

Original CTXVYR a6.post1 engine, official Python MCP SDK 1.30.0, Streamable HTTP, fixed synthetic fixtures. [Native HTTP test run](https://github.com/mmxb88/CTXVYR-public/actions/runs/47766863147) · [Evidence](evidence.json).

Four tests passed in 1.047 seconds on Ubuntu 24.04. The SDK client negotiated MCP 2025-11-25 and successfully invoked all four original-engine tools. Four invalid tool calls, invalid Host and oversized HTTP body were refused. An expired critical constraint was refused in a separate direct-backend control. Each invocation verifies the main SQLite file hash before and after reading.

Loopback only: http://127.0.0.1:8765/mcp/. This is not a public endpoint. No model provider client or personal data, OAuth or tenant isolation tested. The resolved package versions are recorded, not a hash lock. Cancellation/overload and dependency admission must be improved before hosting. The test client uses a deprecated SDK alias; replace it in a follow-up. Do not expose this experimental service publicly or disable the host checks. Original releases unchanged.
