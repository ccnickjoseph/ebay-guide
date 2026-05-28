"""Discover and load products from products/*/config.yaml."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
PRODUCTS_DIR = REPO_ROOT / "products"


@dataclass
class Product:
    slug: str
    path: Path
    config: dict[str, Any]
    data: dict[str, Any] = field(default_factory=dict)

    @property
    def display_name(self) -> str:
        return self.config.get("displayName", self.slug)

    @property
    def audience(self) -> str:
        return self.config.get("audience", "personal")

    @property
    def data_dir(self) -> Path:
        return self.path / "data"

    def last_refresh(self) -> str | None:
        files = list(self.data_dir.glob("*.json")) if self.data_dir.exists() else []
        if not files:
            return None
        latest = max(f.stat().st_mtime for f in files)
        return datetime.fromtimestamp(latest, tz=timezone.utc).strftime("%Y-%m-%d")

    def load_data(self) -> None:
        self.data = {}
        for name in ("sold-stats", "active-listings", "featured-listings", "manufacturer"):
            p = self.data_dir / f"{name}.json"
            if p.exists():
                self.data[name.replace("-", "_")] = json.loads(p.read_text())
            else:
                self.data[name.replace("-", "_")] = None


def discover() -> list[Product]:
    if not PRODUCTS_DIR.exists():
        return []
    products: list[Product] = []
    for cfg in sorted(PRODUCTS_DIR.glob("*/config.yaml")):
        config = yaml.safe_load(cfg.read_text())
        slug = config.get("slug") or cfg.parent.name
        products.append(Product(slug=slug, path=cfg.parent, config=config))
    return products


def get(slug: str) -> Product:
    for p in discover():
        if p.slug == slug:
            return p
    raise SystemExit(f"unknown product slug: {slug!r}. known: {[p.slug for p in discover()]}")


def headline_for(product: Product) -> str | None:
    """One-line summary for the landing card. Picks the best deal across variants."""
    active = (product.data or {}).get("active_listings")
    if not active or not active.get("variants"):
        return None
    best = None
    for vkey, listings in active["variants"].items():
        for L in listings or []:
            if L.get("pill", {}).get("class") in ("good",):
                price = next((p["value"] for p in L.get("prices", []) if p["label"] == "All-In"), None)
                if price:
                    best = f"Best deal: {L['title'].rstrip(' →')} ({price})"
                    break
        if best:
            break
    return best
