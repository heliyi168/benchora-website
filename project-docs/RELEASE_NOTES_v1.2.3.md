# Benchora v1.2.3 release notes

## Agent-readable references
- Added `site/llms-full.txt` as a consolidated reference containing the cross-model index, model factsheets, compatibility boundaries and selection FAQ.
- Added `site/ai/compatibility.md` and `site/ai/faq.md` as independently addressable reference units.
- Updated `llms.txt`, `robots.txt` and `_headers`; Markdown reference files remain discoverable without adding them to the HTML sitemap.

## Comparison and structured data
- Expanded the visible and Agent-facing comparison dimensions to motor power, abrasive/working format, wet-grinding support and typical workpiece/task.
- Added `BreadcrumbList` JSON-LD to BG-200, WG-150 and MS-01 pages.
- Retained Product and FAQPage schema and extended the release gate to validate the breadcrumb hierarchy and existing Product/FAQ parity.

## Lead attribution and abuse controls
- Added first-touch and last-touch UTM/referrer fields, attribution channel, source model and current page to the Netlify inquiry form.
- Added session-scoped attribution capture and product-to-contact model context. Internal navigation does not overwrite the external referral source.
- Retained the Netlify honeypot and native required/email validation; configured field length limits. Netlify Forms must be enabled in the account. Stronger CAPTCHA protection and rate limits require account-side/server-side configuration.
- Added a Netlify Edge Function that classifies AI referrals, organic search, campaigns, referrals and direct/unknown requests. It logs path and referrer host, not IP addresses or full query strings.

## Release diff and validation
- Added `tools/release_diff.py` and generated `tools/build-summary.json` against the v1.2.2 Complete package.
- Added GitHub Actions release-summary artifact generation and enabled the edge function in `netlify.toml`.
- Local validation: 12 HTML pages passed; JSON-LD, internal resources, canonical URLs, Product/FAQ/Breadcrumb parity, AI references, attribution fields, Netlify configuration and CI checks passed.
- Package diff: 6 HTML pages modified; 0 added links; 0 removed links; 0 invalid local links; 0 image size changes.
