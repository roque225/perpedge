"""Live multi-exchange perpetual funding rate & mark price aggregator.

Fetches public REST endpoints (no API keys required) from 9 CEX & DEX venues:
- Hyperliquid (1h funding interval)
- OKX USDT-SWAP (dynamic interval)
- Kraken Futures (1h funding interval, US-accessible)
- Gate.io USDT Perpetuals (dynamic 4h/8h interval)
- Bitget USDT Perpetuals (dynamic 4h/8h interval)
- KuCoin Futures (dynamic 4h/8h interval)
- dYdX v4 (1h funding interval, liquid active markets)
- Binance Futures (8h / dynamic interval)
- Bybit Linear Perpetuals (dynamic fundingIntervalHour)

Production integrity rule:
- When live=True and >= 2 venues respond live, ONLY live venue quotes are used
  (stale offline seed numbers are NEVER mixed with live exchange rates).
- Falls back cleanly to seed_snapshot.json only when fully offline (< 2 live venues).
"""

import concurrent.futures
import json
import ssl
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

from engine.calculators import (
    funding_rate_to_apr,
    funding_rate_to_8h_pct,
    compute_arbitrage_metrics,
)

BASE_DIR = Path(__file__).resolve().parent.parent
SEED_PATH = BASE_DIR / "engine" / "seed_snapshot.json"
COINS_PATH = BASE_DIR / "config" / "coins.json"
AFFILIATES_PATH = BASE_DIR / "config" / "affiliates.json"
DATA_OUT_PATH = BASE_DIR / "data" / "market_snapshot.json"

USER_AGENT = "Mozilla/5.0 (compatible; PerpEdgeBot/1.0; +https://perpedge.io)"


def _http_json(url: str, method: str = "GET", payload: Optional[dict] = None, timeout: int = 8, retries: int = 2) -> Any:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    ctx = ssl.create_default_context()
    last_err = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, data=data, headers=headers, method=method)
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            last_err = exc
            if exc.code in (429, 500, 502, 503, 504) and attempt < retries:
                time.sleep(1.0 * (attempt + 1))
                continue
            raise
        except Exception as exc:
            last_err = exc
            if attempt < retries:
                time.sleep(0.8 * (attempt + 1))
                continue
            raise
    raise last_err


def fetch_hyperliquid(target_symbols: set) -> Dict[str, Dict[str, Any]]:
    """Fetch 1-hour funding rates & mark prices from Hyperliquid public Info API."""
    out: Dict[str, Dict[str, Any]] = {}
    res = _http_json("https://api.hyperliquid.xyz/info", method="POST", payload={"type": "metaAndAssetCtxs"})
    if not isinstance(res, list) or len(res) < 2:
        return out
    universe = res[0].get("universe", [])
    ctxs = res[1]
    for meta, ctx in zip(universe, ctxs):
        sym = meta.get("name", "").upper()
        norm_sym = sym[1:] if sym.startswith("K") and sym[1:] in target_symbols else sym
        if norm_sym not in target_symbols:
            continue
        try:
            rate_1h = float(ctx.get("funding", 0.0))
            mark_px = float(ctx.get("markPx", 0.0))
            if sym.startswith("K") and norm_sym == "PEPE":
                mark_px = mark_px / 1000.0
            out[norm_sym] = {
                "mark_price": mark_px,
                "rate_8h_pct": funding_rate_to_8h_pct(rate_1h, interval_hours=1.0),
                "apr": funding_rate_to_apr(rate_1h, interval_hours=1.0),
                "interval_h": 1,
            }
        except (ValueError, TypeError):
            continue
    return out


