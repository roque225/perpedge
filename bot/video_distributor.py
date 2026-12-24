"""Automated Daily Video Distributor for PerpEdge (Make.com Webhook + Direct Telegram Delivery).

Zero-dependency Python stdlib multipart/form-data uploader with SQLite 20-hour cooldown:
1. Sends daily_short.mp4 + SEO title/description/captions straight to a Make.com Custom Webhook
   (for 100% hands-free daily publishing to YouTube Shorts, Instagram Reels & TikTok Drafts).
2. Sends daily_short.mp4 + copy-paste caption directly to the owner's Telegram via Bot API
   sendVideo (for instant 30-second mobile posting with trending audio).
"""

import json
import os
import secrets
import sqlite3
import ssl
import urllib.error
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, Any, Tuple

from engine.market_data import BASE_DIR
from bot.video_factory import select_video_mode, _fmt_px

STATE_DB = BASE_DIR / "data" / "state.db"


def _normalize_chat_id(raw: str) -> str:
    val = (raw or "").strip()
    if "#" in val:
        val = val.split("#", 1)[1].strip()
    return val


def build_multipart_form(
    fields: Dict[str, str],
    file_field: str,
    filename: str,
    file_bytes: bytes,
    content_type: str = "video/mp4",
) -> Tuple[bytes, str]:
    """Encode a clean RFC 7578 multipart/form-data payload using pure Python stdlib."""
    boundary = f"----PerpEdgeBoundary{secrets.token_hex(12)}"
    crlf = b"\r\n"
    chunks = []

    for name, val in fields.items():
        chunks.append(f"--{boundary}".encode("utf-8"))
        chunks.append(f'Content-Disposition: form-data; name="{name}"'.encode("utf-8"))
        chunks.append(b"")
        chunks.append(str(val).encode("utf-8"))

    chunks.append(f"--{boundary}".encode("utf-8"))
    chunks.append(
        f'Content-Disposition: form-data; name="{file_field}"; filename="{filename}"'.encode("utf-8")
    )
    chunks.append(f"Content-Type: {content_type}".encode("utf-8"))
    chunks.append(b"")
    chunks.append(file_bytes)
    chunks.append(f"--{boundary}--".encode("utf-8"))
    chunks.append(b"")

    body = crlf.join(chunks)
    header = f"multipart/form-data; boundary={boundary}"
    return body, header


