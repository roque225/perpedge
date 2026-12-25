"""Programmatic SEO static site builder for PerpEdge.

Generates 80+ unique, schema-annotated, interactive perpetual futures pages,
JSON API snapshot, visual SVG social cards, sitemap.xml, robots.txt, and llms.txt.
"""

import json
from itertools import combinations
from pathlib import Path
from typing import Dict, Any, List

from engine.market_data import collect_market_snapshot, BASE_DIR
from generator.templates import (
    SITE_CSS,
    SITE_JS,
    render_home_page,
    render_coin_funding_page,
    render_coin_liquidation_page,
    render_coin_position_page,
    render_compare_page,
    render_pro_page,
)
from generator.svg_cards import write_all_cards

DIST_DIR = BASE_DIR / "dist"


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def build_site(snapshot: Dict[str, Any] = None, live: bool = False) -> Dict[str, Any]:
    """Build the entire static pSEO website into dist/ and return build telemetry."""
    with open(BASE_DIR / "config" / "site.json", "r", encoding="utf-8") as f:
        site_cfg = json.load(f)
    with open(BASE_DIR / "config" / "affiliates.json", "r", encoding="utf-8") as f:
        affiliates_cfg = json.load(f)
    with open(BASE_DIR / "config" / "coins.json", "r", encoding="utf-8") as f:
        coins_cfg = json.load(f)

    if snapshot is None:
        snapshot = collect_market_snapshot(live=live, save=True)
    if live and "squeeze_setups" not in snapshot:
        try:
            from bot.squeeze_engine import scan_squeeze_setups
            sq_setups, _ = scan_squeeze_setups(snapshot, live=True)
            snapshot["squeeze_setups"] = sq_setups
        except Exception:
            pass

    # 1. Shared static assets, crisp PE favicon & live JSON data feed
    _write(DIST_DIR / "assets" / "style.css", SITE_CSS)
    _write(DIST_DIR / "assets" / "app.js", SITE_JS)
    _write(
        DIST_DIR / "favicon.svg",
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#10b981"/><stop offset="100%" stop-color="#06b6d4"/></linearGradient></defs><rect width="64" height="64" rx="16" fill="url(#g)"/><text x="32" y="43" text-anchor="middle" fill="#041019" font-family="-apple-system,Inter,sans-serif" font-size="28" font-weight="900">PE</text></svg>',
    )
    _write(DIST_DIR / "data" / "funding.json", json.dumps(snapshot, indent=2))

    # 2. Visual SVG cards for X/Twitter, Shorts, TikTok, Pinterest & OpenGraph
    card_paths = write_all_cards(snapshot, site_cfg, DIST_DIR / "cards")

    urls: List[tuple] = []
    domain = site_cfg["domain"].rstrip("/")
    lastmod = snapshot["generated_at_utc"][:10]

    # 3. Homepage + Pro page
    _write(DIST_DIR / "index.html", render_home_page(snapshot, site_cfg, affiliates_cfg, coins_cfg))
    urls.append((f"{domain}/", "1.0"))

    _write(DIST_DIR / "pro" / "index.html", render_pro_page(snapshot, site_cfg, affiliates_cfg, coins_cfg))
    urls.append((f"{domain}/pro/", "0.9"))

    # 4. Programmatic SEO Coin Pages (25 coins x 3 interactive tools = 75 pages)
    opp_by_sym = {o["symbol"]: o for o in snapshot.get("opportunities", [])}
    markets = snapshot.get("markets", {})

    for coin in coins_cfg:
        sym = coin["symbol"]
        slug = coin["slug"]
        m_entry = dict(markets.get(sym, {"mark_price": coin["default_price"], "venues": {}}))
        m_entry["generated_at_utc"] = snapshot["generated_at_utc"]
        m_entry["source"] = snapshot["source"]
        mark_px = m_entry.get("mark_price") or coin["default_price"]

        opp = opp_by_sym.get(sym)
        if not opp:
            # Ensure every coin always builds its /funding-rate/{slug}/ page (zero 404s)
            first_vid = next(iter(m_entry.get("venues", {})), "binance")
            first_v = m_entry.get("venues", {}).get(first_vid, {"apr": 0.0, "rate_8h_pct": 0.0})
            ex_name = affiliates_cfg["exchanges"].get(first_vid, {}).get("name", first_vid.title())
            opp = {
                "symbol": sym,
                "slug": slug,
                "name": coin["name"],
                "sector": coin["sector"],
                "volatility_profile": coin["volatility_profile"],
                "mark_price": mark_px,
                "long_venue": first_vid,
                "long_venue_name": ex_name,
                "long_apr": first_v["apr"],
                "long_rate_8h_pct": first_v["rate_8h_pct"],
                "short_venue": first_vid,
                "short_venue_name": ex_name,
                "short_apr": first_v["apr"],
                "short_rate_8h_pct": first_v["rate_8h_pct"],
                "spread_apr": 0.0,
                "daily_yield_pct": 0.0,
                "round_trip_fee_pct": 0.2,
                "total_fee_usd": 20.0,
                "breakeven_hours": None,
                "breakeven_days": None,
                "gross_period_usd": 0.0,
                "net_period_usd": -20.0,
                "effective_net_apr": -2.4,
            }
        html_funding = render_coin_funding_page(
            coin=coin,
            opp=opp,
            market_entry=m_entry,
            site_cfg=site_cfg,
            affiliates_cfg=affiliates_cfg,
            coins_cfg=coins_cfg,
        )
        _write(DIST_DIR / "funding-rate" / slug / "index.html", html_funding)
        urls.append((f"{domain}/funding-rate/{slug}/", "0.85"))

        html_liq = render_coin_liquidation_page(
            coin=coin,
            mark_price=mark_px,
            snapshot=snapshot,
            site_cfg=site_cfg,
            affiliates_cfg=affiliates_cfg,
            coins_cfg=coins_cfg,
        )
        _write(DIST_DIR / "liquidation-calculator" / slug / "index.html", html_liq)
        urls.append((f"{domain}/liquidation-calculator/{slug}/", "0.80"))

        html_pos = render_coin_position_page(
            coin=coin,
            mark_price=mark_px,
            snapshot=snapshot,
            site_cfg=site_cfg,
            affiliates_cfg=affiliates_cfg,
            coins_cfg=coins_cfg,
        )
        _write(DIST_DIR / "position-size-calculator" / slug / "index.html", html_pos)
        urls.append((f"{domain}/position-size-calculator/{slug}/", "0.75"))

    # 5. Head-to-Head Exchange Fee Comparison pSEO Pages (all C(N,2) combinations)
    ex_ids = list(affiliates_cfg["exchanges"].keys())
    all_pairs = list(combinations(ex_ids, 2))
    for ex_a, ex_b in all_pairs:
        html_cmp = render_compare_page(
            ex_a_id=ex_a,
            ex_b_id=ex_b,
            all_pairs=all_pairs,
            snapshot=snapshot,
            site_cfg=site_cfg,
            affiliates_cfg=affiliates_cfg,
            coins_cfg=coins_cfg,
        )
        _write(DIST_DIR / "compare" / f"{ex_a}-vs-{ex_b}" / "index.html", html_cmp)
        urls.append((f"{domain}/compare/{ex_a}-vs-{ex_b}/", "0.85"))

    # 6. sitemap.xml, robots.txt & llms.txt (SEO + AI Search Discovery)
    sitemap_entries = "\n".join(
        f"  <url><loc>{u}</loc><lastmod>{lastmod}</lastmod><changefreq>hourly</changefreq><priority>{prio}</priority></url>"
        for u, prio in urls
    )
    sitemap_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{sitemap_entries}
