"""Automated daily social media & newsletter content factory powered by live funding data.

Produces non-spammy, quantitative market briefings ready for X/Twitter, YouTube Shorts/TikTok,
Reddit quant communities, and Resend/Brevo HTML email newsletters.
"""

import json
import os
import ssl
import urllib.request
from pathlib import Path
from typing import Dict, Any, List

from engine.market_data import BASE_DIR

SOCIAL_OUT_DIR = BASE_DIR / "output" / "social"


def build_x_thread(snapshot: Dict[str, Any], site_cfg: Dict[str, Any]) -> str:
    opps = snapshot.get("opportunities", [])[:5]
    domain = site_cfg["domain"].rstrip("/")
    date_str = snapshot["generated_at_utc"][:10]
    top = opps[0]

    lines_top3 = "\n".join(
        f"{i}. ${o['symbol']}: +{o['spread_apr']:.1f}% APR | Long {o['long_venue_name']} / Short {o['short_venue_name']} ({o['breakeven_hours']}h fee BE)"
        for i, o in enumerate(opps[:3], start=1)
    )

    tweet1 = (
        f"[TWEET 1 — ATTACH dist/cards/daily_arb_landscape.svg]\n"
        f"Perpetual funding rates are diverging sharply across Hyperliquid, OKX, Kraken, Gate.io, Bitget, KuCoin & dYdX today ({date_str}).\n\n"
        f"Top delta-neutral spread right now:\n"
        f"${top['symbol']}-PERP at +{top['spread_apr']:.1f}% annualized APR.\n\n"
        f"Here are today's top 3 market-neutral funding setups (net of fees) 🧵👇"
    )
    tweet2 = (
        f"[TWEET 2 — LIVE NUMBERS]\n"
        f"Today's Top 3 Cross-Exchange Funding Spreads:\n\n"
        f"{lines_top3}\n\n"
        f"Note: DEX & Kraken perps settle every 1h while CEXs settle every 4h–8h. All figures above are normalized to true annualized APR."
    )
    tweet3 = (
        f"[TWEET 3 — RISK & EXECUTION MATH]\n"
        f"Before opening any funding arb pair, always check two things:\n"
        f"1) Round-trip taker fees ({top['round_trip_fee_pct']}% on {top['symbol']} → {top['breakeven_hours']}h to break even)\n"
        f"2) Liquidation distance on the volatile leg (never exceed 2x–3x leverage on high-beta alts)."
    )
    tweet4 = (
        f"[TWEET 4 — CTA TO pSEO TOOL]\n"
        f"Simulate exact 30-day net profit & liquidation buffers for free on {site_cfg['brand_name']}:\n\n"
        f"🔎 Live Screener: {domain}/\n"
        f"🧮 {top['symbol']} Arb Simulator: {domain}/funding-rate/{top['slug']}/\n"
        f"⚡ Real-time Telegram alerts: {site_cfg['telegram_channel']}"
    )
    return "\n\n---\n\n".join([tweet1, tweet2, tweet3, tweet4]) + "\n"


def build_shorts_script(snapshot: Dict[str, Any], site_cfg: Dict[str, Any]) -> str:
    top3 = snapshot.get("opportunities", [])[:3]
    domain_clean = site_cfg["domain"].replace("https://", "").replace("http://", "")
    top = top3[0]
    return f"""# 40-Second YouTube Shorts / TikTok / Reels Script ({snapshot['generated_at_utc'][:10]})
**Visual Asset:** `dist/cards/daily_arb_vertical.svg` (animate row reveal 1-by-1 in CapCut / Remotion)

## [0:00 – 0:04] Hook
"Right now, crypto perp traders are paying over {top['short_apr']:.0f}% annualized funding on {top['short_venue_name']} for {top['symbol']}—while {top['long_venue_name']} is way lower."

## [0:04 – 0:18] Data Breakdown
"That creates a +{top['spread_apr']:.1f}% APR delta-neutral spread. Here are the top 3 spreads live today:
Number 1: {top3[0]['symbol']} at +{top3[0]['spread_apr']:.1f}% APR — Long {top3[0]['long_venue_name']}, Short {top3[0]['short_venue_name']}.
Number 2: {top3[1]['symbol']} at +{top3[1]['spread_apr']:.1f}% APR.
Number 3: {top3[2]['symbol']} at +{top3[2]['spread_apr']:.1f}% APR."

## [0:18 – 0:32] Real-World Catch (Builds Massive Trust)
"Wait—don't jump in blindly. On {top['symbol']}, round-trip trading fees take {top['breakeven_hours']} hours of funding just to break even, and funding rates can flip fast. Keep leverage at 2x to 3x max."

## [0:32 – 0:40] CTA
"Check the live funding screener and free liquidation calculator at {domain_clean} — link in bio. Not financial advice."
"""