def fetch_binance(target_symbols: set) -> Dict[str, Dict[str, Any]]:
    """Fetch funding rates & mark prices from Binance USD-M Futures (respecting dynamic intervals)."""
    out: Dict[str, Dict[str, Any]] = {}
    interval_map: Dict[str, float] = {}
    try:
        fi_rows = _http_json("https://fapi.binance.com/fapi/v1/fundingInfo", timeout=6, retries=1)
        if isinstance(fi_rows, list):
            for fi in fi_rows:
                sym_k = fi.get("symbol", "")
                hrs = fi.get("fundingIntervalHours")
                if sym_k and hrs:
                    interval_map[sym_k] = float(hrs)
    except Exception:
        pass

    rows = _http_json("https://fapi.binance.com/fapi/v1/premiumIndex")
    if not isinstance(rows, list):
        return out
    for row in rows:
        raw_sym = row.get("symbol", "")
        if not raw_sym.endswith("USDT"):
            continue
        base = raw_sym[:-4]
        scale = 1.0
        if base.startswith("1000") and base[4:] in target_symbols:
            base = base[4:]
            scale = 1000.0
        if base not in target_symbols:
            continue
        try:
            rate = float(row.get("lastFundingRate", 0.0))
            mark_px = float(row.get("markPrice", 0.0)) / scale
            interval_h = interval_map.get(raw_sym, 8.0)
            out[base] = {
                "mark_price": mark_px,
                "rate_8h_pct": funding_rate_to_8h_pct(rate, interval_hours=interval_h),
                "apr": funding_rate_to_apr(rate, interval_hours=interval_h),
                "interval_h": int(interval_h),
            }
        except (ValueError, TypeError):
            continue
    return out


def fetch_bybit(target_symbols: set) -> Dict[str, Dict[str, Any]]:
    """Fetch funding rates & mark prices from Bybit V5 Linear Tickers (dynamic fundingIntervalHour)."""
    out: Dict[str, Dict[str, Any]] = {}
    res = _http_json("https://api.bybit.com/v5/market/tickers?category=linear")
    rows = res.get("result", {}).get("list", []) if isinstance(res, dict) else []
    for row in rows:
        raw_sym = row.get("symbol", "")
        if not raw_sym.endswith("USDT"):
            continue
        base = raw_sym[:-4]
        scale = 1.0
        if base.startswith("1000") and base[4:] in target_symbols:
            base = base[4:]
            scale = 1000.0
        if base not in target_symbols:
            continue
        try:
            rate_str = row.get("fundingRate", "")
            if rate_str == "":
                continue
            rate = float(rate_str)
            mark_px = float(row.get("markPrice", 0.0)) / scale
            interval_h = float(row.get("fundingIntervalHour") or 8.0)
            out[base] = {
                "mark_price": mark_px,
                "rate_8h_pct": funding_rate_to_8h_pct(rate, interval_hours=interval_h),
                "apr": funding_rate_to_apr(rate, interval_hours=interval_h),
                "interval_h": int(interval_h),
            }
        except (ValueError, TypeError):
            continue
    return out


def fetch_okx(target_symbols: set) -> Dict[str, Dict[str, Any]]:
    """Fetch live funding rates from OKX USDT-SWAP concurrently."""
    out: Dict[str, Dict[str, Any]] = {}
    res = _http_json("https://www.okx.com/api/v5/market/tickers?instType=SWAP")
    price_map: Dict[str, float] = {}
    for row in res.get("data", []) if isinstance(res, dict) else []:
        inst = row.get("instId", "")
        if inst.endswith("-USDT-SWAP"):
            base = inst.split("-")[0]
            if base in target_symbols:
                try:
                    price_map[base] = float(row.get("last", 0.0))
                except (ValueError, TypeError):
                    pass

    def _one(base: str) -> Optional[Tuple[str, Dict[str, Any]]]:
        try:
            f_res = _http_json(
                f"https://www.okx.com/api/v5/public/funding-rate?instId={base}-USDT-SWAP",
                timeout=5,
                retries=1,
            )
            f_list = f_res.get("data", []) if isinstance(f_res, dict) else []
            if not f_list:
                return None
            item = f_list[0]
            rate = float(item.get("fundingRate", 0.0))
            # Derive exact funding interval from nextFundingTime - fundingTime if available
            interval_h = 8.0
            try:
                ft = int(item.get("fundingTime", 0))
                nft = int(item.get("nextFundingTime", 0))
                diff_h = round((nft - ft) / 3600000.0)
                if diff_h in (1, 2, 4, 8):
                    interval_h = float(diff_h)
            except Exception:
                pass
            return (
                base,
                {
                    "mark_price": price_map[base],
                    "rate_8h_pct": funding_rate_to_8h_pct(rate, interval_hours=interval_h),
                    "apr": funding_rate_to_apr(rate, interval_hours=interval_h),
                    "interval_h": int(interval_h),
                },
            )
        except Exception:
            return None

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for res_pair in pool.map(_one, sorted(price_map.keys())):
            if res_pair:
                out[res_pair[0]] = res_pair[1]
    return out