def build_video_metadata(snapshot: Dict[str, Any], site_cfg: Dict[str, Any], mode: str = "") -> Dict[str, str]:
    """Construct platform-ready YouTube Shorts, Instagram Reels, and TikTok metadata (1x/day alternating modes)."""
    domain = site_cfg["domain"].rstrip("/")
    tg = site_cfg.get("telegram_channel", "https://t.me/PerpEdgeLive")
    date_str = snapshot["generated_at_utc"][:10]
    active_mode = mode or select_video_mode(snapshot)
    setups = snapshot.get("squeeze_setups") or []

    if active_mode == "squeeze" and setups:
        s = setups[0]
        is_bull = s["direction"] == "SHORT_SQUEEZE"
        crowded = s["neg_venues"] if is_bull else s["pos_venues"]
        total_v = max(1, s["total_venues"])
        if is_bull:
            title = f"Why {crowded}/{total_v} Exchanges Are Crowded Short on ${s['symbol']} (4H Map)"
        else:
            title = f"Overheated Longs on ${s['symbol']} ({s['mean_apr']:+.0f}% APR): 4H Flush Levels"
        if len(title) > 95:
            title = title[:92] + "..."

        inv_sign = "-" if is_bull else "+"
        tgt_sign = "+" if is_bull else "-"
        description = (
            f"Live 4H Quant Squeeze & Structure Map on ${s['symbol']}-PERP ({date_str}).\n\n"
            f"Setup: {s['bias_label']} (Score {s['score']}/100)\n"
            f"Funding Crowding: {s['crowding_text']}\n"
            f"4H Context: Mark {_fmt_px(s['ref_price'])} | RSI {s['rsi_4h']} | ATR {s['atr_pct']}%\n"
            f"Invalidation Ref: {_fmt_px(s['invalidation'])} ({inv_sign}{s['risk_pct']}%) | Targets: 1.5R ({tgt_sign}{s['t1_pct']}%) / 2.5R ({tgt_sign}{s['t2_pct']}%)\n\n"
            f"Free Position Size & Liquidation Calc: {domain}/position-size-calculator/{s['slug']}/\n"
            f"Free Live Telegram Alerts: {tg}\n\n"
            f"Quantitative market analytics only — not financial advice.\n"
            f"#shorts #crypto #cryptotrading #perpetualfutures #shortsqueeze #trading #defi"
        )
        tiktok_caption = (
            f"{crowded}/{total_v} exchanges are crowded {'short' if is_bull else 'long'} on ${s['symbol']} right now "
            f"(Avg {s['mean_apr']:+.0f}% APR, 4H RSI {s['rsi_4h']}). "
            f"Free 4H squeeze radar & Half-Kelly size calc in bio ({tg.replace('https://', '')}). "
            f"#crypto #cryptotrading #shortsqueeze #perps #tradingtips"
        )
        ig_caption = (
            f"Today's 4H Quant Squeeze Radar ({date_str}):\n"
            f"${s['symbol']}-PERP — {s['bias_label']} (Score {s['score']}/100).\n"
            f"Funding: {s['crowding_text']} | 4H RSI: {s['rsi_4h']} | ATR: {s['atr_pct']}%.\n\n"
            f"Always size with Half-Kelly & cap risk <= 1.5%.\n"
            f"Free calculators & live Telegram alerts in bio! (Quantitative data only — NFA)\n"
            f"#cryptotrading #perps #shortsqueeze #quanttrading #crypto #defi"
        )
        tg_caption = (
            f"🎬 <b>Daily 4H Squeeze Short Ready ({date_str})</b>\n\n"
            f"<b>YouTube Title:</b>\n<code>{title}</code>\n\n"
            f"<b>TikTok / Reels Caption (copy-paste):</b>\n<code>{tiktok_caption}</code>"
        )[:1020]
        return {
            "date": date_str,
            "mode": "squeeze",
            "symbol": s["symbol"],
            "spread_apr": f"{abs(s['mean_apr']):.1f}",
            "title": title,
            "description": description,
            "tiktok_caption": tiktok_caption,
            "ig_caption": ig_caption,
            "tags": "crypto,cryptotrading,perpetualfutures,shortsqueeze,fundingrate,quanttrading,altcoins",
            "website_url": f"{domain}/position-size-calculator/{s['slug']}/",
            "telegram_url": tg,
            "telegram_caption": tg_caption,
        }

    opps = snapshot.get("opportunities", [])
    top = opps[0]
    neg_best = sorted(opps, key=lambda o: o["long_apr"])[0]
    be = top.get("breakeven_hours") or 24.0

    try:
        dt = datetime.strptime(snapshot["generated_at_utc"][:19], "%Y-%m-%dT%H:%M:%S")
    except Exception:
        dt = datetime.now(timezone.utc)
    slot = dt.timetuple().tm_yday % 3

    if slot == 1 and neg_best["long_apr"] < 0:
        title = f"Exchanges Are Paying {abs(neg_best['long_apr']):.0f}% APR to Long ${neg_best['symbol']} Today"
    elif slot == 2:
        title = f"How Quant Desks Capture +{top['spread_apr']:.0f}% APR Spreads on ${top['symbol']}"
    else:
        title = f"+{top['spread_apr']:.0f}% APR Perpetual Carry Spread on ${top['symbol']} (Fee Math)"
    if len(title) > 95:
        title = title[:92] + "..."

    description = (
        f"Live cross-exchange perpetual funding arbitrage across Hyperliquid, OKX, Kraken, Gate.io, Bitget, KuCoin & dYdX ({date_str}).\n\n"
        f"Top Spread Today: ${top['symbol']} (+{top['spread_apr']:.1f}% APR | Long {top['long_venue_name']} / Short {top['short_venue_name']} | {be:.0f}h fee break-even)\n\n"
        f"Free Live Screener & Calculators: {domain}/\n"
        f"Free Live Telegram Alerts: {tg}\n\n"
        f"Informational analytics only — not financial advice.\n"
        f"#shorts #crypto #cryptotrading #perpetualfutures #defi #hyperliquid #fundingrate"
    )

    tiktok_caption = (
        f"${top['symbol']} perp funding spread just hit +{top['spread_apr']:.1f}% APR "
        f"({top['long_venue_name'].split()[0]} vs {top['short_venue_name'].split()[0]}). "
        f"Always check the {be:.0f}h fee break-even! Free live tracker & alerts in bio ({tg.replace('https://', '')}). "
        f"#crypto #cryptotrading #defi #hyperliquid #tradingtips"
    )

    ig_caption = (
        f"Today's #1 Delta-Neutral Perp Funding Spread ({date_str}):\n"
        f"${top['symbol']} at +{top['spread_apr']:.1f}% APR (Long {top['long_venue_name'].split()[0]} / Short {top['short_venue_name'].split()[0]}).\n\n"
        f"Fee break-even: {be:.0f}h · Keep leverage <= 2x-3x.\n"
        f"Free live screener & Telegram alerts in bio! (Not financial advice)\n"
        f"#cryptotrading #perps #defi #quanttrading #crypto #fintech"
    )

    tg_caption = (
        f"🎬 <b>Daily Short Ready ({date_str})</b>\n\n"
        f"<b>YouTube Title:</b>\n<code>{title}</code>\n\n"
        f"<b>TikTok / Reels Caption (copy-paste):</b>\n<code>{tiktok_caption}</code>"
    )[:1020]

    return {
        "date": date_str,
        "mode": "funding_arb",
        "symbol": top["symbol"],
        "spread_apr": f"{top['spread_apr']:.1f}",
        "title": title,
        "description": description,
        "tiktok_caption": tiktok_caption,
        "ig_caption": ig_caption,
        "tags": "crypto,cryptotrading,perpetualfutures,defi,hyperliquid,fundingrate,altcoins",
        "website_url": f"{domain}/",
        "telegram_url": tg,
        "telegram_caption": tg_caption,
    }


