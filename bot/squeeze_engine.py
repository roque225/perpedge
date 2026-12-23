"""Automated 4H Quant Squeeze & Structure Watch Engine for PerpEdge.

Combines cross-exchange perpetual funding crowding (multi-venue extreme negative or
overheated positive APR) with live 4H OHLCV market structure (ATR-14, RSI-14,
EMA-20, and 5-day swing range) from US-accessible public endpoints (OKX + Hyperliquid).

Outputs objective quantitative analytics (Reference Zone, Technical Invalidation,
1.5R / 2.5R Structural Zones) with SQLite cooldown deduplication and automatic
VIP Target / Invalidation outcome tracking. Informational analytics only — NFA.
"""

import concurrent.futures
import json
import os
import sqlite3
import ssl
import statistics
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

from engine.market_data import BASE_DIR

STATE_DB = BASE_DIR / "data" / "state.db"
USER_AGENT = "Mozilla/5.0 (compatible; PerpEdgeBot/1.0; +https://perpedge.io)"


def _http_json(url: str, method: str = "GET", payload: Optional[dict] = None, timeout: int = 8) -> Any:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _post_json(url: str, payload: dict) -> int:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
        method="POST",
    )
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=8, context=ctx) as resp:
            return resp.status
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")[:220]
        raise RuntimeError(f"HTTP {exc.code}: {body}") from exc


def _normalize_chat_id(raw: str) -> str:
    val = (raw or "").strip()
    if "#" in val:
        val = val.split("#", 1)[1].strip()
    return val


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


def fetch_4h_candles(symbol: str, limit: int = 36) -> List[Dict[str, float]]:
    """Fetch chronological 4H OHLCV candles from OKX (primary) or Hyperliquid (fallback)."""
    sym = symbol.upper()
    # 1) Try OKX public perpetual SWAP candles
    try:
        res = _http_json(f"https://www.okx.com/api/v5/market/candles?instId={sym}-USDT-SWAP&bar=4H&limit={limit}")
        rows = res.get("data", []) if isinstance(res, dict) else []
        if len(rows) >= 16:
            candles = []
            for r in reversed(rows):
                candles.append({
                    "t": int(r[0]),
                    "o": float(r[1]),
                    "h": float(r[2]),
                    "l": float(r[3]),
                    "c": float(r[4]),
                })
            return candles
    except Exception:
        pass

    # 2) Fallback to Hyperliquid candleSnapshot
    try:
        hl_coin = "kPEPE" if sym == "PEPE" else sym
        scale = 1000.0 if hl_coin == "kPEPE" else 1.0
        now_ms = int(time.time() * 1000)
        start_ms = now_ms - (limit * 4 * 3600 * 1000)
        rows = _http_json(
            "https://api.hyperliquid.xyz/info",
            method="POST",
            payload={"type": "candleSnapshot", "req": {"coin": hl_coin, "interval": "4h", "startTime": start_ms, "endTime": now_ms}},
        )
        if isinstance(rows, list) and len(rows) >= 16:
            candles = []
            for r in rows[-limit:]:
                candles.append({
                    "t": int(r["t"]),
                    "o": float(r["o"]) / scale,
                    "h": float(r["h"]) / scale,
                    "l": float(r["l"]) / scale,
                    "c": float(r["c"]) / scale,
                })
            return candles
    except Exception:
        pass

    return []


def compute_atr(candles: List[Dict[str, float]], period: int = 14) -> float:
    """Compute Wilder/SMA 14-period Average True Range from chronological OHLC candles."""
    if len(candles) < period + 1:
        return 0.0
    trs: List[float] = []
    for i in range(1, len(candles)):
        h = candles[i]["h"]
        l = candles[i]["l"]
        prev_c = candles[i - 1]["c"]
        tr = max(h - l, abs(h - prev_c), abs(l - prev_c))
        trs.append(tr)
    atr = sum(trs[:period]) / period
    for tr in trs[period:]:
        atr = ((atr * (period - 1)) + tr) / period
    return atr