</urlset>
"""
    _write(DIST_DIR / "sitemap.xml", sitemap_xml)

    robots_txt = f"""User-agent: *
Allow: /

Sitemap: {domain}/sitemap.xml
"""
    _write(DIST_DIR / "robots.txt", robots_txt)

    top3 = snapshot.get("opportunities", [])[:3]
    top3_lines = "\n".join(
        f"- {o['symbol']}: +{o['spread_apr']:.1f}% APR (Long {o['long_venue_name']} / Short {o['short_venue_name']}, Break-even {o['breakeven_hours']}h)"
        for o in top3
    )
    llms_txt = f"""# {site_cfg['brand_name']} — Perpetual Futures Funding Arbitrage & Risk Intelligence

> {site_cfg['tagline']}

## Live Data Endpoint
- JSON Snapshot: {domain}/data/funding.json

## Current Top Funding Rate Arbitrage Opportunities ({snapshot['generated_at_utc']})
{top3_lines}

## Core Free Tools
- Live Funding Arbitrage Screener: {domain}/
- BTC Liquidation Calculator: {domain}/liquidation-calculator/btc/
- BTC Position Size & Kelly Calculator: {domain}/position-size-calculator/btc/
- Hyperliquid vs Bybit Perpetual Fee Comparison: {domain}/compare/hyperliquid-vs-bybit/
- Pro Alerts & Python Risk Kit: {domain}/pro/
"""
    _write(DIST_DIR / "llms.txt", llms_txt)

    return {
        "pages_generated": len(urls),
        "cards_generated": len(card_paths),
        "source": snapshot["source"],
        "dist_dir": str(DIST_DIR),
    }


if __name__ == "__main__":
    stats = build_site(live=False)
    print(f"Built {stats['pages_generated']} pSEO pages + {stats['cards_generated']} SVG cards into {stats['dist_dir']}")
