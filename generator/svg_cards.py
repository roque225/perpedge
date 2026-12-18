"""Pure-Python SVG infographic card generator for X/Twitter, Pinterest, Shorts & OpenGraph."""

import html
from pathlib import Path
from typing import Dict, Any, List


def _esc(val: Any) -> str:
    return html.escape(str(val), quote=True)


def generate_landscape_arb_card(snapshot: Dict[str, Any], site_cfg: Dict[str, Any]) -> str:
    """Generate a 1200x675 dark quant-terminal SVG card of the Top 5 live funding arb spreads."""
    top5: List[Dict[str, Any]] = snapshot.get("opportunities", [])[:5]
    brand = _esc(site_cfg["brand_name"])
    domain_short = _esc(site_cfg["domain"].replace("https://", "").replace("http://", ""))
    ts = _esc(snapshot.get("generated_at_utc", "")[:16].replace("T", " ") + " UTC")
    max_apr = max([abs(o["spread_apr"]) for o in top5] + [1.0])

    rows_svg = []
    y = 215
    for idx, opp in enumerate(top5, start=1):
        bar_w = int(max(40, min(260, (max(opp["spread_apr"], 0) / max_apr) * 260)))
        be_text = f"{opp['breakeven_hours']}h BE" if opp.get("breakeven_hours") is not None else "N/A"
        row_bg = "#111a2e" if idx % 2 == 1 else "#0d1424"
        rows_svg.append(f"""
  <g transform="translate(48, {y})">
    <rect x="0" y="0" width="1104" height="68" rx="12" fill="{row_bg}" stroke="#1e293b" stroke-width="1"/>
    <text x="24" y="42" fill="#64748b" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="18" font-weight="700">#{idx}</text>
    <text x="72" y="34" fill="#f8fafc" font-family="-apple-system, BlinkMacSystemFont, Inter, sans-serif" font-size="22" font-weight="800">{_esc(opp['symbol'])}-PERP</text>
    <text x="72" y="54" fill="#94a3b8" font-family="-apple-system, BlinkMacSystemFont, Inter, sans-serif" font-size="13">{_esc(opp['sector'])}</text>

    <rect x="250" y="16" width="175" height="36" rx="8" fill="#064e3b" stroke="#10b981" stroke-opacity="0.4"/>
    <text x="264" y="39" fill="#6ee7b7" font-family="ui-monospace, monospace" font-size="14" font-weight="700">LONG {_esc(opp['long_venue_name'][:11])}</text>

    <rect x="440" y="16" width="175" height="36" rx="8" fill="#4c0519" stroke="#f43f5e" stroke-opacity="0.4"/>
    <text x="454" y="39" fill="#fda4af" font-family="ui-monospace, monospace" font-size="14" font-weight="700">SHORT {_esc(opp['short_venue_name'][:10])}</text>

    <rect x="640" y="25" width="260" height="18" rx="9" fill="#1e293b"/>
    <rect x="640" y="25" width="{bar_w}" height="18" rx="9" fill="url(#emeraldGrad)"/>

    <text x="1080" y="34" text-anchor="end" fill="#34d399" font-family="ui-monospace, monospace" font-size="22" font-weight="800">+{opp['spread_apr']:.1f}% APR</text>
    <text x="1080" y="54" text-anchor="end" fill="#94a3b8" font-family="ui-monospace, monospace" font-size="13">{_esc(be_text)} · Net ${_esc(opp['net_period_usd'])}/30d</text>
  </g>""")
        y += 78

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="675" viewBox="0 0 1200 675">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#060a13"/>
      <stop offset="100%" stop-color="#0d1729"/>
    </linearGradient>
    <linearGradient id="emeraldGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#06b6d4"/>
      <stop offset="100%" stop-color="#10b981"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="675" fill="url(#bgGrad)"/>
  <circle cx="1080" cy="80" r="220" fill="#10b981" fill-opacity="0.07"/>
  <circle cx="140" cy="600" r="200" fill="#06b6d4" fill-opacity="0.06"/>

  <!-- Header -->
  <rect x="48" y="40" width="180" height="34" rx="17" fill="#064e3b" stroke="#10b981" stroke-opacity="0.5"/>
  <circle cx="70" cy="57" r="5" fill="#10b981"/>
  <text x="84" y="62" fill="#a7f3d0" font-family="ui-monospace, monospace" font-size="13" font-weight="700">LIVE PERP RADAR</text>
  <text x="1152" y="62" text-anchor="end" fill="#94a3b8" font-family="ui-monospace, monospace" font-size="15">{ts}</text>

  <text x="48" y="122" fill="#f8fafc" font-family="-apple-system, BlinkMacSystemFont, Inter, sans-serif" font-size="40" font-weight="800">Top Delta-Neutral Funding Rate Spreads</text>
  <text x="48" y="156" fill="#94a3b8" font-family="-apple-system, BlinkMacSystemFont, Inter, sans-serif" font-size="19">Cross-Exchange Annualized Carry across 9 Top CEX &amp; DEX Perp Venues ($10K/leg est.)</text>

  <!-- Column headers -->
  <text x="120" y="198" fill="#64748b" font-family="ui-monospace, monospace" font-size="13" font-weight="700">ASSET</text>
  <text x="298" y="198" fill="#64748b" font-family="ui-monospace, monospace" font-size="13" font-weight="700">LONG LEG</text>
  <text x="488" y="198" fill="#64748b" font-family="ui-monospace, monospace" font-size="13" font-weight="700">SHORT LEG</text>
  <text x="688" y="198" fill="#64748b" font-family="ui-monospace, monospace" font-size="13" font-weight="700">SPREAD STRENGTH</text>
  <text x="1128" y="198" text-anchor="end" fill="#64748b" font-family="ui-monospace, monospace" font-size="13" font-weight="700">GROSS APR / 30D NET</text>

  {''.join(rows_svg)}

  <!-- Footer -->
  <line x1="48" y1="620" x2="1152" y2="620" stroke="#1e293b" stroke-width="1"/>
  <text x="48" y="652" fill="#f8fafc" font-family="-apple-system, BlinkMacSystemFont, Inter, sans-serif" font-size="20" font-weight="800">{brand}</text>
  <text x="172" y="652" fill="#64748b" font-family="-apple-system, BlinkMacSystemFont, Inter, sans-serif" font-size="16">Free Screener, Liquidation &amp; Risk Calculators</text>
  <text x="1152" y="652" text-anchor="end" fill="#34d399" font-family="ui-monospace, monospace" font-size="18" font-weight="700">{domain_short}</text>