def compute_rsi(closes: List[float], period: int = 14) -> float:
    """Compute Wilder 14-period Relative Strength Index (0-100)."""
    if len(closes) < period + 1:
        return 50.0
    gains: List[float] = []
    losses: List[float] = []
    for i in range(1, len(closes)):
        delta = closes[i] - closes[i - 1]
        gains.append(max(delta, 0.0))
        losses.append(max(-delta, 0.0))
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for g, l in zip(gains[period:], losses[period:]):
        avg_gain = ((avg_gain * (period - 1)) + g) / period
        avg_loss = ((avg_loss * (period - 1)) + l) / period
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    rs = avg_gain / avg_loss
    return round(100.0 - (100.0 / (1.0 + rs)), 1)


def compute_ema(closes: List[float], period: int = 20) -> float:
    if not closes:
        return 0.0
    k = 2.0 / (period + 1.0)
    ema = closes[0]
    for c in closes[1:]:
        ema = (c * k) + (ema * (1.0 - k))
    return ema


def evaluate_squeeze_setup(
    symbol: str,
    slug: str,
    market_entry: Dict[str, Any],
    candles: List[Dict[str, float]],
) -> Optional[Dict[str, Any]]:
    """Score a coin for high-conviction Short Squeeze or Long Flush confluence."""
    venues = market_entry.get("venues", {})
    if len(venues) < 2 or len(candles) < 16:
        return None

    aprs = [float(v["apr"]) for v in venues.values()]
    mean_apr = round(sum(aprs) / len(aprs), 2)
    median_apr = round(statistics.median(aprs), 2)
    min_apr = round(min(aprs), 2)
    max_apr = round(max(aprs), 2)
    neg_venues = sum(1 for a in aprs if a <= -8.0)
    pos_venues = sum(1 for a in aprs if a >= 20.0)

    closes = [c["c"] for c in candles]
    ref_price = closes[-1]
    if ref_price <= 0:
        return None

    atr = compute_atr(candles, period=14)
    if atr <= 0:
        return None
    atr_pct = round((atr / ref_price) * 100.0, 2)
    rsi = compute_rsi(closes, period=14)
    ema20 = compute_ema(closes, period=20)

    lookback = candles[-20:] if len(candles) >= 20 else candles
    swing_low = min(c["l"] for c in lookback)
    swing_high = max(c["h"] for c in lookback)
    span = max(swing_high - swing_low, ref_price * 0.005)
    range_pos_pct = round(max(0.0, min(100.0, ((ref_price - swing_low) / span) * 100.0)), 1)
    latest_bullish = candles[-1]["c"] > candles[-1]["o"]

    # Check SHORT SQUEEZE (Contrarian Bullish) vs LONG FLUSH (Contrarian Bearish)
    is_short_squeeze = (
        mean_apr <= -8.0
        or (median_apr <= -4.0 and neg_venues >= 2)
        or (min_apr <= -25.0 and rsi <= 45.0)
    )
    is_long_flush = (
        mean_apr >= 20.0
        or (median_apr >= 16.0 and pos_venues >= 2)
        or (max_apr >= 45.0 and rsi >= 58.0)
    )

    candidates: List[Tuple[int, str]] = []

    if is_short_squeeze:
        crowd_strength = max(abs(min(0.0, mean_apr)), abs(min(0.0, min_apr)) * 0.55)
        score = min(45, int(crowd_strength * 1.15))
        if neg_venues >= 3:
            score += 20
        elif neg_venues >= 2:
            score += 14
        elif neg_venues == 1:
            score += 6
        if rsi <= 35.0:
            score += 20
        elif rsi <= 45.0:
            score += 12
        elif rsi <= 55.0:
            score += 5
        if range_pos_pct <= 35.0:
            score += 15
        elif range_pos_pct <= 55.0:
            score += 8
        if latest_bullish:
            score += 5
        candidates.append((min(99, score), "SHORT_SQUEEZE"))

    if is_long_flush:
        crowd_strength = max(max(0.0, mean_apr), max(0.0, max_apr) * 0.55)
        score = min(45, int(crowd_strength * 0.95))
        if pos_venues >= 3:
            score += 20
        elif pos_venues >= 2:
            score += 14
        elif pos_venues == 1:
            score += 6
        if rsi >= 68.0:
            score += 20
        elif rsi >= 58.0:
            score += 12
        elif rsi >= 50.0:
            score += 5
        if range_pos_pct >= 65.0:
            score += 15
        elif range_pos_pct >= 45.0:
            score += 8
        if not latest_bullish:
            score += 5
        candidates.append((min(99, score), "LONG_FLUSH"))

    if not candidates:
        return None

    candidates.sort(key=lambda x: x[0], reverse=True)
    best_score, direction = candidates[0]
    if best_score < 55:
        return None

    # Compute objective ATR + structure levels with disciplined risk bounds (1.2% to 10.0%)
    min_risk = max(ref_price * 0.012, atr * 1.0)
    max_risk = ref_price * 0.10

    if direction == "SHORT_SQUEEZE":
        raw_inv = min(ref_price - (1.5 * atr), swing_low - (0.2 * atr))
        risk_dist = max(min_risk, min(max_risk, ref_price - raw_inv))
        invalidation = ref_price - risk_dist
        entry_low = ref_price - (0.35 * atr)
        entry_high = ref_price + (0.20 * atr)
        target_1 = ref_price + (1.5 * risk_dist)
        target_2 = ref_price + (2.5 * risk_dist)
        bias_label = "Short Squeeze Watch (Contrarian Bullish)"
        crowding_text = f"Avg {mean_apr:+.1f}% APR ({neg_venues}/{len(aprs)} venues negative · min {min_apr:+.1f}%)"
    else:
        raw_inv = max(ref_price + (1.5 * atr), swing_high + (0.2 * atr))
        risk_dist = max(min_risk, min(max_risk, raw_inv - ref_price))
        invalidation = ref_price + risk_dist
        entry_low = ref_price - (0.20 * atr)
        entry_high = ref_price + (0.35 * atr)
        target_1 = ref_price - (1.5 * risk_dist)
        target_2 = ref_price - (2.5 * risk_dist)
        bias_label = "Long Flush Watch (Contrarian Bearish)"
        crowding_text = f"Avg {mean_apr:+.1f}% APR ({pos_venues}/{len(aprs)} venues elevated · max {max_apr:+.1f}%)"

    risk_pct = round((risk_dist / ref_price) * 100.0, 2)
    t1_pct = round(risk_pct * 1.5, 2)
    t2_pct = round(risk_pct * 2.5, 2)

    return {
        "symbol": symbol,
        "slug": slug,
        "direction": direction,
        "bias_label": bias_label,
        "score": best_score,
        "mean_apr": mean_apr,
        "median_apr": median_apr,
        "min_apr": min_apr,
        "max_apr": max_apr,
        "neg_venues": neg_venues,
        "pos_venues": pos_venues,
        "total_venues": len(aprs),
        "crowding_text": crowding_text,
        "ref_price": ref_price,
        "entry_low": entry_low,
        "entry_high": entry_high,
        "invalidation": invalidation,
        "target_1": target_1,
        "target_2": target_2,
        "risk_pct": risk_pct,
        "t1_pct": t1_pct,
        "t2_pct": t2_pct,
        "rsi_4h": rsi,
        "atr_pct": atr_pct,
        "ema20": ema20,
        "range_pos_pct": range_pos_pct,
    }


