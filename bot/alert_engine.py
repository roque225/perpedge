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
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS active_watches (
            symbol TEXT PRIMARY KEY,
            entry_spread_apr REAL NOT NULL,
            long_venue TEXT NOT NULL,
            long_venue_name TEXT NOT NULL,
            short_venue TEXT NOT NULL,
            short_venue_name TEXT NOT NULL,
            opened_at_utc TEXT NOT NULL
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


def _upsert_watch(conn: sqlite3.Connection, opp: Dict[str, Any]) -> None:
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    conn.execute(
        """
        INSERT INTO active_watches (symbol, entry_spread_apr, long_venue, long_venue_name, short_venue, short_venue_name, opened_at_utc)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(symbol) DO UPDATE SET
            entry_spread_apr = excluded.entry_spread_apr,
            long_venue = excluded.long_venue,
            long_venue_name = excluded.long_venue_name,
            short_venue = excluded.short_venue,
            short_venue_name = excluded.short_venue_name,
            opened_at_utc = excluded.opened_at_utc
        """,
        (
            opp["symbol"],
            opp["spread_apr"],
            opp["long_venue"],
            opp["long_venue_name"],
            opp["short_venue"],
            opp["short_venue_name"],
            now_iso,
        ),
    )
    conn.commit()


def _fmt_px(px: float) -> str:
    if not px or px <= 0:
        return "N/A"
    if px < 0.0001:
        return f"${px:.8f}"
    if px < 0.001:
        return f"${px:.7f}"
    if px < 1.0:
        return f"${px:.4f}"
    return f"${px:,.2f}"


def _risk_guard_label(vol_profile: str) -> str:
    vp = (vol_profile or "").lower()
    if "extreme" in vp or "very high" in vp:
        return "2x max (~45% liq buffer)"
    if "high" in vp:
        return "2x–3x max (~32%–45% buffer)"
    return "3x max (~28%–33% buffer)"


def format_exit_watch_alert(
    symbol: str,
    slug: str,
    entry_spread: float,
    current_spread: float,
    long_venue_name: str,
    short_venue_name: str,
    site_cfg: Dict[str, Any],
) -> str:
    domain = site_cfg["domain"].rstrip("/")
    coin_url = f"{domain}/funding-rate/{slug}/"
    status_lbl = "INVERTED (Negative)" if current_spread <= 0 else "COMPRESSED (&lt; +10% APR)"
    return (
        f"🔔 <b>PERPEDGE VIP EXIT WATCH · {symbol}-PERP</b>\n\n"
        f"📉 <b>Status:</b> Spread {status_lbl}\n"
        f"🔁 <b>Tracked Pair:</b> Long {long_venue_name} / Short {short_venue_name}\n"
        f"📊 <b>Spread Change:</b> +{entry_spread:.1f}% APR → <b>{current_spread:+.1f}% APR</b>\n"
        f"🚪 <b>Exit Analytics:</b> Carry edge dropped below +10% APR threshold — review closing both legs simultaneously to lock accumulated funding.\n\n"
        f"🔎 Live Rates: {coin_url}"
    )


def format_telegram_alert(opp: Dict[str, Any], tier: str, site_cfg: Dict[str, Any]) -> str:
    domain = site_cfg["domain"].rstrip("/")
    coin_url = f"{domain}/funding-rate/{opp['slug']}/"
    pro_url = f"{domain}/pro/"
    be = f"{opp['breakeven_hours']}h" if opp.get("breakeven_hours") is not None else "N/A"
    long_px = float(opp.get("long_mark_price") or opp.get("mark_price") or 0.0)
    short_px = float(opp.get("short_mark_price") or opp.get("mark_price") or 0.0)
    basis_pct = float(opp.get("entry_basis_pct") or 0.0)
    basis_note = "Favorable entry edge" if basis_pct >= 0 else "Entry slippage cost — use limits"
    risk_guard = _risk_guard_label(opp.get("volatility_profile", "High"))

    net_val = float(opp.get("net_period_usd") or 0.0)
    net_str = f"{'+' if net_val >= 0 else '-'}${abs(net_val):,.0f}"

    if tier == "pro":
        return (
            f"⚡ <b>PERPEDGE PRO ALERT · {opp['symbol']}-PERP</b>\n\n"
            f"📈 <b>Delta-Neutral Spread:</b> +{opp['spread_apr']:.2f}% APR\n"
            f"🟢 <b>LONG Entry Ref:</b> {opp['long_venue_name']} @ {_fmt_px(long_px)} ({opp['long_apr']:+.2f}% APR)\n"
            f"🔴 <b>SHORT Entry Ref:</b> {opp['short_venue_name']} @ {_fmt_px(short_px)} ({opp['short_apr']:+.2f}% APR)\n"
            f"🎯 <b>Entry Price Basis:</b> {basis_pct:+.3f}% ({basis_note})\n"
            f"⏱ <b>Min Hold (Fee BE):</b> {be} ({opp['round_trip_fee_pct']}% RT) · <b>Est. 30d Net ($10k/leg):</b> {net_str}\n"
            f"🛡 <b>Risk Guard:</b> {risk_guard} ({opp['volatility_profile']} vol)\n"
            f"🚪 <b>Exit Rule:</b> Close both legs together if spread drops &lt; +10% APR or flips negative (auto EXIT WATCH active)\n\n"
            f"🔎 Full Simulator &amp; Liq Calc: {coin_url}"
        )

    return (
        f"🚨 <b>HIGH FUNDING SPREAD · {opp['symbol']}-PERP (+{opp['spread_apr']:.1f}% APR)</b>\n\n"
        f"🟢 Long {opp['long_venue_name']} / 🔴 Short {opp['short_venue_name']} (Ref {_fmt_px(long_px)})\n"
        f"⏱ Min Hold (Fee BE): {be} · Max Lev: {risk_guard.split(' (')[0]}\n"
        f"🚪 Exit Rule: Close both legs if spread compresses &lt; +10% APR\n\n"
        f"📊 Simulate this setup free: {coin_url}\n"
        f"🔓 Want exact per-exchange Entry Basis + auto EXIT WATCH alerts? Go Pro: {pro_url}"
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
    exit_log: List[Dict[str, Any]] = []
    skipped = 0
    errors: List[str] = []
    max_per_channel = 3
    sent_counts = {"pro": 0, "free": 0}
    exit_threshold_apr = 10.0

    # 1) Check previously alerted VIP setups for spread compression / inversion (EXIT WATCH)
    markets = snapshot.get("markets", {})
    opp_by_sym = {o["symbol"]: o for o in snapshot.get("opportunities", [])}
    now_dt = datetime.now(timezone.utc)
    watch_rows = conn.execute(
        "SELECT symbol, entry_spread_apr, long_venue, long_venue_name, short_venue, short_venue_name, opened_at_utc FROM active_watches"
    ).fetchall()
    for sym, entry_spread, lv_id, lv_name, sv_id, sv_name, opened_ts in watch_rows:
        try:
            opened_dt = datetime.fromisoformat(opened_ts.replace("Z", "+00:00"))
            if (now_dt - opened_dt) > timedelta(days=7):
                conn.execute("DELETE FROM active_watches WHERE symbol = ?", (sym,))
                conn.commit()
                continue
        except Exception:
            pass

        venues_now = markets.get(sym, {}).get("venues", {})
        if lv_id in venues_now and sv_id in venues_now:
            cur_pair_spread = round(float(venues_now[sv_id]["apr"]) - float(venues_now[lv_id]["apr"]), 2)
        elif sym in opp_by_sym:
            cur_pair_spread = float(opp_by_sym[sym]["spread_apr"])
        else:
            continue

        if cur_pair_spread < exit_threshold_apr:
            slug = opp_by_sym[sym]["slug"] if sym in opp_by_sym else sym.lower()
            exit_msg = format_exit_watch_alert(
                symbol=sym,
                slug=slug,
                entry_spread=float(entry_spread),
                current_spread=cur_pair_spread,
                long_venue_name=lv_name,
                short_venue_name=sv_name,
                site_cfg=site_cfg,
            )
            exit_delivered = False
            if not dry_run and bot_token and pro_chat:
                try:
                    _post_json(
                        f"https://api.telegram.org/bot{bot_token}/sendMessage",
                        {"chat_id": pro_chat, "text": exit_msg, "parse_mode": "HTML", "disable_web_page_preview": True},
                    )
                    exit_delivered = True
                except Exception as exc:
                    errors.append(f"exit:{sym}:{str(exc)[:180]}")
            if not dry_run and discord_url:
                try:
                    clean_text = exit_msg.replace("<b>", "**").replace("</b>", "**").replace("&amp;", "&")
                    _post_json(discord_url, {"content": clean_text})
                    exit_delivered = True
                except Exception as exc:
                    errors.append(f"discord_exit:{sym}:{str(exc)[:100]}")
            if dry_run or exit_delivered:
                conn.execute("DELETE FROM active_watches WHERE symbol = ?", (sym,))
                conn.commit()
                exit_log.append({
                    "symbol": sym,
                    "entry_spread_apr": float(entry_spread),
                    "current_spread_apr": cur_pair_spread,
                    "delivered": exit_delivered,
                    "preview": exit_msg,
                })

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
                    _upsert_watch(conn, opp)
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
    return {
        "alerts_triggered": len(sent_log),
        "exit_watches_triggered": len(exit_log),
        "dedup_skipped": skipped,
        "errors": errors,
        "alerts": sent_log,
        "exit_alerts": exit_log,
    }
