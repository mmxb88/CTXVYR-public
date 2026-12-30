# CTXVYR website

The public product presentation is a bilingual static website in `site/`. The current design centers on context infrastructure, product capabilities, architecture and developer resources. Historical downloads, qualification receipts and optional supporter terms remain in the linked documentation, not the primary product narrative. The public [Cloud V2 beta](mcp-v2.md) exposes five read-only tools. Persistent project memory is restricted to the closed pilot.

Deployment: existing Cloudflare Worker `ctxvyr-engine`, static assets from `./site`, configuration in `wrangler.jsonc`. Preserve existing bindings and free plan. GitHub publication is not a Cloudflare deployment receipt. Verify live content and mobile/desktop layout after deploying. Previous site source and deployment notes are retained at [pre-refresh commit](https://github.com/mmxb88/CTXVYR-public/tree/4076b1fee5f9f0c856bd2989e2bb7fc0f62fad01/site) and [previous website documentation](https://github.com/mmxb88/CTXVYR-public/blob/4076b1fee5f9f0c856bd2989e2bb7fc0f62fad01/docs/website.md).

No backend, checkout change, new tracking or paid service. Supporter membership is documented separately and is not a Cloud subscription. French and English have dedicated URLs at / and /en/; reduced-motion preferences are honored.

## Product intelligence refresh (2026-12-07)
The current site highlights core mechanisms and scoped R66 and R121 research outcomes. See [product capability map](product-capabilities.md). These are measured research results, not product-wide guarantees. Previous presentation preserved in commit d743dcf731a859989a5edc9c98ba4786f59ca207. Cloudflare deployment is separate from GitHub publication.

## Public-beta onboarding refresh (2026-12-30)

FR/EN now start with the usable context builder, public diagnostic examples and
the five-tool `/v2/mcp` connection. Copying the URL requires a button click and
reports clipboard denial without claiming success. Language navigation uses
ordinary links. Private modules are labeled individually; dated qualification
receipts remain available in expandable archives. The already-published Lot656
owner qualification text is preserved from the live Worker.

`site/worker.mjs` is the deployed embedded-asset implementation. Rebuild it with
`node site/embed-site.mjs`; `node site/embed-site.mjs --check` detects stale assets.
Run `node --test site/site.test.mjs` to check both locales, copy success/failure,
routes, source parity and advertised names against the actual MCP tool catalog.
The existing asset-based wrangler configuration is a separate deployment route;
do not assume running it publishes this embedded Worker.
