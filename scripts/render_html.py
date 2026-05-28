"""Render product pages and the landing page from data + templates.

Usage:
    python scripts/render_html.py                 # render all products + landing
    python scripts/render_html.py --product SLUG  # render one product + landing
"""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, ChainableUndefined

import product_registry as registry

REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = REPO_ROOT / "templates"


def make_env() -> Environment:
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=False,
        keep_trailing_newline=True,
        undefined=ChainableUndefined,
    )
    return env


def render_product(env: Environment, product: registry.Product) -> Path | None:
    product.load_data()
    if not product.data.get("sold_stats"):
        print(f"  skip {product.slug}: no sold-stats.json yet")
        return None
    tmpl = env.get_template("product.template.html")
    html = tmpl.render(
        product=product.config,
        sold_stats=product.data["sold_stats"],
        active_listings=product.data.get("active_listings"),
        featured_listings=product.data.get("featured_listings"),
        manufacturer=product.data.get("manufacturer"),
    )
    out = product.path / "index.html"
    out.write_text(html)
    print(f"  wrote {out.relative_to(REPO_ROOT)}")
    return out


def render_landing(env: Environment, products: list[registry.Product]) -> Path:
    groups: dict[str, list[dict]] = {}
    for p in products:
        p.load_data()
        entry = {
            "slug": p.slug,
            "displayName": p.display_name,
            "lastRefresh": p.last_refresh(),
            "headline": registry.headline_for(p),
        }
        key = "Personal" if p.audience == "personal" else p.audience.replace("client:", "Client — ")
        groups.setdefault(key, []).append(entry)

    tmpl = env.get_template("landing.template.html")
    html = tmpl.render(
        groups=groups,
        generatedAt=date.today().isoformat(),
    )
    out = REPO_ROOT / "index.html"
    out.write_text(html)
    print(f"  wrote {out.relative_to(REPO_ROOT)}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--product", help="render only this slug (landing is always re-rendered)")
    args = ap.parse_args()

    env = make_env()
    all_products = registry.discover()
    if not all_products:
        print("no products found under products/")
        return

    if args.product:
        render_product(env, registry.get(args.product))
    else:
        for p in all_products:
            render_product(env, p)
    render_landing(env, all_products)


if __name__ == "__main__":
    main()
