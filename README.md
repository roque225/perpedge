# PerpEdge — Automated Perpetual Funding Arbitrage Micro-SaaS & pSEO Engine

Zero-dependency Python 3.9+ automated digital income platform targeting the English US/Global crypto perpetuals market.

## What Is Built Inside
- **`engine/market_data.py`**: Live multi-exchange perpetual funding aggregator (Hyperliquid 1h + Binance/Bybit/OKX 8h normalized to true APR) with automatic offline fallback.
- **`engine/calculators.py`**: Exact math engine for delta-neutral funding arbitrage break-even, isolated/cross liquidation price, Half-Kelly position sizing, and monthly exchange fee savings.
- **`generator/build_site.py`**: Programmatic SEO generator producing **83 static interactive HTML pages** (`dist/`), `sitemap.xml`, `robots.txt`, `llms.txt`, `data/funding.json`, and dark quant-terminal SVG visual cards (`1200x675` X/Twitter + `1080x1920` Shorts/TikTok/Pinterest).
- **`bot/alert_engine.py`**: SQLite-deduplicated tiered alert dispatcher for Free & Pro Telegram channels + Discord webhooks.
- **`bot/content_factory.py`**: Daily X/Twitter thread, 40-second Shorts/TikTok script, and HTML email newsletter builder powered by live spreads.
- **`api/cloudflare_worker.js`**: `$0/mo` serverless API handling email capture, Polar.sh (Merchant of Record) & NOWPayments (USDC) payment webhooks, and automated Pro license provisioning.
- **`digital_kit/perp_risk_toolkit.py`**: Ready-to-sell `$39` standalone Python Quant Risk, Monte Carlo & Funding Scanner Kit.
- **`.github/workflows/autopilot.yml`**: Runs every 4 hours on GitHub Actions free tier to refresh live data, send alerts, generate social assets, and deploy `dist/` to Cloudflare Pages.

## Quick Start
```bash
python3 run_autopilot.py --all --offline
python3 tests/test_suite.py
python3 run_autopilot.py --serve --port 8080
```

See [LAUNCH_PLAYBOOK.md](LAUNCH_PLAYBOOK.md) for the complete 45-minute production launch & monetization guide.
