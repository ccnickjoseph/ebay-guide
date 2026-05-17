# eBay buying guides

A generator for sold-price-anchored eBay buying-guide pages. One page per product; refreshed on demand from Claude Code on your own machine using Chrome MCP. No automation, no API keys, no schedules.

## How to refresh a product

From the repo root, in Claude Code:

```
claude "Refresh moza-r3-r5"
```

This triggers the [`refresh-product`](.claude/skills/refresh-product/SKILL.md) skill, which uses Chrome MCP to:

1. Pull the manufacturer's current MSRP / sale price.
2. Pull the top current active listings.
3. Pull and analyze the last 90 days of sold listings (medians, distributions, bid targets).
4. Re-pick a featured listing if applicable.
5. Re-render the product's HTML page + the landing page.

Narrower scopes are supported:

```
claude "Verify featured listings for moza-r3-r5"
claude "Refresh active listings for gildan-blank-tshirts"
claude "Refresh sold stats for moza-r3-r5"
```

Only the named scope runs. Other product pages are untouched.

A full refresh takes a few minutes per product and may pause if eBay shows a CAPTCHA — solve it in the visible browser window and the skill resumes.

## How to add a new product

```
python scripts/new_product.py --slug logitech-g29 --variants base,with-shifter
```

This creates `products/logitech-g29/` with a config skeleton and empty data files. Then:

1. Edit `products/logitech-g29/config.yaml` — fill in `variants[].budget`, `variants[].manufacturer.url`, `variants[].ebaySearch.active`, `variants[].ebaySearch.sold`, and `variants[].selectionGuidance`.
2. For commodity products (no auctions, no single "featured" pick), set `features.showAuctions: false` and `features.showFeatured: false`. Set `features.unitPriceField` to the price-per-unit column name if you want it (e.g. `pricePerShirt`).
3. Run `claude "Refresh logitech-g29"` to seed all four data files in one go.

## Repo layout

```
ebay-guide/
├── index.html                          # generated landing page
├── products/<slug>/
│   ├── index.html                      # generated product page
│   ├── config.yaml                     # per-product config
│   └── data/
│       ├── active-listings.json
│       ├── featured-listings.json
│       ├── manufacturer.json
│       └── sold-stats.json
├── templates/                          # Jinja2 templates (product + landing)
├── scripts/
│   ├── render_html.py                  # data + template → HTML
│   ├── new_product.py                  # scaffolder
│   └── product_registry.py             # discovers products/*/config.yaml
├── .claude/skills/refresh-product/
│   └── SKILL.md                        # the refresh skill
├── _archive/                           # historical hand-built pages, not served
└── requirements.txt
```

## When something looks wrong

| Symptom | Likely cause |
|---|---|
| Product page didn't update after a refresh | `render_html.py` didn't run, or the data JSON didn't change. Re-run `python scripts/render_html.py --product <slug>`. |
| `render_html.py` says "no sold-stats.json yet" | The skill never finished a sold-stats scope for this product. Run `claude "Refresh sold stats for <slug>"`. |
| Featured listing on the page says "ended on …" | The last `featured` verification found the auction over. Either rerun `Refresh active for <slug>` to pick a new featured listing, or run a full `Refresh <slug>`. |
| Landing card says "no data yet" | The product hasn't been seeded. Run a full refresh. |
| Chart looks empty | Check `sold-stats.json.variants.<key>.distribution.data` and `timeline.*`. Empty arrays render an empty chart. |

## Setup (first time, local)

```
pip install -r requirements.txt
```

The skill uses Chrome MCP, which you should already have configured for Claude Code.
