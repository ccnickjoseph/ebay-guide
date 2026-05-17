"""Scaffold a new products/<slug>/ directory.

Usage:
    python scripts/new_product.py --slug logitech-g29 --variants base,with-shifter
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PRODUCTS_DIR = REPO_ROOT / "products"


CONFIG_TEMPLATE = """\
slug: {slug}
displayName: "{display_name}"
pageTitle: "{display_name} — eBay Buying Guide"
headline: "{display_name} — eBay Buying Guide"
subtitle: "Current listings, sold-price history, and bidding strategy."
metaTag: "US eBay only"
audience: personal
budgetCurrency: USD

features:
  showAuctions: true
  showFeatured: true
  unitPriceField: null

variants:
{variants_block}
redFlags:
  seller:
    - "Account < 12 months old with under 25 feedback"
    - "0% positive feedback with (0) or (1) count"
    - "No returns + low feedback combo"
  listing:
    - "Shipping over $50 on a low-value item"
    - "\\"Parts only\\" / \\"Untested\\" / \\"Missing parts\\""
    - "Local pickup only (unless you're regional)"
    - "No photos or stock photos only"

usefulLinks: []
"""

VARIANT_TEMPLATE = """\
  - key: {key}
    label: "{label}"
    budget: 0
    manufacturer:
      url: ""
      label: ""
    ebaySearch:
      active:
        - ""
      sold:
        - ""
    selectionGuidance: |
      TODO: describe what to include / exclude in plain English.
"""


def slug_to_label(s: str) -> str:
    return " ".join(part.capitalize() for part in s.split("-"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", required=True)
    ap.add_argument("--variants", required=True, help="comma-separated variant keys, e.g. base,with-shifter")
    ap.add_argument("--display-name", help="defaults to the slug, title-cased")
    args = ap.parse_args()

    slug = args.slug
    display_name = args.display_name or slug_to_label(slug)
    variants = [v.strip() for v in args.variants.split(",") if v.strip()]
    if not variants:
        raise SystemExit("--variants must contain at least one key")

    target = PRODUCTS_DIR / slug
    if target.exists():
        raise SystemExit(f"{target} already exists, refusing to overwrite")
    (target / "data").mkdir(parents=True)

    variants_block = "".join(
        VARIANT_TEMPLATE.format(key=v, label=slug_to_label(v))
        for v in variants
    )
    config = CONFIG_TEMPLATE.format(
        slug=slug,
        display_name=display_name,
        variants_block=variants_block,
    )
    (target / "config.yaml").write_text(config)

    # Empty data stubs so render_html.py won't crash before the skill seeds them.
    empty_variants = {v: ([] if v != "manufacturer" else {}) for v in variants}
    (target / "data" / "active-listings.json").write_text(
        json.dumps({"variants": {v: [] for v in variants}}, indent=2) + "\n"
    )
    (target / "data" / "featured-listings.json").write_text(
        json.dumps({"variants": {v: None for v in variants}}, indent=2) + "\n"
    )
    (target / "data" / "manufacturer.json").write_text(
        json.dumps({"variants": {v: None for v in variants}}, indent=2) + "\n"
    )
    # No sold-stats.json — render_html.py will skip the product until the skill seeds it.

    print(f"scaffolded {target.relative_to(REPO_ROOT)}")
    print("next steps:")
    print(f"  1. edit {target.relative_to(REPO_ROOT)}/config.yaml — fill in budgets, search URLs, manufacturer.")
    print(f"  2. run: claude \"Refresh {slug}\"")


if __name__ == "__main__":
    main()
