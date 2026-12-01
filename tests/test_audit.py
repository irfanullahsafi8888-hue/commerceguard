import csv
import json

from commerceguard.audit import audit_config, audit_products, run_audit


def test_missing_title_and_price_are_errors():
    findings = audit_products([{"handle": "bad-item", "title": "", "variant price": ""}])
    codes = {item.code for item in findings}
    assert "product.missing_title" in codes
    assert "variant.missing_price" in codes


def test_zero_weight_is_warning():
    findings = audit_products([{"handle": "item", "title": "Item",
                                "variant price": "10", "variant grams": "0"}])
    assert any(item.code == "variant.zero_weight" for item in findings)


def test_config_reports_unknown_tax_setting():
    findings = audit_config({"markets": ["FR"], "shipping_zones": ["France"]})
    assert any(item.code == "config.tax_setting_unknown" for item in findings)


def test_run_audit_with_files(tmp_path):
    csv_path = tmp_path / "products.csv"
    csv_path.write_text("Handle,Title,Variant Price\nsample,Sample,12.5\n", encoding="utf-8")
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps({"markets": ["FR"], "shipping_zones": ["France"],
                                       "taxes_included": True, "support_email": "help@example.test"}))
    result = run_audit(csv_path, config_path)
    assert result["tool"] == "CommerceGuard"
    assert result["summary"]["products_or_rows"] == 1