def build_newsletter_html(snapshot: Dict[str, Any], site_cfg: Dict[str, Any]) -> str:
    top5 = snapshot.get("opportunities", [])[:5]
    domain = site_cfg["domain"].rstrip("/")
    rows = ""
    for o in top5:
        rows += (
            f"<tr>"
            f"<td style='padding:10px;border-bottom:1px solid #1e293b;color:#f8fafc;font-weight:700;'>{o['symbol']}</td>"
            f"<td style='padding:10px;border-bottom:1px solid #1e293b;color:#6ee7b7;'>Long {o['long_venue_name']}</td>"
            f"<td style='padding:10px;border-bottom:1px solid #1e293b;color:#fda4af;'>Short {o['short_venue_name']}</td>"
            f"<td style='padding:10px;border-bottom:1px solid #1e293b;color:#34d399;font-weight:700;'>+{o['spread_apr']:.1f}% APR</td>"
            f"<td style='padding:10px;border-bottom:1px solid #1e293b;color:#cbd5e1;'>{o['breakeven_hours']}h BE</td>"
            f"</tr>"
        )
    return f"""<!DOCTYPE html>
<html>
<body style="margin:0;padding:24px;background:#060a13;color:#f1f5f9;font-family:-apple-system,BlinkMacSystemFont,Inter,sans-serif;">
  <div style="max-width:620px;margin:0 auto;background:#0c1322;border:1px solid #1e293b;border-radius:14px;padding:24px;">
    <div style="color:#34d399;font-size:12px;font-weight:700;letter-spacing:0.06em;text-transform:uppercase;">{site_cfg['brand_name']} Daily Funding Digest · {snapshot['generated_at_utc'][:10]}</div>
    <h1 style="font-size:22px;margin:10px 0 8px;color:#ffffff;">Top 5 Delta-Neutral Perpetual Spreads Today</h1>
    <p style="color:#94a3b8;font-size:14px;line-height:1.5;">Normalized across 9 top CEX &amp; DEX venues (1h, 4h, and 8h funding intervals). Always confirm execution fees and leverage buffers before entering.</p>
    <table style="width:100%;border-collapse:collapse;font-size:13px;margin:18px 0;">
      <thead>
        <tr style="text-align:left;color:#64748b;border-bottom:1px solid #2d3f5e;">
          <th style="padding:8px;">Coin</th><th style="padding:8px;">Long</th><th style="padding:8px;">Short</th><th style="padding:8px;">Spread</th><th style="padding:8px;">Breakeven</th>
        </tr>
      </thead>
      <tbody>{rows}</tbody>
    </table>
    <div style="text-align:center;margin-top:22px;">
      <a href="{domain}/" style="display:inline-block;background:#10b981;color:#04131c;font-weight:700;padding:12px 20px;border-radius:10px;text-decoration:none;margin-right:8px;">Open Live Screener</a>
      <a href="{domain}/pro/" style="display:inline-block;background:#1e293b;color:#f8fafc;font-weight:700;padding:12px 20px;border-radius:10px;text-decoration:none;">Unlock Pro Alerts (${site_cfg['pricing']['pro_monthly_usd']}/mo)</a>
    </div>
    <p style="color:#64748b;font-size:11px;margin-top:24px;text-align:center;">Informational data only, not financial advice. © 2026 {site_cfg['brand_name']}.</p>
  </div>
</body>
</html>
"""


