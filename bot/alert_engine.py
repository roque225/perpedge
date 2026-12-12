"""Automated cross-exchange funding arbitrage alert engine with SQLite deduplication.

Dispatches tiered real-time alerts to:
- Public Free Telegram channel (>= free_channel_min_apr) with upgrade CTA
- Paid VIP Pro Telegram channel (>= pro_channel_min_apr) with full execution specs
- Optional Discord Webhook
"""

import json
import os
import sqlite3
import ssl
import urllib.error
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, Any, List

from engine.market_data import BASE_DIR

STATE_DB = BASE_DIR / "data" / "state.db"


def _init_db(db_path: Path = STATE_DB) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS sent_alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            channel TEXT NOT NULL,
            symbol TEXT NOT NULL,
            spread_apr REAL NOT NULL,
            sent_at_utc TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def _should_send(conn: sqlite3.Connection, channel: str, symbol: str, spread_apr: float, cooldown_hours: int = 6) -> bool:
    cur = conn.execute(
        "SELECT spread_apr, sent_at_utc FROM sent_alerts WHERE channel = ? AND symbol = ? ORDER BY id DESC LIMIT 1",
        (channel, symbol),
    )
    row = cur.fetchone()
    if not row:
        return True
    last_apr, last_ts = row
    last_dt = datetime.fromisoformat(last_ts.replace("Z", "+00:00"))
    now_dt = datetime.now(timezone.utc)
    if (now_dt - last_dt) >= timedelta(hours=cooldown_hours):
        return True
    # Allow immediate re-alert if spread widened materially (+15% APR jump)
    return (spread_apr - float(last_apr)) >= 15.0


def _record_sent(conn: sqlite3.Connection, channel: str, symbol: str, spread_apr: float) -> None:
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    conn.execute(
        "INSERT INTO sent_alerts (channel, symbol, spread_apr, sent_at_utc) VALUES (?, ?, ?, ?)",
        (channel, symbol, spread_apr, now_iso),
    )
    conn.commit()


def format_telegram_alert(opp: Dict[str, Any], tier: str, site_cfg: Dict[str, Any]) -> str:
    domain = site_cfg["domain"].rstrip("/")
    coin_url = f"{domain}/funding-rate/{opp['slug']}/"
    pro_url = f"{domain}/pro/"
    be = f"{opp['breakeven_hours']}h" if opp.get("breakeven_hours") is not None else "N/A"

    if tier == "pro":
        return (
            f"⚡ <b>PERPEDGE PRO ALERT · {opp['symbol']}-PERP</b>\n\n"
            f"📈 <b>Delta-Neutral Spread:</b> +{opp['spread_apr']:.2f}% APR\n"
            f"🟢 <b>LONG:</b> {opp['long_venue_name']} ({opp['long_apr']:+.2f}% APR)\n"
            f"🔴 <b>SHORT:</b> {opp['short_venue_name']} ({opp['short_apr']:+.2f}% APR)\n"
            f"⏱ <b>Taker Fee Breakeven:</b> {be} ({opp['round_trip_fee_pct']}% RT)\n"
            f"💵 <b>Est. 30d Net ($10k/leg):</b> ${opp['net_period_usd']:+,.2f}\n"
            f"⚠️ <b>Volatility Tier:</b> {opp['volatility_profile']}\n\n"
            f"🔎 Full Simulator &amp; Liq Calc: {coin_url}"
        )

    return (
        f"🚨 <b>HIGH FUNDING SPREAD · {opp['symbol']}-PERP (+{opp['spread_apr']:.1f}% APR)</b>\n\n"
        f"🟢 Long {opp['long_venue_name']} / 🔴 Short {opp['short_venue_name']}\n"
        f"⏱ Fee Breakeven: {be}\n\n"
        f"📊 Simulate this trade free: {coin_url}\n"
        f"🔓 Want ALL 15%+ spreads in real time? Upgrade to Pro: {pro_url}"
    )


def _normalize_chat_id(raw: str) -> str:
    """Clean accidental '#' prefix, whitespace, or full Telegram Web URL from chat IDs."""
    val = (raw or "").strip()
    if "#" in val:
        val = val.split("#", 1)[1].strip()
    return val


def _post_json(url: str, payload: dict) -> int:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json", "User-Agent": "PerpEdgeBot/1.0"},
        method="POST",
    )
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=8, context=ctx) as resp:
            return resp.status
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")[:220]
        raise RuntimeError(f"HTTP {exc.code}: {body}") from exc


