# CTXVYR — Cross-platform AI connector targets

Target architecture: one model-independent CTXVYR engine and authenticated remote MCP endpoint, with thin client-specific adapters only when needed. End users should not need a Windows executable, Python or ZIP downloads for hosted connector access.

## Integration matrix (2026-12-07)

| Target | Documented integration route | CTXVYR status |
| --- | --- | --- |
| ChatGPT (OpenAI) | Remote MCP plugin and official directory submission | Planned; no deployment, client qualification or listing |
| Codex CLI (OpenAI) | Local stdio (published MIT wheel) | [Verified on Debian WSL2](codex-post4.md): CLI 0.173.0, four tool calls on fictional data. Not a remote connector. |
| Claude (Anthropic) | Remote MCP custom connector; investigate directory eligibility | Planned |
| Gemini (Google) | Gemini Apps custom apps / Connected Apps Platform; Gemini CLI MCP | Planned |
| Qwen (Alibaba) | Qwen Code remote HTTP MCP; Model Studio MCP API | Planned; consumer directory availability unverified |
| DeepSeek | Official harness MCP client or API function calling via an adapter | Planned; consumer plugin availability unverified |
| Kimi (Moonshot AI) | Investigate official agent/MCP or function-calling API routes | Research target; no consumer listing claim |
| GLM (Zhipu/Z.ai) | Assistant API MCP tool calls and agent platform | Planned; consumer listing eligibility unverified |
| ERNIE (Baidu) | Qianfan MCP ecosystem and supported model function calling | Planned; consumer listing eligibility unverified |
| Other assistants and open models | Standards-compatible MCP client or explicitly authorized tool-calling adapter | Evaluate case by case |

Sources (platform capabilities, not CTXVYR integration evidence):

- Gemini Apps: https://support.google.com/gemini/answer/17209137
- Gemini CLI: https://google-gemini.github.io/gemini-cli/docs/tools/mcp-server.html
- Qwen Code: https://qwenlm.github.io/qwen-code-docs/en/users/features/mcp/
- Alibaba Model Studio: https://www.alibabacloud.com/help/en/model-studio/mcp
- DeepSeek: https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/mcp.md ; https://api-docs.deepseek.com/guides/tool_calls/
- Zhipu: https://docs.bigmodel.cn/cn/guide/platform/intelligent-agent
- Baidu: https://cloud.baidu.com/doc/qianfan/s/tmh4stryt

## Qualification rules

Prioritize ChatGPT, Claude, Gemini and Qwen direct connector paths, then DeepSeek, Kimi, GLM and ERNIE routes according to actual platform support. A developer API adapter is not a consumer app-directory listing. Check regional availability, developer terms, authorization, review requirements and data-transfer obligations before submitting or enabling any provider. Use synthetic fixtures for tests, no cross-provider transmission of personal project data without informed authorization, no paid API calls or plan upgrades without approval. Every advertised integration requires a real client tool-call receipt. Directory listing requires independent approval from its platform. Avoid proprietary model dependencies in the core.

No remote connector is currently deployed, approved or qualified. Preserve the existing local stdio release and historical evidence.
