"""Report rendering helpers."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def write_reports(result: dict[str, Any], out_dir: str | Path) -> tuple[Path, Path]:
    folder = Path(out_dir)
    folder.mkdir(parents=True, exist_ok=True)
    json_path = folder / "audit.json"
    md_path = folder / "audit.md"
    json_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    summary = result["summary"]
    lines = [
        "# CommerceGuard audit report", "",
        f"- Rows inspected: **{summary['products_or_rows']}**",
        f"- Errors: **{summary['findings']['error']}**",
        f"- Warnings: **{summary['findings']['warning']}**",
        f"- Info: **{summary['findings']['info']}**", "",
        "> This report is a heuristic data-quality review, not a legal, tax, customs, SEO-ranking, or Shopify certification.", "",
        "## Findings", ""
    ]
    if not result["findings"]:
        lines.append("No findings.")
    for item in result["findings"]:
        lines += [
            f"### [{item['severity'].upper()}] `{item['code']}`",
            f"**Item:** {item['item']}",
            "",
            item["message"],
            "",
            f"**Recommendation:** {item['recommendation']}",
            ""
        ]
    md_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return md_path, json_path