</svg>
"""


def generate_vertical_shorts_card(snapshot: Dict[str, Any], site_cfg: Dict[str, Any]) -> str:
    """Generate a 1080x1920 vertical SVG graphic for YouTube Shorts, TikTok, Reels & Pinterest."""
    top5: List[Dict[str, Any]] = snapshot.get("opportunities", [])[:5]
    brand = _esc(site_cfg["brand_name"])
    domain_short = _esc(site_cfg["domain"].replace("https://", "").replace("http://", ""))
    ts = _esc(snapshot.get("generated_at_utc", "")[:10])

    cards = []
    y = 430
    for idx, opp in enumerate(top5, start=1):
        cards.append(f"""
  <g transform="translate(64, {y})">
    <rect x="0" y="0" width="952" height="215" rx="24" fill="#0f172a" stroke="#1e293b" stroke-width="2"/>
    <text x="36" y="66" fill="#64748b" font-family="ui-monospace, monospace" font-size="30" font-weight="700">#{idx}</text>
    <text x="108" y="68" fill="#f8fafc" font-family="-apple-system, BlinkMacSystemFont, Inter, sans-serif" font-size="42" font-weight="800">{_esc(opp['symbol'])}/USDT</text>
    <text x="916" y="68" text-anchor="end" fill="#34d399" font-family="ui-monospace, monospace" font-size="44" font-weight="800">+{opp['spread_apr']:.1f}%</text>
    <text x="916" y="102" text-anchor="end" fill="#94a3b8" font-family="ui-monospace, monospace" font-size="22">ANNUALIZED SPREAD</text>

    <rect x="36" y="122" width="420" height="62" rx="14" fill="#064e3b" stroke="#10b981" stroke-opacity="0.45"/>
    <text x="60" y="162" fill="#a7f3d0" font-family="ui-monospace, monospace" font-size="24" font-weight="700">LONG {_esc(opp['long_venue_name'])} ({opp['long_apr']:+.1f}%)</text>

    <rect x="496" y="122" width="420" height="62" rx="14" fill="#4c0519" stroke="#f43f5e" stroke-opacity="0.45"/>
    <text x="520" y="162" fill="#fecdd3" font-family="ui-monospace, monospace" font-size="24" font-weight="700">SHORT {_esc(opp['short_venue_name'])} ({opp['short_apr']:+.1f}%)</text>
  </g>""")
        y += 245

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 1080 1920">
  <defs>
    <linearGradient id="vbg" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#050914"/>
      <stop offset="100%" stop-color="#0c1528"/>
    </linearGradient>
    <linearGradient id="ctaGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#059669"/>
      <stop offset="100%" stop-color="#0891b2"/>
    </linearGradient>
  </defs>
  <rect width="1080" height="1920" fill="url(#vbg)"/>
  <circle cx="900" cy="200" r="320" fill="#10b981" fill-opacity="0.08"/>

  <rect x="64" y="96" width="320" height="54" rx="27" fill="#064e3b" stroke="#10b981"/>
  <text x="224" y="132" text-anchor="middle" fill="#a7f3d0" font-family="ui-monospace, monospace" font-size="22" font-weight="700">DAILY FUNDING ALPHA</text>
  <text x="1016" y="132" text-anchor="end" fill="#94a3b8" font-family="ui-monospace, monospace" font-size="24">{ts}</text>

  <text x="64" y="242" fill="#f8fafc" font-family="-apple-system, BlinkMacSystemFont, Inter, sans-serif" font-size="68" font-weight="900">Top 5 Delta-Neutral</text>
  <text x="64" y="320" fill="#34d399" font-family="-apple-system, BlinkMacSystemFont, Inter, sans-serif" font-size="68" font-weight="900">Funding Arb Spreads</text>
  <text x="64" y="378" fill="#94a3b8" font-family="-apple-system, BlinkMacSystemFont, Inter, sans-serif" font-size="28">Hyperliquid · OKX · Kraken · Gate.io · Bitget · KuCoin · dYdX</text>

  {''.join(cards)}

  <rect x="64" y="1685" width="952" height="150" rx="28" fill="url(#ctaGrad)"/>
  <text x="540" y="1750" text-anchor="middle" fill="#ffffff" font-family="-apple-system, BlinkMacSystemFont, Inter, sans-serif" font-size="36" font-weight="800">Track Live Spreads &amp; Free Risk Calculators</text>
  <text x="540" y="1802" text-anchor="middle" fill="#ecfdf5" font-family="ui-monospace, monospace" font-size="34" font-weight="700">{brand} → {domain_short}</text>
</svg>
"""


def write_all_cards(snapshot: Dict[str, Any], site_cfg: Dict[str, Any], out_dir: Path) -> List[Path]:
    """Generate and persist landscape + vertical SVG cards into out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []

    landscape_path = out_dir / "daily_arb_landscape.svg"
    landscape_path.write_text(generate_landscape_arb_card(snapshot, site_cfg), encoding="utf-8")
    paths.append(landscape_path)

    vertical_path = out_dir / "daily_arb_vertical.svg"
    vertical_path.write_text(generate_vertical_shorts_card(snapshot, site_cfg), encoding="utf-8")
    paths.append(vertical_path)

    return paths
