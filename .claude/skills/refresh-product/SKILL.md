---
name: refresh-product
description: Refresh an eBay buying-guide product page using Chrome MCP and LLM judgment. Use when the user asks to refresh, update, or verify a product page in this repo (e.g. "refresh moza-r3-r5", "verify featured listings for gildan-blank-tshirts", "update active listings for X"). Takes a product slug and an optional scope (all | active | featured | sold | manufacturer).
---

# refresh-product

You are refreshing one product's data files and regenerating its page. This skill is the one and only data path — there is no API, no scheduled job, no scraper script. Chrome MCP plus your judgment is the system.

## 1. Inputs

The user names a product slug and may name a scope. Defaults:

- If no slug given, list every directory under `products/` and ask which to refresh.
- If no scope given, run `all` (manufacturer + sold + active + featured).

Valid scopes: `all`, `active`, `featured`, `sold`, `manufacturer`. Multiple scopes can be combined.

## 2. Load the config

Read `products/<slug>/config.yaml`. The fields that matter:

- `variants[]` — each has `key`, `label`, `shortLabel`, `budget`, `manufacturer.url`, `ebaySearch.active[]`, `ebaySearch.sold[]`, and `selectionGuidance`.
- `features.showAuctions`, `features.showFeatured`, `features.unitPriceField`.

You always write all four `data/*.json` files atomically per scope — don't leave half-written files. Each file is keyed `{"variants": {"<key>": ...}}` at the top level (except `sold-stats.json`, which also has top-level `tldr`, `tldrTitle`, `researchDate`, `snapshotDate`, `footer`).

## 3. Scope: manufacturer

For each variant with a `manufacturer.url`:

1. Open the URL via Chrome MCP (`chrome_navigate`, then `chrome_get_web_content`).
2. Identify the current MSRP (the crossed-out / original price) and the current sale price (the active price shown to buyers). Read them straight off the page — you can interpret typography/strikethrough cues better than CSS selectors can.
3. Write to `products/<slug>/data/manufacturer.json`:

```json
{
  "variants": {
    "<key>": {
      "msrp": 339,
      "sale": 299,
      "msrpLabel": "MSRP (Original)",
      "saleLabel": "Moza Sale (new)"
    }
  }
}
```

If a variant has no `manufacturer.url`, write `null` for that variant. If the page can't be loaded (CAPTCHA, 404), keep the previous JSON intact and tell the user which variant failed.

## 4. Scope: active

For each variant:

1. For each URL in `ebaySearch.active`, open it via Chrome MCP and read the top ~20 listings.
2. Use your judgment per the variant's `selectionGuidance` to filter for legitimate matches. Score on: title match, seller feedback %/count, condition, shipping reasonableness, returns policy.
3. Pick the top 3 listings per variant. For each, fill in:
   - `url`, `title` (include trailing " →"), `condition`, `sellerName`, `sellerFeedbackPct` (numeric, or `null` for new sellers), `sellerFeedbackCount` (string — e.g. `"647 feedback"`, `"963.8K, 112 sold"`, or `"0 feedback, joined Feb 2026"`), `sellerClass` (`"seller-good"` or `"seller-warn"`), `sellerExtra` (e.g. `"Free shipping · Free returns"`).
   - `pill`: `{"text": ..., "class": "good" | "warn" | "bad"}` — "Best Buy" / "Stretch Buy" / "Skip".
   - `cardClass`: `""`, `"warn"`, or `"skip"`.
   - `prices`: array of `{"label": ..., "value": ..., "class"?: "good" | "warn"}`. Always include Item Price, Shipping, All-In. Add Fair Bid and vs. Your Budget when applicable. If `features.unitPriceField` is set on the product (e.g. for t-shirts), also include a "Per Unit" entry computed as `allIn / pack_size`.
   - `verdict`: 1-2 sentences explaining why this is a buy / stretch / skip. Mention specific numbers.
   - `cta`: `{"label": "View on eBay →", "class": "secondary"}` (or `null` for skips).
4. Write `products/<slug>/data/active-listings.json` keyed by variant.

If `features.showFeatured` is true, also pick a single best candidate across the variant's listings and update the corresponding entry in `featured-listings.json` (see featured scope for shape). Set `lastVerified` to today's ISO date.

## 5. Scope: featured

Two cases:

**(a) The user explicitly invoked `featured` and only `featured`** (e.g. "verify featured for moza-r3-r5"): for each existing entry in `data/featured-listings.json`, open its `url` via Chrome MCP. If the page shows the listing still live, set `lastVerified` to today and leave the prices/title as-is. If the listing has ended/sold/been removed, set:

```json
{ "status": "ended", "endedOn": "<YYYY-MM-DD>", "lastVerified": "<today>" }
```

…and keep the `title` so the template can render the "this listing ended on X" banner.

