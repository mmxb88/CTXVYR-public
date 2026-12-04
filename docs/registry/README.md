# Registry publication preparation

**Status: draft, not registered.** The existing public GitHub wheel remains the only announced distribution. The candidate distribution name is `ctxvyr` (availability and account ownership must be checked on PyPI). Do not run an unverified similarly named package.

Proposed namespace: `io.github.mmxb88/ctxvyr`.

The [draft metadata](server.draft.json) follows the 2025-12-11 schema fields. Registry acceptance has not been tested. The candidate requires an existing local journal and a prepared session JSON; it is not a remote hosted endpoint. No production or official SDK certification is claimed. The runtime handshake retains the historical server identity for compatibility.

## Publication sequence (maintainer only)

1. Verify PyPI name availability and owner account; verify the exact candidate wheel and its MIT copyright notice. Upload only the intended artifact using authenticated PyPI tooling. Do not send credentials in chat or commit them. No CI is required.
2. Confirm that the PyPI release contains the exact distribution version and the description marker `mcp-name: io.github.mmxb88/ctxvyr`.
3. Authenticate the official MCP publisher under the GitHub owner account and validate the metadata, then publish it only after verifying the package. Do not claim success until the registry confirms it.
4. Verify subsequent directory listings and attribution. No paid placement is authorized.

Reference: https://github.com/modelcontextprotocol/registry/blob/main/docs/modelcontextprotocol-io/quickstart.mdx

Copyright (c) 2026 Maher Daoud Brikci. MIT License.