def build_captions_and_launch_pack(snapshot: Dict[str, Any], site_cfg: Dict[str, Any]) -> str:
    """Generate ready-to-copy TikTok, IG Reels, YouTube Shorts captions + Reddit/ShowHN launch posts."""
    opps = snapshot.get("opportunities", [])[:3]
    top = opps[0]
    domain = site_cfg["domain"].rstrip("/")
    tg = site_cfg.get("telegram_channel", "https://t.me/PerpEdgeLive")
    date_str = snapshot["generated_at_utc"][:10]
    be = top.get("breakeven_hours") or 24.0

    return f"""# Ready-to-Post Traffic Pack ({date_str}) — Upload `daily_short.mp4` + Copy/Paste Below

## 1. TikTok Caption (Copy & Paste)
${top['symbol']} perp funding spread just hit +{top['spread_apr']:.1f}% APR across {top['long_venue_name'].split()[0]} & {top['short_venue_name'].split()[0]} 😳
Check the {be:.0f}h fee break-even before entering. Free live screener & Telegram alerts in bio!
#crypto #cryptotrading #perpetualfutures #defi #hyperliquid #fundingrate #tradingtips #altcoins

---

## 2. Instagram Reels Caption (Copy & Paste)
Most traders only look at price charts — quants watch cross-exchange funding spreads 📊

Today's Top 3 Delta-Neutral Perp Spreads ({date_str}):
1️⃣ ${opps[0]['symbol']}: +{opps[0]['spread_apr']:.1f}% APR ({opps[0]['long_venue_name'].split()[0]} / {opps[0]['short_venue_name'].split()[0]})
2️⃣ ${opps[1]['symbol']}: +{opps[1]['spread_apr']:.1f}% APR
3️⃣ ${opps[2]['symbol']}: +{opps[2]['spread_apr']:.1f}% APR

⚠️ Always verify round-trip trading fees ({be:.0f}h break-even on ${top['symbol']}) and cap leverage at 2x–3x.

Comment "PERP" or grab the free live screener + Telegram alerts via the link in bio! (Not financial advice)
#cryptotrading #perps #defi #quanttrading #bitcoin #solana #cryptoarbitrage #fintech

---

## 3. YouTube Shorts (Title + Description + Pinned Comment)
**Title (<= 70 chars):**
+{top['spread_apr']:.0f}% APR Crypto Funding Spread on ${top['symbol']} Right Now (Math Explained)

**Description:**
Live cross-exchange perpetual funding rate arbitrage spreads across Hyperliquid, OKX, Kraken, Gate.io, Bitget, KuCoin & dYdX ({date_str}).
🔎 Free Live Screener & Calculators: {domain}/
⚡ Free Live Telegram Alerts: {tg}
Informational analytics only — not financial advice.
#shorts #crypto #cryptotrading #defi #hyperliquid #trading

**Pinned Comment (POST THIS IMMEDIATELY AFTER UPLOADING):**
Free live screener (all 25 perp pairs + liquidation & fee break-even calculator): {domain}/
Free Telegram funding alerts (>=25% APR): {tg}

---

## 4. Reddit Launch Post (r/algotrading, r/defi, r/SideProject — Copy & Paste)
**Title:**
I built a free live cross-exchange perpetual funding arbitrage & fee break-even screener (9 CEX & DEX venues normalized to true APR)

**Body:**
Hey everyone — I got tired of manually checking 9 exchange tabs and normalizing 1-hour DEX/Kraken funding intervals against 4h/8h CEX intervals (plus calculating round-trip taker fee break-even hours before entering a delta-neutral pair).

So I built **PerpEdge**, a lightweight free web screener + risk suite:
- Live screener normalizing Hyperliquid, OKX, Kraken, Gate.io, Bitget, KuCoin, dYdX, Binance & Bybit funding rates to true annualized APR: {domain}/
- Per-coin funding arbitrage simulator with maker/taker fee break-even math (e.g. today ${top['symbol']} is showing a +{top['spread_apr']:.1f}% APR spread, {be:.1f}h taker break-even): {domain}/funding-rate/{top['slug']}/
- Isolated/Cross perpetual liquidation & Half-Kelly position sizing calculators: {domain}/liquidation-calculator/btc/

Everything updates automatically from public exchange endpoints. Would love feedback on what additional venues (dYdX, Drift, Lighter?) or metrics (OI-weighted funding, 7d rolling average) you'd want added next!
"""


def generate_daily_content_pack(snapshot: Dict[str, Any], send_newsletter: bool = False) -> Dict[str, Any]:
    """Generate daily X thread, Shorts script, captions/launch pack, and HTML newsletter."""
    with open(BASE_DIR / "config" / "site.json", "r", encoding="utf-8") as f:
        site_cfg = json.load(f)

    date_folder = SOCIAL_OUT_DIR / snapshot["generated_at_utc"][:10]
    date_folder.mkdir(parents=True, exist_ok=True)

    x_path = date_folder / "x_thread.txt"
    shorts_path = date_folder / "shorts_script.md"
    captions_path = date_folder / "captions_and_launch.md"
    news_path = date_folder / "newsletter.html"

    x_path.write_text(build_x_thread(snapshot, site_cfg), encoding="utf-8")
    shorts_path.write_text(build_shorts_script(snapshot, site_cfg), encoding="utf-8")
    captions_path.write_text(build_captions_and_launch_pack(snapshot, site_cfg), encoding="utf-8")
    news_html = build_newsletter_html(snapshot, site_cfg)
    news_path.write_text(news_html, encoding="utf-8")

    email_sent = False
    resend_key = os.environ.get("RESEND_API_KEY", "").strip()
    digest_to = os.environ.get("DIGEST_TEST_TO", "").strip()
    if send_newsletter and resend_key and digest_to:
        try:
            payload = {
                "from": f"{site_cfg['brand_name']} <digest@{site_cfg['domain'].replace('https://', '').strip('/')}>",
                "to": [digest_to],
                "subject": f"Top Perp Funding Spread: {snapshot['opportunities'][0]['symbol']} +{snapshot['opportunities'][0]['spread_apr']:.1f}% APR",
                "html": news_html,
            }
            req = urllib.request.Request(
                "https://api.resend.com/emails",
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Authorization": f"Bearer {resend_key}",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=8, context=ssl.create_default_context()) as resp:
                email_sent = resp.status in (200, 201)
        except Exception:
            email_sent = False

    return {
        "output_dir": str(date_folder),
        "files": [str(x_path), str(shorts_path), str(captions_path), str(news_path)],
        "newsletter_sent": email_sent,
    }
