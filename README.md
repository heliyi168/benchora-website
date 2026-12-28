# Benchora Website v1.2.4 — deployment and release guide

This root README is the **engineering deployment manual**. Product positioning, model descriptions and US-market notes are maintained separately in [`project-docs/README.md`](project-docs/README.md).

## Netlify deployment (Git-based, recommended)

- **Base directory:** repository root
- **Build command:** configured in `netlify.toml`; it installs the declared Python dependency and runs the blocking release validator + release diff
- **Publish directory:** `site`
- Keep `netlify.toml` at repository root. Do not move it into `site/`.
- Netlify serves `site/404.html` for missing pages; this is a multi-page static site, not an SPA. No catch-all rewrite should be added.
- `netlify.toml` owns the HTTP→HTTPS and www→apex redirects. `site/_headers` owns response headers and cache policy; it does not define redirects.
- After connecting the Git repo in Netlify, push to the production branch: the CI gate in `.github/workflows/site-ci.yml` and the Netlify build command both run `tools/validate_site.py`; a non-zero exit blocks the deploy.

## Manual ZIP deployment (fallback)

Upload the contents of the Publish ZIP (only the contents of `site/`) to Netlify's deploy interface. The Publish ZIP does not run the repository build command or include `netlify.toml`. Confirm HTTPS enforcement and the www→apex redirect in Netlify domain settings before using manual deployment. Prefer Git-based deployment so CI and the Netlify build gate run on every release.

## Bilingual (EN / ZH)

- Source HTML remains English so crawlers, the gate and Product/FAQ JSON-LD stay byte-consistent with `ai/*.md`.
- `site/assets/i18n.js` applies Chinese client-side from the EN/中文 switch in the header; the choice persists in `localStorage` (key `benchora-lang`) and `<html lang>` switches between `en` and `zh-CN`.
- Specification tables, model FAQ wording and comparison-table dimensions stay English in the DOM; translating them would break the gate's visible-text ↔ JSON-LD ↔ Markdown parity check.

## Directory responsibilities

- `site/`: public website, bilingual runtime assets and AI-readable Markdown documents; this is the only publish directory.
- `tools/validate_site.py`: blocking local/CI release validator.
- `tools/build_site.py`: one-time transform that injects the bilingual `data-i18n` annotations and applies the v1.2.4 P0/P1 fixes onto the source HTML; the committed `site/` is its reproducible output.
- `tools/release_diff.py`: machine-readable release diff against a Git baseline or an extracted previous release directory.
- `.github/workflows/site-ci.yml`: GitHub Actions validation on pushes and pull requests.
- `project-docs/`: product, market and project reference notes; not published.

## Local validation

```bash
python -m pip install -r requirements.txt
python tools/validate_site.py
python tools/release_diff.py --base-dir ../review-v1.2.3/complete --output tools/build-summary.json
```

A non-zero exit code blocks release. The gate checks local HTML/CSS resources and links, canonical URLs, doctypes, JSON-LD syntax, visible/Product JSON-LD/Markdown specification parity, FAQ parity, the cross-model AI index, sitemap uniqueness and coverage, robots rules, Netlify configuration, security headers, 404 fallback, publish hygiene and CI workflow presence.

## Release outputs

- `Benchora_Website_v1.2.4_Complete.zip`: deployable Git source project plus validation/CI files; excludes backups and caches.
- `Benchora_Website_v1.2.4_Publish.zip`: only the deployable `site/` contents (Netlify Drop fallback).
- `tools/build-summary.json`: machine-readable release diff (changed pages, link changes, invalid local links, image size deltas).

## v1.2.4 changes

- Restored EN/ZH bilingual UI with a header language switch; English DOM retained for SEO and gate parity.
- Contact form keeps the legacy Netlify form name `contact` so the existing email notification to `heliyi168@163.com` survives redeploy.
- Backfilled the Google Search Console verification meta tag; `thank-you.html` set to `noindex,follow`.
- Product OG images mapped to per-model artwork (`belt.webp` / `wet.webp` / `kit.webp`); index hero LCP image no longer lazy-loaded.
- Fonts loaded via `<link>`; CSS `@import` removed.
- `support.html` gains a FAQPage schema matching its six visible FAQs.
- Added www→apex redirect, HSTS header and a relaxed CSP in `_headers`.

## Important

Product values are listed values pending confirmation against production documentation. Do not publish unverified electrical configurations, certifications, warranty, shipping or commercial commitments. `BingSiteAuth.xml` is retained byte-for-byte; verify that its token belongs to the exact Benchora property in the owner's Bing Webmaster Tools account before relying on it.

## v1.2.3 attribution and traffic classification

The contact form includes session-scoped first-touch and last-touch attribution fields (UTM parameters, landing page, referrer, inferred model and channel). The browser only classifies AI referrals when an identifiable AI referrer host or AI campaign source is present; missing referrers remain `direct_or_unknown`. Netlify Forms must be enabled in the deployed site for submissions to be stored. The existing Netlify honeypot is retained; enable Netlify's CAPTCHA protection in the site dashboard if spam volume warrants it. A static HTML form cannot independently enforce server-side rate limits.

An optional Netlify Edge Function logs coarse traffic classification (AI referral, organic search, campaign, referral or direct/unknown) without logging IP addresses or full query strings. Edge logs are operational telemetry, not a durable analytics warehouse; configure a Netlify log drain or approved analytics destination if long-term reporting is required.

## Machine-readable AI references

- `site/llms.txt`: short directory and crawl entry point.
- `site/llms-full.txt`: consolidated Agent reference and conservative interpretation rules.
- `site/ai/products.md`: cross-model selection matrix.
- `site/ai/compatibility.md`: belt/wheel compatibility questions, wet-grinding boundaries and module caveats.
- `site/ai/faq.md`: common selection questions and misconceptions.
- `site/ai/<model>.md`: single-model listed factsheet.

## License

The website source code is released under the [MIT License](LICENSE). Copyright (c) 2026 Benchora. The Benchora name, logo, product names and other branding assets are trademarks or trade dress of Benchora and are not licensed for reuse under this MIT License.
