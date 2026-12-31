# Public MCP and website improvements — 30 December 2026

## Published first change

- PR #7: https://github.com/mmxb88/CTXVYR-public/pull/7
- Merge: `36c285e4045024bbdbe00d33f712f4ddf4877000`.
- Versioned website assets follow-up: `37afaaae481546c7ab8edc2d26b5beb7d8afadb0`.
- MCP deployment receipt: `c678025ee0fe451daab920f4f2d77987`.
- Final website deployment receipt: `b6ffd758653543e08592ae885da7e29a`.

25 protocol regression tests and three website suites passed. Against the prior
server source, 20 of the 25 protocol tests failed. Existing public transport,
Python-backed planning, eight Studio action and five comparison tests passed.

After publication, the browser ran all 12 public V2 checks successfully,
including the five tools. A Studio example returned 148 estimated input tokens
within a 1,000-token target, with an estimated USD cost of 0.000148. Both language
pages and their URL-copy controls were observed working. A cache issue found
in that verification was corrected by versioning stylesheet and script URLs.
This is desktop browser evidence; no mobile rendering qualification is claimed.

A subsequent read of both deployed Worker modules matched the tested local
sources exactly. Existing quotas remained 60 requests and 30 native computations
per 60 seconds. The native binding and the website's empty binding list were
preserved. No paid provider, persistent public memory or commercial access was
introduced.

## Follow-up: reject invalid input before native computation

The next change adds precise field paths to V1 and diagnostic validation errors,
and rejects malformed snapshots before consuming the native compute quota.
Eleven focused suites passed using a local copy of the currently deployed native
Python modules, including valid Unicode inputs, duplicate task detection,
unknown attempt references, duplicate legacy notes and native semantic refusals.
The current native source also passed the planner integration suite. Native
source copies used for verification are not republished in this change.

Follow-up published in PR #8:
https://github.com/mmxb88/CTXVYR-public/pull/8

- Merge: `af2216cdf124d016b7b8e4158adc078702c4f124`.
- Cloudflare deployment receipt: `c3642e9668294f409e9427983bb6f863`.
- Deployment timestamp: 2026-12-30 23:23:13 UTC.
- Post-deployment source readback: exact match to the tested gateway.
- Bindings and 60-request / 30-compute per-minute limits unchanged.

A direct Python HTTP smoke test stopped at its first `tools/list` request to
`/mcp`: Cloudflare returned HTTP 403 / Error 1010 before the Worker. No retries,
header impersonation or security-policy changes were made. None of that smoke
run's planned checks passed. The earlier browser-based 12/12 checks qualify the
first deployment only; the follow-up is supported by native local integration,
regression tests and deployed source parity, not a new external-client success.
Resolving that client access restriction remains an interoperability item.

A final additional browser navigation during the first release verification was
not executed because automatic approval review hit its usage limit. The FR/EN
copy actions and Studio example described above had already completed.

## Follow-up resolved: descriptive Python client identity

The previous default-urllib 403/1010 is reproduced by a documented Cloudflare
behavior: Browser Integrity Check on the Cloudflare-managed `workers.dev` zone
can reject default library User-Agent headers before the Worker runs. Cloudflare
recommends identifying the application with a descriptive User-Agent:
https://developers.cloudflare.com/workers/configuration/routing/workers-dev/#browser-integrity-check-on-workersdev

The new reproducible clients identify themselves as `CTXVYR-Public-Smoke/1.0`
and `CTXVYR-SDK-Smoke/1.0`, with the public repository URL. They do not impersonate
a browser, change protections, create infrastructure or raise quotas.

- Standard-library HTTP client: **24/24 checks passed**, 28 HTTP requests, no
  retries. Covers initialization/notifications/catalogs on all four aliases,
  GET 405 responses, exact field errors, all five V2 tools, refusal of completion
  without proof, and FR/EN website connection text and versioned assets.
  [HTTP receipt](evidence/mcp-http-2026-12-30.json).
- Official Python MCP SDK **1.29.0**, HTTPX **0.28.1**: **9/9 checks passed**.
  Covers initialization, the five-tool catalog, all five tools, structured/text
  parity, field-error delivery and a semantic completion refusal.
  [SDK receipt](evidence/mcp-sdk-proxy-ready-2026-12-30.json).
- The first SDK launch stopped locally before any network activity because the
  environment's SOCKS proxy required the missing `socksio` dependency. Installing
  `socksio 1.0.0` resolved that local setup issue; the successful run is recorded
  separately. [Initial local failure](evidence/mcp-sdk-2026-12-30.json).
- Source readback during verification matched the deployed gateway from
  `af2216cdf124d016b7b8e4158adc078702c4f124`; request and compute limits stayed
  unchanged. This follow-up changes client examples, tests and documentation;
  it does not require another Worker deployment.

These results close the previously blocked test for these explicitly identified
Python clients. They do not establish universal access for every client,
network or hosted assistant, nor open the authenticated private engine.


## Diagnostic review summary — PR 11

Merged as 55162ce67530b09ed5af231919d0ff359398d75d. Public MCP deployment
91c5958377d24fb59030def2520fd2b9 at 2026-12-31 04:58:45 UTC. The previous
live source matched exactly before upload; the new source matched exactly on
readback. Existing native binding and request/compute limits were preserved.

Local combined tests: 44 passed, one native-only case skipped; all 11 input
validation cases then passed against freshly retrieved deployed native modules.
Planner and public regressions passed. Nine new summary cases passed.

Live official SDK: 9/9 passed, including all five tools, summary scope/bounds/
pointers, structured/text parity, field errors and completion refusal. Initial
attempt failed locally before any check because socksio was absent; installing
socksio 1.0.0 resolved the configured proxy dependency. Both reports are retained.
The actual ChatGPT V2 connector returned one unresolved claim group, one loop
review, one blocked task and three review pointers on fictional Atlas.
See docs/evidence/mcp-summary-*.json. No private pilot or site deployment changed.


## Category coverage — PR 12

Merged d70ecfe4d9e787c7e5ad9b015bf29b713bc52d7c; deployment
a0801d7e06cc4c869b6a96dcbd4994a4 at 2026-12-31 05:02:10 UTC.
Live source compared exactly before deployment and after readback.

The same fictional audit was called through the ChatGPT connector before and
after deployment: twelve disagreements previously occupied all eight slots;
afterward claims, loops, blockers and ready tasks are all visible. Seven omitted
claim reviews are identified explicitly. Native diagnostics and checkpoint were
identical across both calls. Complete inputs/results and assertions are in
evidence/mcp-category-connector-2026-12-31.json.

Local: 46 tests passed, one native-only case skipped. Three targeted cases
failed before the fix and passed afterward. Planner/public regressions passed.
Official SDK after deployment: 9/9 checks passed, including all five tools.
See evidence/mcp-category-sdk-2026-12-31.json.


## Planner field feedback — PR 13

Merge 884dd45ce3356ee891d29977970b0e3bb7efd5be; deployment
fbf4b7c035314cd88d22144929de8295 at 2026-12-31 05:05:46 UTC. Source
matched before upload and after readback. Native binding/quotas preserved.

Local: 47 tests passed, one native-only case skipped; planner regressions passed.
The new case covers 32 invalid requests across both V2 aliases, with zero native
compute usage. First live SDK run failed after eight checks with a generic
TaskGroup exception; the cause was not established. After adding nested error
reporting and verifying deployed source, a separate run passed 10/10, including
the precise max_tokens error and completion refusal. Both reports are retained
as evidence/mcp-budget-sdk*.json; no automatic retries were added.
