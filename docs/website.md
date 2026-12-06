# CTXVYR public website

Copyright (c) 2026 Maher Daoud Brikci. MIT License.

The `site/` folder contains the self-contained static site (HTML, CSS, JavaScript and SVG). No framework, dependency installation, server-side component, tracking or private source code is needed. Open index.html locally or serve this folder from an HTTPS static host. Only the site folder should be served.

- FR/EN language toggle.
- Public PyPI alpha installation (a6.post1).
- Separate experimental Linux a7 and R192 GitHub downloads.
- Stripe-hosted live checkout and customer portal.
- Explicit 30-day trial, USD 0.99/month plus taxes, auto-renewal and cancellation terms.
- No exclusive premium functionality claimed.
- The public MIT runtime remains free.

Deployment: the maintainer confirms that the public showcase is displayed on mobile at [https://ctxvyr-engine.maherdaoudbricki.workers.dev](https://ctxvyr-engine.maherdaoudbricki.workers.dev), hosted on Cloudflare Workers. On December 6, 2026 the maintainer reported deployment `8370e7eb` of the existing Worker with all seven public files matching commit `008442ba70d15f13ff976115d4bc42bf9c1a8613`, including bilingual download navigation. This is maintainer-reported evidence, not independently repeated here. The later qualification wording in commit `9466fb68a1c324e598ec65c092536da71bdbf3e6` requires separate deployment verification. The repository's site folder is the source reference; do not assume the deployed bytes match it. For a static host, use the public repository, branch main, publish directory site, and no dependency installation or build step (use `true` if a host requires a command). Do not enable a paid plan or a GitHub Actions deployment without authorization. Check bandwidth/build allowances and spending policy before deployment. The source contains a canonical URL and sitemap; independently verify the deployed revision, desktop and mobile navigation, language switching and checkout/portal links. Do not make a live payment merely to test the link.

## Existing Worker update

The root `wrangler.jsonc` configures static assets from `./site` for `ctxvyr-engine`. Review the existing Worker settings and confirm it is static-only before connecting GitHub or deploying; do not replace any existing Worker logic or bindings. Keep the free plan and verify build allowances. Once deployed, confirm that the public home page and `/llms.txt` distinguish the GitHub-only Linux a7 alpha from PyPI a6.post1. The presence of this configuration does not establish a successful deployment.
