"""Command-line interface."""
from __future__ import annotations

import argparse
import sys

from .audit import run_audit
from .report import write_reports


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="commerceguard",
        description="Audit a Shopify product CSV export and local store config snapshot.")
    sub = parser.add_subparsers(dest="command", required=True)
    audit = sub.add_parser("audit", help="Run an offline store audit.")
    audit.add_argument("--products", required=True, help="Path to Shopify product CSV export.")
    audit.add_argument("--config", help="Optional path to store configuration JSON.")
    audit.add_argument("--out", default="reports", help="Output directory (default: reports).")
    audit.add_argument("--fail-on", choices=("never", "warning", "error"), default="error",
                       help="Exit non-zero when findings reach this severity.")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    if args.command == "audit":
        try:
            result = run_audit(args.products, args.config)
            md_path, json_path = write_reports(result, args.out)
        except (OSError, ValueError) as exc:
            print(f"CommerceGuard: {exc}", file=sys.stderr)
            raise SystemExit(2) from exc

        counts = result["summary"]["findings"]
        print(f"CommerceGuard: {counts['error']} errors, {counts['warning']} warnings, "
              f"{counts['info']} info")
        print(f"Markdown report: {md_path}")
        print(f"JSON report: {json_path}")
        if args.fail_on == "error" and counts["error"]:
            raise SystemExit(1)
        if args.fail_on == "warning" and (counts["error"] or counts["warning"]):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