def fetch_kraken(target_symbols: set) -> Dict[str, Dict[str, Any]]:
    """Fetch 1-hour linear perpetual funding rates from Kraken Futures (PF_*USD).

    Kraken's /v3/tickers fundingRate is denominated in USD per 1 contract per hour,
    so relative 1h funding rate = fundingRate / markPrice (verified against /v4/historicalfundingrates).
    """
    out: Dict[str, Dict[str, Any]] = {}
    res = _http_json("https://futures.kraken.com/derivatives/api/v3/tickers")
    rows = res.get("tickers", []) if isinstance(res, dict) else []
    for row in rows:
        raw_sym = row.get("symbol", "")
        if not raw_sym.startswith("PF_") or not raw_sym.endswith("USD"):
            continue
        if row.get("suspended") or row.get("tag") != "perpetual":
            continue
        base = raw_sym[3:-3].upper()
        if base == "XBT":
            base = "BTC"
        if base not in target_symbols:
            continue
        try:
            mark_px = float(row.get("markPrice") or 0.0)
            oi = float(row.get("openInterest") or 0.0)
            raw_fr = row.get("fundingRate")
            if mark_px <= 0 or oi <= 0 or raw_fr is None:
                continue
            rate_1h = float(raw_fr) / mark_px
            out[base] = {
                "mark_price": mark_px,
                "rate_8h_pct": funding_rate_to_8h_pct(rate_1h, interval_hours=1.0),
                "apr": funding_rate_to_apr(rate_1h, interval_hours=1.0),
                "interval_h": 1,
            }
        except (ValueError, TypeError):
            continue
    return out


def fetch_gateio(target_symbols: set) -> Dict[str, Dict[str, Any]]:
    """Fetch live USDT perpetual funding rates & dynamic intervals from Gate.io."""
    out: Dict[str, Dict[str, Any]] = {}
    rows = _http_json("https://api.gateio.ws/api/v4/futures/usdt/contracts")
    if not isinstance(rows, list):
        return out
    for row in rows:
        name = row.get("name", "")
        if not name.endswith("_USDT") or row.get("in_delisting"):
            continue
        base = name[:-5].upper()
        scale = 1.0
        if base.startswith("1000") and base[4:] in target_symbols:
            base = base[4:]
            scale = 1000.0
        if base not in target_symbols:
            continue
        try:
            fr_raw = row.get("funding_rate")
            mark_px = float(row.get("mark_price") or 0.0) / scale
            if mark_px <= 0 or fr_raw in (None, ""):
                continue
            rate = float(fr_raw)
            iv_sec = float(row.get("funding_interval") or 28800.0)
            interval_h = (iv_sec / 3600.0) if iv_sec > 0 else 8.0
            out[base] = {
                "mark_price": mark_px,
                "rate_8h_pct": funding_rate_to_8h_pct(rate, interval_hours=interval_h),
                "apr": funding_rate_to_apr(rate, interval_hours=interval_h),
                "interval_h": int(round(interval_h)),
            }
        except (ValueError, TypeError):
            continue
    return out


