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

Deployment and verification of this follow-up must be established from its own
receipt; the earlier live checks above do not qualify an undeployed candidate.