def _init_squeeze_db(db_path: Path = STATE_DB) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS sent_squeezes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            channel TEXT NOT NULL,
            symbol TEXT NOT NULL,
            direction TEXT NOT NULL,
            score INTEGER NOT NULL,
            sent_at_utc TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS squeeze_watches (
            symbol TEXT PRIMARY KEY,
            slug TEXT NOT NULL,
            direction TEXT NOT NULL,
            ref_price REAL NOT NULL,
            invalidation REAL NOT NULL,
            target_1 REAL NOT NULL,
            target_2 REAL NOT NULL,
            hit_t1 INTEGER NOT NULL DEFAULT 0,
            opened_at_utc TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def _can_send_squeeze(conn: sqlite3.Connection, channel: str, symbol: str, cooldown_hours: int = 12) -> bool:
    if channel == "free":
        # Global 12h cap on free channel so teaser stays rare & high-signal
        cur = conn.execute("SELECT sent_at_utc FROM sent_squeezes WHERE channel = 'free' ORDER BY id DESC LIMIT 1")
    else:
        cur = conn.execute(
            "SELECT sent_at_utc FROM sent_squeezes WHERE channel = ? AND symbol = ? ORDER BY id DESC LIMIT 1",
            (channel, symbol),
        )
    row = cur.fetchone()
    if not row:
        return True
    last_dt = datetime.fromisoformat(row[0].replace("Z", "+00:00"))
    return (datetime.now(timezone.utc) - last_dt) >= timedelta(hours=cooldown_hours)


def format_squeeze_alert(setup: Dict[str, Any], tier: str, site_cfg: Dict[str, Any]) -> str:
    domain = site_cfg["domain"].rstrip("/")
    pos_url = f"{domain}/position-size-calculator/{setup['slug']}/"
    pro_url = f"{domain}/pro/"
    is_bull = setup["direction"] == "SHORT_SQUEEZE"
    emoji = "🟢" if is_bull else "🔴"
    inv_sign = "-" if is_bull else "+"
    tgt_sign = "+" if is_bull else "-"

    if tier == "pro":
        return (
            f"🎯 <b>PERPEDGE VIP QUANT WATCH · {setup['symbol']}-PERP (4H)</b>\n\n"
            f"{emoji} <b>Bias:</b> {setup['bias_label']} · <b>Score {setup['score']}/100</b>\n"
            f"🔥 <b>Funding Crowding:</b> {setup['crowding_text']}\n"
            f"📐 <b>4H Structure:</b> RSI {setup['rsi_4h']} · ATR {setup['atr_pct']}% · 5d Range {setup['range_pos_pct']}%\n\n"
            f"📍 <b>Ref Zone:</b> {_fmt_px(setup['entry_low'])} – {_fmt_px(setup['entry_high'])} (Mark {_fmt_px(setup['ref_price'])})\n"
            f"🛑 <b>Invalidation Ref:</b> {_fmt_px(setup['invalidation'])} ({inv_sign}{setup['risk_pct']}%)\n"
            f"🎯 <b>Target 1 (1.5R):</b> {_fmt_px(setup['target_1'])} ({tgt_sign}{setup['t1_pct']}%)\n"
            f"🎯 <b>Target 2 (2.5R):</b> {_fmt_px(setup['target_2'])} ({tgt_sign}{setup['t2_pct']}%)\n\n"
            f"🧮 Size &amp; Kelly Calc: {pos_url}\n"
            f"<i>Quantitative derivatives analytics · Informational only, not financial advice.</i>"
        )

    return (
        f"🎯 <b>QUANT SQUEEZE RADAR · {setup['symbol']}-PERP (4H)</b>\n\n"
        f"{emoji} <b>Structure:</b> {setup['bias_label']} (Score {setup['score']}/100)\n"
        f"🔥 <b>Funding Crowding:</b> {setup['crowding_text']}\n"
        f"📐 <b>4H Context:</b> Mark {_fmt_px(setup['ref_price'])} · RSI {setup['rsi_4h']} · ATR {setup['atr_pct']}%\n\n"
        f"🧮 Free Position Size &amp; Liq Calc: {pos_url}\n"
        f"🔓 Unlock exact Ref Zone, Invalidation, 1.5R/2.5R Targets &amp; auto outcome tracking in VIP: {pro_url}\n"
        f"<i>Informational analytics only · NFA</i>"
    )


def format_squeeze_outcome(
    symbol: str,
    slug: str,
    direction: str,
    outcome_kind: str,
    ref_price: float,
    hit_price: float,
    site_cfg: Dict[str, Any],
) -> str:
    domain = site_cfg["domain"].rstrip("/")
    coin_url = f"{domain}/funding-rate/{slug}/"
    move_pct = ((hit_price - ref_price) / ref_price) * 100.0
    if direction == "LONG_FLUSH":
        move_pct = -move_pct

    if outcome_kind == "T2":
        hdr = f"🏆 <b>VIP QUANT WATCH · TARGET 2 (2.5R) REACHED · {symbol}-PERP</b>"
        note = "Full 2.5R structural objective reached. Watch closed."
    elif outcome_kind == "T1":
        hdr = f"✅ <b>VIP QUANT WATCH · TARGET 1 (1.5R) REACHED · {symbol}-PERP</b>"
        note = "1.5R structural zone reached — tracking remaining move toward 2.5R or break-even invalidation."
    else:
        hdr = f"⚠️ <b>VIP QUANT WATCH · INVALIDATION REACHED · {symbol}-PERP</b>"
        note = "4H technical invalidation level breached. Watch closed transparently."

    bias_short = "Short Squeeze (Bullish)" if direction == "SHORT_SQUEEZE" else "Long Flush (Bearish)"
    return (
        f"{hdr}\n\n"
        f"📊 <b>Tracked Bias:</b> {bias_short}\n"
        f"📍 <b>Ref Price → Level Hit:</b> {_fmt_px(ref_price)} → <b>{_fmt_px(hit_price)} ({move_pct:+.2f}%)</b>\n"
        f"📝 {note}\n\n"
        f"🔎 Live Data: {coin_url}"
    )


def scan_squeeze_setups(
    snapshot: Dict[str, Any],
    live: bool = True,
    candles_override: Optional[Dict[str, List[Dict[str, float]]]] = None,
) -> Tuple[List[Dict[str, Any]], Dict[str, List[Dict[str, float]]]]:
    """Identify candidate crowded coins and evaluate them with live (or injected) 4H candles."""
    with open(BASE_DIR / "config" / "coins.json", "r", encoding="utf-8") as f:
        coins_cfg = json.load(f)
    slug_map = {c["symbol"]: c["slug"] for c in coins_cfg}
    markets = snapshot.get("markets", {})

    # Pre-filter coins with meaningful funding crowding so we only fetch candles for relevant symbols
    candidate_syms: List[str] = []
    for sym, mdata in markets.items():
        venues = mdata.get("venues", {})
        if len(venues) < 2:
            continue
        aprs = [float(v["apr"]) for v in venues.values()]
        mean_apr = sum(aprs) / len(aprs)
        if mean_apr <= -6.0 or mean_apr >= 18.0 or min(aprs) <= -22.0 or max(aprs) >= 42.0:
            candidate_syms.append(sym)

    candles_by_sym: Dict[str, List[Dict[str, float]]] = {}
    if candles_override is not None:
        candles_by_sym = dict(candles_override)
    elif live and candidate_syms:
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            futs = {pool.submit(fetch_4h_candles, sym, 36): sym for sym in candidate_syms}
            for fut in concurrent.futures.as_completed(futs):
                sym = futs[fut]
                try:
                    c_list = fut.result()
                    if c_list:
                        candles_by_sym[sym] = c_list
                except Exception:
                    pass

    setups: List[Dict[str, Any]] = []
    for sym in candidate_syms:
        c_list = candles_by_sym.get(sym)
        if not c_list:
            continue
        ev = evaluate_squeeze_setup(sym, slug_map.get(sym, sym.lower()), markets[sym], c_list)
        if ev:
            setups.append(ev)

    setups.sort(key=lambda s: s["score"], reverse=True)
    return setups, candles_by_sym


def dispatch_squeeze_watches(
    snapshot: Dict[str, Any],
    live: bool = True,
    dry_run: bool = False,
    db_path: Path = STATE_DB,
    candles_override: Optional[Dict[str, List[Dict[str, float]]]] = None,
) -> Dict[str, Any]:
    """Scan 4H squeeze setups, track outcomes on active VIP watches, and dispatch Telegram alerts."""
    with open(BASE_DIR / "config" / "site.json", "r", encoding="utf-8") as f:
        site_cfg = json.load(f)

    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    free_chat = _normalize_chat_id(os.environ.get("TELEGRAM_FREE_CHAT_ID", ""))
    pro_chat = _normalize_chat_id(os.environ.get("TELEGRAM_PRO_CHAT_ID", ""))
    discord_url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()

    conn = _init_squeeze_db(db_path)
    now_dt = datetime.now(timezone.utc)
    now_iso = now_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    setups, candles_by_sym = scan_squeeze_setups(snapshot, live=live, candles_override=candles_override)

    outcomes_log: List[Dict[str, Any]] = []
    sent_log: List[Dict[str, Any]] = []
    errors: List[str] = []

    # 1) Check active VIP watches for Target 1 (1.5R), Target 2 (2.5R), or Invalidation hits
    watch_rows = conn.execute(
        "SELECT symbol, slug, direction, ref_price, invalidation, target_1, target_2, hit_t1, opened_at_utc FROM squeeze_watches"
    ).fetchall()
    for sym, slug, direction, ref_px, inv_px, t1_px, t2_px, hit_t1, opened_ts in watch_rows:
        opened_ms = 0
        try:
            opened_dt = datetime.fromisoformat(opened_ts.replace("Z", "+00:00"))
            opened_ms = int(opened_dt.timestamp() * 1000)
            if (now_dt - opened_dt) > timedelta(days=5):
                conn.execute("DELETE FROM squeeze_watches WHERE symbol = ?", (sym,))
                conn.commit()
                continue
        except Exception:
            pass

        c_list = candles_by_sym.get(sym)
        if not c_list and live and candles_override is None:
            c_list = fetch_4h_candles(sym, 6)
        if not c_list:
            continue

        # Only check candles opened AFTER the alert (never pre-alert wicks); fall back to current close
        after_candles = [c for c in c_list if c["t"] >= opened_ms]
        if after_candles:
            hi = max(c["h"] for c in after_candles)
            lo = min(c["l"] for c in after_candles)
        else:
            hi = lo = c_list[-1]["c"]

        outcome_kind = None
        hit_level = None
        close_watch = False
        if direction == "SHORT_SQUEEZE":
            if hi >= t2_px:
                outcome_kind, hit_level, close_watch = "T2", t2_px, True
            elif lo <= inv_px:
                outcome_kind, hit_level, close_watch = "INV", inv_px, True
            elif hi >= t1_px and not hit_t1:
                outcome_kind, hit_level, close_watch = "T1", t1_px, False
        else:
            if lo <= t2_px:
                outcome_kind, hit_level, close_watch = "T2", t2_px, True
            elif hi >= inv_px:
                outcome_kind, hit_level, close_watch = "INV", inv_px, True
            elif lo <= t1_px and not hit_t1:
                outcome_kind, hit_level, close_watch = "T1", t1_px, False

        if outcome_kind:
            msg = format_squeeze_outcome(sym, slug, direction, outcome_kind, ref_px, hit_level, site_cfg)
            delivered = False
            if not dry_run and bot_token and pro_chat:
                try:
                    _post_json(
                        f"https://api.telegram.org/bot{bot_token}/sendMessage",
                        {"chat_id": pro_chat, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": True},
                    )
                    delivered = True
                except Exception as exc:
                    errors.append(f"sq_out:{sym}:{str(exc)[:180]}")
            if not dry_run and discord_url:
                try:
                    clean_txt = msg.replace("<b>", "**").replace("</b>", "**").replace("<i>", "_").replace("</i>", "_").replace("&amp;", "&")
                    _post_json(discord_url, {"content": clean_txt})
                    delivered = True
                except Exception as exc:
                    errors.append(f"discord_sq_out:{sym}:{str(exc)[:100]}")

            if dry_run or delivered:
                if close_watch:
                    conn.execute("DELETE FROM squeeze_watches WHERE symbol = ?", (sym,))
                else:
                    conn.execute("UPDATE squeeze_watches SET hit_t1 = 1 WHERE symbol = ?", (sym,))
                conn.commit()
                outcomes_log.append({"symbol": sym, "outcome": outcome_kind, "delivered": delivered, "preview": msg})

    # 2) Dispatch new high-conviction Quant Squeeze Watches (VIP max 2/run, Free max 1/12h)
    pro_sent = 0
    free_sent = 0
    for setup in setups:
        sym = setup["symbol"]
        if pro_sent < 2 and _can_send_squeeze(conn, "pro", sym, cooldown_hours=12):
            msg = format_squeeze_alert(setup, "pro", site_cfg)
            delivered = False
            if not dry_run and bot_token and pro_chat:
                try:
                    _post_json(
                        f"https://api.telegram.org/bot{bot_token}/sendMessage",
                        {"chat_id": pro_chat, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": True},
                    )
                    delivered = True
                except Exception as exc:
                    errors.append(f"sq_pro:{sym}:{str(exc)[:180]}")
            if not dry_run and discord_url:
                try:
                    clean_txt = msg.replace("<b>", "**").replace("</b>", "**").replace("<i>", "_").replace("</i>", "_").replace("&amp;", "&")
                    _post_json(discord_url, {"content": clean_txt})
                    delivered = True
                except Exception as exc:
                    errors.append(f"discord_sq_pro:{sym}:{str(exc)[:100]}")
            if dry_run or delivered:
                conn.execute(
                    "INSERT INTO sent_squeezes (channel, symbol, direction, score, sent_at_utc) VALUES (?, ?, ?, ?, ?)",
                    ("pro", sym, setup["direction"], setup["score"], now_iso),
                )
                conn.execute(
                    """
                    INSERT INTO squeeze_watches (symbol, slug, direction, ref_price, invalidation, target_1, target_2, hit_t1, opened_at_utc)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
                    ON CONFLICT(symbol) DO UPDATE SET
                        direction = excluded.direction,
                        ref_price = excluded.ref_price,
                        invalidation = excluded.invalidation,
                        target_1 = excluded.target_1,
                        target_2 = excluded.target_2,
                        hit_t1 = 0,
                        opened_at_utc = excluded.opened_at_utc
                    """,
                    (
                        sym,
                        setup["slug"],
                        setup["direction"],
                        setup["ref_price"],
                        setup["invalidation"],
                        setup["target_1"],
                        setup["target_2"],
                        now_iso,
                    ),
                )
                conn.commit()
                pro_sent += 1
                sent_log.append({"tier": "pro", "symbol": sym, "direction": setup["direction"], "score": setup["score"], "delivered": delivered, "preview": msg})

        if free_sent < 1 and setup["score"] >= 62 and _can_send_squeeze(conn, "free", sym, cooldown_hours=12):
            msg = format_squeeze_alert(setup, "free", site_cfg)
            delivered = False
            if not dry_run and bot_token and free_chat:
                try:
                    _post_json(
                        f"https://api.telegram.org/bot{bot_token}/sendMessage",
                        {"chat_id": free_chat, "text": msg, "parse_mode": "HTML", "disable_web_page_preview": True},
                    )
                    delivered = True
                except Exception as exc:
                    errors.append(f"sq_free:{sym}:{str(exc)[:180]}")
            if dry_run or delivered:
                conn.execute(
                    "INSERT INTO sent_squeezes (channel, symbol, direction, score, sent_at_utc) VALUES (?, ?, ?, ?, ?)",
                    ("free", sym, setup["direction"], setup["score"], now_iso),
                )
                conn.commit()
                free_sent += 1
                sent_log.append({"tier": "free", "symbol": sym, "direction": setup["direction"], "score": setup["score"], "delivered": delivered, "preview": msg})

    conn.close()
    if errors:
        print("      [Quant Squeeze warnings]:", " | ".join(errors[:4]))

    return {
        "candidates_scored": len(setups),
        "squeezes_triggered": len(sent_log),
        "outcomes_triggered": len(outcomes_log),
        "errors": errors,
        "setups": setups,
        "alerts": sent_log,
        "outcomes": outcomes_log,
    }


if __name__ == "__main__":
    with open(BASE_DIR / "data" / "market_snapshot.json", "r", encoding="utf-8") as f:
        snap = json.load(f)
    res = dispatch_squeeze_watches(snap, live=True, dry_run=True)
    print(f"Scored: {res['candidates_scored']} | Triggered: {res['squeezes_triggered']} | Outcomes: {res['outcomes_triggered']}")
    for a in res["alerts"]:
        print("\n---", a["tier"].upper(), a["symbol"], "---")
        print(a["preview"])