def _discover_vip_chat_id(bot_token: str, exclude_chat_id: str) -> str:
    """Fallback: inspect recent Telegram bot updates (channel_post / my_chat_member) to find VIP channel ID."""
    try:
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{bot_token}/getUpdates?limit=30",
            headers={"User-Agent": "PerpEdgeBot/1.0"},
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=8, context=ssl.create_default_context()) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        candidates = []
        for upd in data.get("result", []):
            for key in ("channel_post", "edited_channel_post", "my_chat_member"):
                obj = upd.get(key)
                if not isinstance(obj, dict):
                    continue
                chat = obj.get("chat", {})
                cid = str(chat.get("id", ""))
                title = str(chat.get("title", ""))
                if cid.startswith("-100") and cid != exclude_chat_id:
                    candidates.append((cid, title))
        for cid, title in reversed(candidates):
            if any(w in title.upper() for w in ("VIP", "PRO")):
                return cid
        if candidates:
            return candidates[-1][0]
    except Exception:
        pass
    return ""


def dispatch_alerts(snapshot: Dict[str, Any], dry_run: bool = False, db_path: Path = STATE_DB) -> Dict[str, Any]:
    """Evaluate snapshot against alert thresholds and send (or preview) Telegram/Discord alerts."""
    with open(BASE_DIR / "config" / "site.json", "r", encoding="utf-8") as f:
        site_cfg = json.load(f)

    thresholds = site_cfg["alert_thresholds"]
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    free_chat = _normalize_chat_id(os.environ.get("TELEGRAM_FREE_CHAT_ID", ""))
    pro_chat = _normalize_chat_id(os.environ.get("TELEGRAM_PRO_CHAT_ID", ""))
    discord_url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()

    conn = _init_db(db_path)
    sent_log: List[Dict[str, Any]] = []
    skipped = 0
    errors: List[str] = []
    max_per_channel = 3
    sent_counts = {"pro": 0, "free": 0}

    for opp in snapshot.get("opportunities", []):
        spread = opp["spread_apr"]
        sym = opp["symbol"]

        # Pro tier alerts (>= 15% APR default, capped to Top 3 per run to stay clean)
        if spread >= thresholds["pro_channel_min_apr"] and sent_counts["pro"] < max_per_channel:
            if _should_send(conn, "pro", sym, spread):
                msg = format_telegram_alert(opp, "pro", site_cfg)
                delivered = False
                if not dry_run and bot_token and pro_chat:
                    try:
                        _post_json(
                            f"https://api.telegram.org/bot{bot_token}/sendMessage",
                            {"chat_id": pro_chat, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": True},
                        )
                        delivered = True
                    except Exception as exc:
                        err_str = str(exc)
                        if "chat not found" in err_str.lower():
                            discovered = _discover_vip_chat_id(bot_token, free_chat)
                            if discovered and discovered != pro_chat:
                                print(f"      [Auto-discovered VIP channel chat_id: {discovered} — update TELEGRAM_PRO_CHAT_ID secret!]")
                                pro_chat = discovered
                                try:
                                    _post_json(
                                        f"https://api.telegram.org/bot{bot_token}/sendMessage",
                                        {"chat_id": pro_chat, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": True},
                                    )
                                    delivered = True
                                except Exception as exc2:
                                    errors.append(f"pro:{sym}:{str(exc2)[:240]}")
                                    delivered = False
                            else:
                                errors.append(f"pro:{sym}:{err_str[:240]}")
                                delivered = False
                        else:
                            errors.append(f"pro:{sym}:{err_str[:240]}")
                            delivered = False
                if not dry_run and discord_url:
                    try:
                        clean_text = msg.replace("<b>", "**").replace("</b>", "**").replace("&amp;", "&")
                        _post_json(discord_url, {"content": clean_text})
                        delivered = True
                    except Exception as exc:
                        errors.append(f"discord:{sym}:{str(exc)[:100]}")
                if dry_run or delivered:
                    _record_sent(conn, "pro", sym, spread)
                    sent_counts["pro"] += 1
                    sent_log.append({"tier": "pro", "symbol": sym, "spread_apr": spread, "delivered": delivered, "preview": msg})
            else:
                skipped += 1

        # Free public teaser alerts (>= 25% APR default, capped to Top 3 per run)
        if spread >= thresholds["free_channel_min_apr"] and sent_counts["free"] < max_per_channel:
            if _should_send(conn, "free", sym, spread):
                msg = format_telegram_alert(opp, "free", site_cfg)
                delivered = False
                if not dry_run and bot_token and free_chat:
                    try:
                        _post_json(
                            f"https://api.telegram.org/bot{bot_token}/sendMessage",
                            {"chat_id": free_chat, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": True},
                        )
                        delivered = True
                    except Exception as exc:
                        errors.append(f"free:{sym}:{str(exc)[:240]}")
                        delivered = False
                if dry_run or delivered:
                    _record_sent(conn, "free", sym, spread)
                    sent_counts["free"] += 1
                    sent_log.append({"tier": "free", "symbol": sym, "spread_apr": spread, "delivered": delivered, "preview": msg})
            else:
                skipped += 1

    conn.close()
    if errors:
        print("      [Telegram/Discord delivery warnings]:", " | ".join(errors[:4]))
    return {"alerts_triggered": len(sent_log), "dedup_skipped": skipped, "errors": errors, "alerts": sent_log}