def _init_video_db(db_path: Path = STATE_DB) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS sent_videos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            channel TEXT NOT NULL,
            top_symbol TEXT NOT NULL,
            sent_at_utc TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def _can_send_channel(conn: sqlite3.Connection, channel: str, min_hours: int = 22) -> bool:
    cur = conn.execute(
        "SELECT sent_at_utc FROM sent_videos WHERE channel = ? ORDER BY id DESC LIMIT 1",
        (channel,),
    )
    row = cur.fetchone()
    if not row:
        return True
    last_dt = datetime.fromisoformat(row[0].replace("Z", "+00:00"))
    return (datetime.now(timezone.utc) - last_dt) >= timedelta(hours=min_hours)


def _record_sent(conn: sqlite3.Connection, channel: str, symbol: str) -> None:
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    conn.execute(
        "INSERT INTO sent_videos (channel, top_symbol, sent_at_utc) VALUES (?, ?, ?)",
        (channel, symbol, now_iso),
    )
    conn.commit()


def _post_multipart(url: str, body: bytes, content_type_header: str, timeout: int = 45) -> int:
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": content_type_header,
            "Content-Length": str(len(body)),
            "User-Agent": "PerpEdgeVideoDistributor/1.0",
        },
        method="POST",
    )
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            return resp.status
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="ignore")[:220]
        raise RuntimeError(f"HTTP {exc.code}: {err_body}") from exc


def _post_json(url: str, payload: Dict[str, Any], timeout: int = 30) -> int:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Content-Length": str(len(body)),
            "User-Agent": "PerpEdgeVideoDistributor/1.0",
        },
        method="POST",
    )
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            return resp.status
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="ignore")[:220]
        raise RuntimeError(f"HTTP {exc.code}: {err_body}") from exc