def fetch_bitget(target_symbols: set) -> Dict[str, Dict[str, Any]]:
    """Fetch live USDT-FUTURES funding rates & exact intervals from Bitget V2 API."""
    out: Dict[str, Dict[str, Any]] = {}
    interval_map: Dict[str, float] = {}
    rate_map: Dict[str, float] = {}
    try:
        fr_res = _http_json(
            "https://api.bitget.com/api/v2/mix/market/current-fund-rate?productType=USDT-FUTURES",
            timeout=8,
            retries=1,
        )
        for item in fr_res.get("data", []) if isinstance(fr_res, dict) else []:
            sym_k = item.get("symbol", "")
            if not sym_k:
                continue
            iv = item.get("fundingRateInterval")
            if iv:
                interval_map[sym_k] = float(iv)
            fr = item.get("fundingRate")
            if fr not in (None, ""):
                rate_map[sym_k] = float(fr)
    except Exception:
        pass

    tk_res = _http_json("https://api.bitget.com/api/v2/mix/market/tickers?productType=USDT-FUTURES")
    rows = tk_res.get("data", []) if isinstance(tk_res, dict) else []
    for row in rows:
        raw_sym = row.get("symbol", "")
        if not raw_sym.endswith("USDT"):
            continue
        base = raw_sym[:-4].upper()
        scale = 1.0
        if base.startswith("1000") and base[4:] in target_symbols:
            base = base[4:]
            scale = 1000.0
        if base not in target_symbols:
            continue
        try:
            mark_px = float(row.get("markPrice") or 0.0) / scale
            fr_raw = rate_map.get(raw_sym, row.get("fundingRate"))
            if mark_px <= 0 or fr_raw in (None, ""):
                continue
            rate = float(fr_raw)
            interval_h = interval_map.get(raw_sym, 8.0)
            out[base] = {
                "mark_price": mark_px,
                "rate_8h_pct": funding_rate_to_8h_pct(rate, interval_hours=interval_h),
                "apr": funding_rate_to_apr(rate, interval_hours=interval_h),
                "interval_h": int(round(interval_h)),
            }
        except (ValueError, TypeError):
            continue
    return out


def fetch_kucoin(target_symbols: set) -> Dict[str, Dict[str, Any]]:
    """Fetch live active perpetual funding rates & exact granularity from KuCoin Futures."""
    out: Dict[str, Dict[str, Any]] = {}
    res = _http_json("https://api-futures.kucoin.com/api/v1/contracts/active")
    rows = res.get("data", []) if isinstance(res, dict) else []
    for row in rows:
        raw_sym = row.get("symbol", "")
        if not raw_sym.endswith("USDTM") or row.get("status") != "Open":
            continue
        base = raw_sym[:-5].upper()
        if base == "XBT":
            base = "BTC"
        scale = 1.0
        if base.startswith("1000") and base[4:] in target_symbols:
            base = base[4:]
            scale = 1000.0
        if base not in target_symbols:
            continue
        try:
            mark_px = float(row.get("markPrice") or 0.0) / scale
            fr_raw = row.get("fundingFeeRate")
            if mark_px <= 0 or fr_raw is None:
                continue
            rate = float(fr_raw)
            gran_ms = float(row.get("fundingRateGranularity") or 28800000.0)
            interval_h = (gran_ms / 3600000.0) if gran_ms > 0 else 8.0
            out[base] = {
                "mark_price": mark_px,
                "rate_8h_pct": funding_rate_to_8h_pct(rate, interval_hours=interval_h),
                "apr": funding_rate_to_apr(rate, interval_hours=interval_h),
                "interval_h": int(round(interval_h)),
            }
        except (ValueError, TypeError):
            continue
    return out


