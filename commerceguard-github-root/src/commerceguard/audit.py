"""Core audit rules. All checks are deterministic and operate on local input data."""
from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class Finding:
    severity: str
    code: str
    message: str
    recommendation: str
    item: str = "store"

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


def _norm(row: dict[str, Any]) -> dict[str, str]:
    return {str(k or "").strip().lower(): str(v or "").strip() for k, v in row.items()}


def load_products(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        return [_norm(row) for row in csv.DictReader(handle)]


def load_config(path: str | Path | None) -> dict[str, Any]:
    if path is None:
        return {}
    with Path(path).open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("Store config must be a JSON object.")
    return data


def _get(row: dict[str, str], *keys: str) -> str:
    for key in keys:
        value = row.get(key.lower(), "")
        if value:
            return value
    return ""


def audit_products(products: list[dict[str, str]]) -> list[Finding]:
    findings: list[Finding] = []
    seen_handles: set[str] = set()
    seen_skus: set[str] = set()

    if not products:
        return [Finding("warning", "product.empty_export",
                        "The product export contains no product rows.",
                        "Export products from Shopify and rerun the audit.")]

    for index, row in enumerate(products, start=2):
        handle = _get(row, "handle") or f"CSV row {index}"
        title = _get(row, "title")
        description = _get(row, "body (html)", "body", "description")
        sku = _get(row, "variant sku", "sku")
        price = _get(row, "variant price", "price")
        weight = _get(row, "variant grams", "weight", "variant weight")
        image = _get(row, "image src", "image url")
        alt = _get(row, "image alt text", "alt text")
        seo_title = _get(row, "seo title")
        seo_description = _get(row, "seo description")

        if not title:
            findings.append(Finding("error", "product.missing_title",
                f"Product handle '{handle}' has no title.",
                "Add a clear, descriptive product title.", handle))
        if not description:
            findings.append(Finding("warning", "product.missing_description",
                f"Product '{title or handle}' has no description.",
                "Add an original description covering benefits, materials, dimensions and usage.", handle))
        if not sku:
            findings.append(Finding("warning", "variant.missing_sku",
                f"Product '{title or handle}' has a variant without an SKU.",
                "Add a stable SKU for inventory and fulfillment tracking.", handle))
        elif sku in seen_skus:
            findings.append(Finding("warning", "variant.duplicate_sku",
                f"SKU '{sku}' appears more than once in the export.",
                "Confirm whether the duplicate is intentional; use unique SKUs where appropriate.", handle))
        else:
            seen_skus.add(sku)

        if price:
            try:
                amount = float(price.replace(",", "."))
                if amount <= 0:
                    raise ValueError
            except ValueError:
                findings.append(Finding("error", "variant.invalid_price",
                    f"Product '{title or handle}' has an invalid or non-positive price '{price}'.",
                    "Set a valid positive numeric variant price.", handle))
        else:
            findings.append(Finding("error", "variant.missing_price",
                f"Product '{title or handle}' has no variant price.",
                "Set a price for every sellable variant.", handle))

        if weight:
            try:
                grams = float(weight.replace(",", "."))
                if grams < 0:
                    raise ValueError
                if grams == 0:
                    findings.append(Finding("warning", "variant.zero_weight",
                        f"Product '{title or handle}' has a zero variant weight.",
                        "Confirm the packed/shipping weight and enter the correct value.", handle))
            except ValueError:
                findings.append(Finding("warning", "variant.invalid_weight",
                    f"Product '{title or handle}' has an invalid weight '{weight}'.",
                    "Enter a non-negative weight using the export's expected unit (Shopify exports commonly use grams).", handle))
        else:
            findings.append(Finding("warning", "variant.missing_weight",
                f"Product '{title or handle}' has no variant weight.",
                "Confirm the product and packed weights with the supplier before shipping setup.", handle))

        if not image:
            findings.append(Finding("warning", "media.missing_image",
                f"Product '{title or handle}' has no image URL in this row.",
                "Confirm that each product has at least one clear, relevant product image.", handle))
        if image and not alt:
            findings.append(Finding("info", "media.missing_alt_text",
                f"An image for '{title or handle}' has no alt text.",
                "Add concise descriptive alt text for accessibility and image context.", handle))

        if title and not seo_title:
            findings.append(Finding("info", "seo.missing_title",
                f"Product '{title}' has no explicit SEO title.",
                "Review the search title and make it specific to the product.", handle))
        if title and not seo_description:
            findings.append(Finding("warning", "seo.missing_meta_description",
                f"Product '{title}' has no SEO meta description.",
                "Write a unique, accurate meta description for the product.", handle))
        if seo_title and len(seo_title) > 70:
            findings.append(Finding("info", "seo.long_title",
                f"SEO title for '{title or handle}' is {len(seo_title)} characters.",
                "Review whether the title can be made more concise; this is a heuristic, not a search-engine limit.", handle))
        if seo_description and len(seo_description) > 170:
            findings.append(Finding("info", "seo.long_description",
                f"SEO description for '{title or handle}' is {len(seo_description)} characters.",
                "Review for clarity and concision; this is a heuristic, not a guaranteed display limit.", handle))

        if handle != f"CSV row {index}":
            if handle in seen_handles:
                # Shopify exports can legitimately repeat handles for variants; do not flag.
                pass
            seen_handles.add(handle)

    return findings


def audit_config(config: dict[str, Any]) -> list[Finding]:
    findings: list[Finding] = []
    if not config:
        return [Finding("info", "config.not_provided",
            "No store configuration snapshot was provided.",
            "Add a local JSON snapshot to enable configuration checks.")]

    markets = config.get("markets")
    if not markets:
        findings.append(Finding("warning", "config.markets_missing",
            "No markets are listed in the configuration snapshot.",
            "Confirm the countries and currencies the store intends to serve."))
    elif not isinstance(markets, list):
        findings.append(Finding("error", "config.markets_invalid",
            "'markets' must be a JSON array.",
            "Use an array of market objects or market names."))

    shipping = config.get("shipping_zones")
    if not shipping:
        findings.append(Finding("warning", "config.shipping_missing",
            "No shipping zones are listed in the configuration snapshot.",
            "Document destination countries, delivery services and restrictions."))
    elif not isinstance(shipping, list):
        findings.append(Finding("error", "config.shipping_invalid",
            "'shipping_zones' must be a JSON array.",
            "Use an array of shipping zone objects."))

    if "taxes_included" not in config:
        findings.append(Finding("info", "config.tax_setting_unknown",
            "The taxes_included setting is not documented.",
            "Record the store's actual tax display setting and confirm obligations with a qualified adviser."))
    if not config.get("support_email"):
        findings.append(Finding("info", "config.support_contact_missing",
            "No customer support email is documented.",
            "Add a monitored support contact to the store configuration."))

    findings.append(Finding("info", "compliance.not_legal_advice",
        "This tool does not determine VAT, customs, consumer-law or tax compliance.",
        "Verify obligations with official authorities or a qualified professional."))
    return findings


def run_audit(products_path: str | Path, config_path: str | Path | None = None) -> dict[str, Any]:
    products = load_products(products_path)
    config = load_config(config_path)
    findings = audit_products(products) + audit_config(config)
    counts = {level: sum(1 for item in findings if item.severity == level)
              for level in ("error", "warning", "info")}
    return {
        "tool": "CommerceGuard",
        "version": "0.1.0",
        "summary": {"products_or_rows": len(products), "findings": counts,
                    "total": len(findings)},
        "findings": [item.to_dict() for item in findings],
    }
