# CommerceGuard

**Open-source, offline-first audit toolkit for Shopify product exports and store configuration snapshots.**

CommerceGuard helps merchants and developers catch common data-quality and storefront-readiness issues before launch. It currently audits CSV exports and a local JSON configuration snapshot; it does **not** connect to Shopify Admin or verify legal/tax compliance.

## Features

- Product CSV checks: missing titles, descriptions, images, SKUs, prices, weights, duplicate handles/SKUs, and invalid values.
- SEO checks: missing/short/long product titles and meta descriptions, missing image alt text.
- Configuration checks: shipping zones, markets, currency, tax-inclusive pricing decision, and contact/support details.
- Machine-readable JSON report and human-readable Markdown report.
- Severity levels (`error`, `warning`, `info`) and actionable recommendations.
- No API keys, no network calls, and no customer data required.

## Quick start

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
commerceguard audit --products examples/products.csv --config examples/store-config.json --out reports
```

Or without installing:

```bash
python -m commerceguard.cli audit --products examples/products.csv --config examples/store-config.json --out reports
```

The command creates `reports/audit.md` and `reports/audit.json`.

## Input formats

### Product CSV

CommerceGuard accepts common Shopify product export columns (case-insensitive). Supported fields include:

`Handle`, `Title`, `Body (HTML)`, `Vendor`, `Type`, `Tags`, `Published`, `Option1 Name`, `Option1 Value`, `Variant SKU`, `Variant Grams`, `Variant Price`, `Image Src`, `Image Alt Text`, `SEO Title`, `SEO Description`.

It tolerates missing optional columns and reports missing required data.

### Store configuration JSON

See [`examples/store-config.json`](examples/store-config.json) for the documented shape. The config is a local snapshot entered by the store owner; CommerceGuard does not independently verify settings.

## Example output

```text
CommerceGuard audit: 2 errors, 3 warnings, 1 info
ERROR  product.missing_title       Product handle 'sample-item' has no title.
WARN   seo.missing_meta_description Product 'Sample item' has no SEO description.
```

## Roadmap

- [ ] Shopify Admin API adapter with least-privilege scopes and explicit user consent
- [ ] Additional marketplace import formats
- [ ] More accessibility and structured-data checks
- [ ] Locale-aware SEO heuristics
- [ ] Plugin architecture for custom rules

Roadmap items are planned, not implemented.

## Privacy and security

- Audits run locally.
- No analytics or telemetry are sent.
- Do not commit store exports containing customer, order, or other personal data.
- Review [`SECURITY.md`](SECURITY.md) before reporting vulnerabilities.

## Contributing

Issues and pull requests are welcome. Please include a minimal anonymized fixture and a test for new rules. See [`CONTRIBUTING.md`](CONTRIBUTING.md).

## License

MIT. See [`LICENSE`](LICENSE).
