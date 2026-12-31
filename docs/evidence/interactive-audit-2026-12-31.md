# Interactive audit release — 2026-12-31

PR #14 merged as 54b7ce7b725aa5466f064435d79630cda25f78e2.
MCP deployment: 3680049567fd43db90e4761b10df6047.
Website deployment: 5872e3ea8a174226a281fb1041561939.
Both previous live sources matched the local baseline before upload.

Nine local UI/site checks passed. Browser verification on the published /audit page loaded Atlas and submitted the real MCP call. The visible result showed conflicting mobile-test claims (passed/pending), four repeated attempts, and release blocked by unfinished tests. Export and full-result controls became available. This establishes the French live workflow; English translation and export fidelity were covered by local event-handler tests, not a completed live browser test. Mobile layout has not been visually verified.

The browser session was lost during environment restart after the successful result. No claim is made that its tab remains available. Public access remains read-only and temporary; evidence is caller supplied and unverified.