def distribute_daily_video(
    snapshot: Dict[str, Any],
    video_path: Path,
    video_url: str = "",
    dry_run: bool = False,
    min_hours: int = 22,
    db_path: Path = STATE_DB,
) -> Dict[str, Any]:
    """Push rendered daily_short.mp4 to Make.com Webhook (clean JSON + public video_url) and/or Telegram (1x/day)."""
    if not video_path.exists():
        return {"make_status": "no_video", "telegram_status": "no_video"}

    with open(BASE_DIR / "config" / "site.json", "r", encoding="utf-8") as f:
        site_cfg = json.load(f)

    meta = build_video_metadata(snapshot, site_cfg)
    video_bytes = video_path.read_bytes()
    filename = video_path.name if video_path.name.endswith(".mp4") else f"perpedge_short_{meta['date']}.mp4"

    make_url = os.environ.get("MAKE_VIDEO_WEBHOOK_URL", "").strip()
    tg_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    tg_video_chat = _normalize_chat_id(os.environ.get("TELEGRAM_VIDEO_CHAT_ID", ""))

    conn = _init_video_db(db_path)
    result = {"make_status": "not_configured", "telegram_status": "not_configured"}

    # 1) Make.com Webhook (prefers clean JSON + public CDN video_url to avoid Make binary corruption)
    if dry_run or make_url:
        if _can_send_channel(conn, "make", min_hours=min_hours):
            if dry_run:
                _record_sent(conn, "make", meta["symbol"])
                result["make_status"] = "dry_run"
            else:
                try:
                    make_fields = {
                        "title": meta["title"],
                        "description": meta["description"],
                        "tiktok_caption": meta["tiktok_caption"],
                        "ig_caption": meta["ig_caption"],
                        "tags": meta["tags"],
                        "date": meta["date"],
                        "symbol": meta["symbol"],
                        "spread_apr": meta["spread_apr"],
                        "website_url": meta["website_url"],
                        "telegram_url": meta["telegram_url"],
                        "filename": filename,
                        "video_url": video_url,
                    }
                    if video_url:
                        _post_json(make_url, make_fields)
                    else:
                        body, ctype = build_multipart_form(make_fields, "video", filename, video_bytes)
                        _post_multipart(make_url, body, ctype)
                    _record_sent(conn, "make", meta["symbol"])
                    result["make_status"] = "sent_json_url" if video_url else "sent_multipart"
                except Exception as exc:
                    result["make_status"] = f"error: {str(exc)[:180]}"
        else:
            result["make_status"] = "cooldown_skipped"

    # 2) Direct Telegram sendVideo (Telegram Bot API supports native multipart MP4 binary)
    if dry_run or (tg_token and tg_video_chat):
        if _can_send_channel(conn, "telegram_video", min_hours=min_hours):
            if dry_run:
                _record_sent(conn, "telegram_video", meta["symbol"])
                result["telegram_status"] = "dry_run"
            else:
                try:
                    tg_fields = {
                        "chat_id": tg_video_chat,
                        "caption": meta["telegram_caption"],
                        "parse_mode": "HTML",
                        "supports_streaming": "true",
                        "width": "1080",
                        "height": "1920",
                    }
                    body, ctype = build_multipart_form(tg_fields, "video", filename, video_bytes)
                    _post_multipart(f"https://api.telegram.org/bot{tg_token}/sendVideo", body, ctype)
                    _record_sent(conn, "telegram_video", meta["symbol"])
                    result["telegram_status"] = "sent"
                except Exception as exc:
                    result["telegram_status"] = f"error: {str(exc)[:180]}"
        else:
            result["telegram_status"] = "cooldown_skipped"

    conn.close()
    return result


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description="Distribute rendered PerpEdge MP4 Short")
    p.add_argument("--video", required=True, help="Path to rendered MP4 file")
    p.add_argument("--video-url", default="", help="Public direct HTTPS URL to the MP4 file")
    p.add_argument("--force", action="store_true", help="Bypass 22h (1x/day) cooldown")
    p.add_argument("--dry-run", action="store_true", help="Do not send network requests")
    args = p.parse_args()

    with open(BASE_DIR / "data" / "market_snapshot.json", "r", encoding="utf-8") as f:
        snap = json.load(f)
    res = distribute_daily_video(
        snapshot=snap,
        video_path=Path(args.video),
        video_url=args.video_url.strip(),
        dry_run=args.dry_run,
        min_hours=(0 if args.force else 22),
    )
    print(f"Video distribution result -> Make.com: {res['make_status']} | Telegram Video: {res['telegram_status']}")