**(b) The scope is `all` or includes `active`**: after the active step has picked top candidates, promote the single best one per variant to featured. Compute and include the full `bidMath` block when the featured listing is an auction.

`featured-listings.json` shape per variant (live):

```json
{
  "url": "...",
  "title": "... →",
  "status": "live",
  "lastVerified": "2026-05-16",
  "format": "auction",
  "auctionMeta": "Auction · 19 bids · Ends Sun May 17, 10:46 AM CT (~21h left)",
  "sellerName": "...",
  "sellerFeedbackPct": 100,
  "sellerFeedbackCount": "787 fb, since 1998",
  "sellerClass": "seller-good",
  "pill": {"text": "Best R5 Option", "class": "good"},
  "prices": [
    {"label": "Current Bid", "value": "$242.50"},
    {"label": "Shipping", "value": "$60.20"},
    {"label": "Current All-In", "value": "$302.70", "class": "good"},
    {"label": "Fair Bid (item)", "value": "$285", "class": "accent-2"},
    {"label": "Max Bid Cap (item)", "value": "$269.80", "class": "warn"}
  ],
  "description": "...",
  "cta": {"label": "Bid on eBay →", "class": ""},
  "bidMath": {
    "title": "💡 What to actually bid on this auction",
    "intro": "Two numbers, two questions:",
    "bullets": ["..."],
    "conflict": "...",
    "action": "..."
  }
}
```

If `features.showFeatured` is false (commodity products like t-shirts), set every variant entry to `null` and skip.

## 6. Scope: sold

For each variant:

1. For each URL in `ebaySearch.sold`, open via Chrome MCP and walk the sold listings. eBay's sold view shows the close date and final price. Capture all that pass `selectionGuidance` — typically 20-40 per variant over 90 days.
2. Bucket by condition: Used / Open Box / Brand New. Compute per condition:
   - `median item price` (item only)
   - `median all-in price` (item + shipping)
   - `range` (min–max all-in)
3. Compute `hitRateUnderBudget`: percentage of sold listings whose all-in came in at or below `variant.budget`.
4. Build the `stats` array (5-6 entries) — see the moza-r3-r5 file for the canonical shape. Highlight the hit-rate stat with `"highlight": "good"` if it's ≥50%, `"warn"` if 20-50%, `"bad"` if <20%.
5. Build `distribution`: pick 5-6 price buckets, count listings per bucket, color them green→yellow→red as the buckets cross `variant.budget`.
6. Build `timeline.used` / `.openBox` / `.brandNew`: each is an array of `{"x": "YYYY-MM-DD", "y": <price>}` for plotting. Include a `budgetLine` referencing `variant.budget` and the date range. Optionally add `extraLines` (e.g. for the manufacturer sale price).
7. Build `biddingTargets` (only meaningful when `features.showAuctions` is true): per-condition rows with `fairBidItem`, `fairBidAllIn` + `fairBidAllInClass` (`"under"` / `"close"` / `"over"`), `walkAway` + `walkAwayClass`, `hitRate`.
8. Write `strategyTitle` (e.g. `"For the R3 (Budget: $250)"`) and `strategy` (array of HTML-safe bullet strings — use `<strong>`, `<em>` freely; the template renders them with `| safe`).
9. Set `budgetPct` (your budget as % of MSRP, 0-100), `budgetVerdict` (`"good"` if budget ≥ market median, `"warn"` if below), and `budgetVerdictText`. Also `msrpPct=100` and `salePct` (manufacturer sale as % of MSRP) for the price-landscape bars. Also `allInMedian` and `allInMedianPct`.
10. Regenerate the top-level `tldr` and `tldrTitle` for the whole product based on what you saw across variants. Update `researchDate` and `snapshotDate` to today (e.g. `"May 17, 2026"`).
11. Update `footer` — one sentence summarizing the snapshot date and reminding the reader to re-check before buying.

Write `products/<slug>/data/sold-stats.json`.

## 7. Render

After writing JSON for the scopes you ran:

```
python scripts/render_html.py --product <slug>
```

This regenerates `products/<slug>/index.html` and the landing `index.html`. No other product page is touched.

## 8. Hand off to the user

Tell the user:

1. Which scopes ran and which variants succeeded.
2. Anything surprising you noticed (a CAPTCHA you solved, a listing format that didn't fit, the manufacturer page redesign).
3. Show `git diff --stat` so they can see what's about to be committed.
4. Wait for their go-ahead before staging or committing — they may want to edit prose first.

## 9. CAPTCHAs

If Chrome MCP hits a CAPTCHA mid-flow, do not retry programmatically. Tell the user the URL that triggered it, ask them to solve it in the visible browser window, and resume from where you left off. Never sleep-and-poll waiting for a CAPTCHA to clear on its own.
