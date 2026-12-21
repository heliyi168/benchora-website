# Benchora — product, market and project reference

This document is the **product and market documentation index**, not the deployment manual. For Netlify settings, build commands, validation and release packaging, see the repository-root [`README.md`](../README.md).

## Product range
- **BG-200:** compact belt-grinding platform for shaping, deburring and surface refinement. See [`site/ai/bg-200.md`](../site/ai/bg-200.md) and the public [product page](https://benchora.dpdns.org/bg-200.html).
- **WG-150:** water-cooled bench platform for workshop edge maintenance and controlled finishing. See [`site/ai/wg-150.md`](../site/ai/wg-150.md) and the public [product page](https://benchora.dpdns.org/wg-150.html).
- **MS-01:** modular bench station for configurable setups using compatible attachments. See [`site/ai/ms-01.md`](../site/ai/ms-01.md) and the public [product page](https://benchora.dpdns.org/ms-01.html).
- Cross-model comparison: [`site/ai/products.md`](../site/ai/products.md).

## US-market verification priorities
Before making commercial or technical claims, verify the exact production unit's nameplate, voltage, frequency, current, plug, grounding, cord, applicable certifications, package contents, manuals, compatible accessories, replacement-part availability, warranty, returns, shipping and import-charge treatment. Do not infer that a 120 V / 60 Hz version or any certification is available.

## Source-of-truth discipline
The public product pages, their Product/FAQ JSON-LD and the AI-readable model factsheets are checked together by `tools/validate_site.py`. Update all three representations in the same change. Product values are currently listed values, not independently validated test results.


## Agent knowledge files
The `site/llms.txt` and `site/llms-full.txt` files provide discovery and consolidated reference. Scenario-specific guidance lives in `site/ai/compatibility.md` and `site/ai/faq.md`; cross-model selection lives in `site/ai/products.md`; model factsheets remain in `site/ai/<model>.md`.