def fetch_dydx(target_symbols: set) -> Dict[str, Dict[str, Any]]:
    """Fetch 1-hour perpetual funding rates from dYdX v4 Indexer (liquid active markets >= $50k 24h vol)."""
    out: Dict[str, Dict[str, Any]] = {}
    res = _http_json("https://indexer.dydx.trade/v4/perpetualMarkets")
    mkts = res.get("markets", {}) if isinstance(res, dict) else {}
    for mkt_key, m in mkts.items():
        if not mkt_key.endswith("-USD") or m.get("status") != "ACTIVE":
            continue
        base = mkt_key[:-4].upper()
        if base not in target_symbols:
            continue
        try:
            vol_24h = float(m.get("volume24H") or 0.0)
            mark_px = float(m.get("oraclePrice") or 0.0)
            fr_raw = m.get("nextFundingRate")
            if mark_px <= 0 or vol_24h < 50000.0 or fr_raw in (None, ""):
                continue
            rate_1h = float(fr_raw)
            out[base] = {
                "mark_price": mark_px,
                "rate_8h_pct": funding_rate_to_8h_pct(rate_1h, interval_hours=1.0),
                "apr": funding_rate_to_apr(rate_1h, interval_hours=1.0),
                "interval_h": 1,
            }
        except (ValueError, TypeError):
            continue
    return out


