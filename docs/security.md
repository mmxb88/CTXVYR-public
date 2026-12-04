# Security and limitations

CTXVYR is experimental software. Do not rely on it as the sole control for high-impact decisions or deploy unqualified research builds into production.

- Use isolated project journals and explicit resource limits.
- Keep credentials and trust-policy secrets outside source control, logs and public issue reports.
- Treat imported documents and model outputs as untrusted data.
- Do not bypass failed trust admission or silently fall back from strict mode.
- Use independently trusted integrity receipts for distributed artifacts. A checksum is not a digital signature.
- The public repository distributes the selected experimental runtime wheel (including its Python source), but no private development history, research data, journals or credentials.

Report suspected issues without including confidential data, credentials or exploit material in public issues. A dedicated private reporting channel has not yet been announced.

Copyright (c) 2026 Maher Daoud Brikci. MIT License.