def load_seed_snapshot() -> Dict[str, Any]:
    with open(SEED_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def build_opportunities(
    markets: Dict[str, Dict[str, Any]],
    coins_cfg: List[Dict[str, Any]],
    exchanges_cfg: Dict[str, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Compute ranked delta-neutral cross-exchange funding arbitrage setups."""
    coin_meta = {c["symbol"]: c for c in coins_cfg}
    opps: List[Dict[str, Any]] = []

    for sym, mdata in markets.items():
        venues = mdata.get("venues", {})
        if len(venues) < 2:
            continue

        sorted_venues: List[Tuple[str, Dict[str, Any]]] = sorted(
            venues.items(), key=lambda kv: kv[1]["apr"]
        )
        long_venue, long_data = sorted_venues[0]
        short_venue, short_data = sorted_venues[-1]

        long_ex_cfg = exchanges_cfg.get(long_venue, {"taker_fee_bps": 5.0, "name": long_venue.title()})
        short_ex_cfg = exchanges_cfg.get(short_venue, {"taker_fee_bps": 5.0, "name": short_venue.title()})
        ref_mark_px = mdata.get("mark_price", 0.0)
        long_px = float(long_data.get("mark_price") or ref_mark_px or 0.0)
        short_px = float(short_data.get("mark_price") or ref_mark_px or 0.0)
        entry_basis_pct = round(((short_px - long_px) / long_px) * 100.0, 3) if (long_px > 0 and short_px > 0) else 0.0

        metrics = compute_arbitrage_metrics(
            long_apr=long_data["apr"],
            short_apr=short_data["apr"],
            long_fee_bps=long_ex_cfg["taker_fee_bps"],
            short_fee_bps=short_ex_cfg["taker_fee_bps"],
            notional_per_leg_usd=10000.0,
            hold_days=30,
        )

        meta = coin_meta.get(sym, {"name": sym, "slug": sym.lower(), "sector": "Crypto", "volatility_profile": "High"})
        opps.append({
            "symbol": sym,
            "slug": meta["slug"],
            "name": meta["name"],
            "sector": meta["sector"],
            "volatility_profile": meta["volatility_profile"],
            "mark_price": ref_mark_px or meta.get("default_price", 0.0),
            "long_venue": long_venue,
            "long_venue_name": long_ex_cfg["name"],
            "long_apr": long_data["apr"],
            "long_rate_8h_pct": long_data["rate_8h_pct"],
            "long_mark_price": long_px,
            "short_venue": short_venue,
            "short_venue_name": short_ex_cfg["name"],
            "short_apr": short_data["apr"],
            "short_rate_8h_pct": short_data["rate_8h_pct"],
            "short_mark_price": short_px,
            "entry_basis_pct": entry_basis_pct,
            **metrics,
        })

    opps.sort(key=lambda o: o["spread_apr"], reverse=True)
    return opps


def collect_market_snapshot(live: bool = True, save: bool = True) -> Dict[str, Any]:
    """Fetch live perpetual funding rates across venues with clean offline fallback."""
    with open(COINS_PATH, "r", encoding="utf-8") as f:
        coins_cfg = json.load(f)
    with open(AFFILIATES_PATH, "r", encoding="utf-8") as f:
        exchanges_cfg = json.load(f)["exchanges"]

    target_symbols = {c["symbol"] for c in coins_cfg}
    coin_default_px = {c["symbol"]: c["default_price"] for c in coins_cfg}
    live_venues_ok: List[str] = []
    venue_errors: Dict[str, str] = {}
    live_results: Dict[str, Dict[str, Dict[str, Any]]] = {}

    if live:
        fetchers = [
            ("hyperliquid", fetch_hyperliquid),
            ("okx", fetch_okx),
            ("kraken", fetch_kraken),
            ("gateio", fetch_gateio),
            ("bitget", fetch_bitget),
            ("kucoin", fetch_kucoin),
            ("dydx", fetch_dydx),
            ("bybit", fetch_bybit),
            ("binance", fetch_binance),
        ]
        with concurrent.futures.ThreadPoolExecutor(max_workers=len(fetchers)) as pool:
            future_map = {pool.submit(fn, target_symbols): vname for vname, fn in fetchers}
            for fut in concurrent.futures.as_completed(future_map):
                vname = future_map[fut]
                try:
                    vdata = fut.result()
                    if vdata:
                        live_venues_ok.append(vname)
                        live_results[vname] = vdata
                except Exception as exc:
                    venue_errors[vname] = str(exc)[:140]

    # Integrity rule: ONLY mix live quotes with live quotes. Never mix stale seed rates into live markets!
    use_live_only = len(live_venues_ok) >= 2
    merged_markets: Dict[str, Dict[str, Any]] = {}

    if use_live_only:
        for sym in target_symbols:
            merged_markets[sym] = {"mark_price": coin_default_px.get(sym, 0.0), "venues": {}}
        for vname in sorted(live_venues_ok):
            for sym, item in live_results[vname].items():
                if item["mark_price"] > 0:
                    merged_markets[sym]["mark_price"] = item["mark_price"]
                merged_markets[sym]["venues"][vname] = {
                    "mark_price": item["mark_price"],
                    "rate_8h_pct": item["rate_8h_pct"],
                    "apr": item["apr"],
                    "interval_h": item["interval_h"],
                }
    else:
        seed = load_seed_snapshot()
        for sym in target_symbols:
            seed_entry = seed["markets"].get(sym, {"mark_price": coin_default_px.get(sym, 0.0), "venues": {}})
            merged_markets[sym] = {
                "mark_price": seed_entry.get("mark_price", 0.0),
                "venues": dict(seed_entry.get("venues", {})),
            }

    opportunities = build_opportunities(merged_markets, coins_cfg, exchanges_cfg)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    snapshot = {
        "generated_at_utc": now_iso,
        "source": "live" if use_live_only else "snapshot",
        "live_venues": sorted(live_venues_ok),
        "venue_errors": venue_errors,
        "total_coins": len(merged_markets),
        "top_spread_apr": opportunities[0]["spread_apr"] if opportunities else 0.0,
        "opportunities": opportunities,
        "markets": merged_markets,
    }

    if save:
        DATA_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(DATA_OUT_PATH, "w", encoding="utf-8") as f:
            json.dump(snapshot, f, indent=2)

    return snapshot


if __name__ == "__main__":
    snap = collect_market_snapshot(live=True, save=True)
    print(f"Snapshot source: {snap['source']} | Live venues: {snap['live_venues']} | Top spread: {snap['top_spread_apr']}% APR")
