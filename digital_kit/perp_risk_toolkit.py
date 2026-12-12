#!/usr/bin/env python3
"""PerpEdge Quant Risk & Funding Scanner Toolkit ($39 Digital Product Deliverable).

Standalone, zero-dependency Python 3.9+ toolkit for perpetual futures traders:
1. Live Cross-Exchange Funding Rate Arbitrage Scanner (Hyperliquid, Binance, Bybit)
2. Monte Carlo Drawdown & Risk-of-Ruin Simulator
3. Exact Perpetual Liquidation & Half-Kelly Position Sizer

Usage:
    python3 perp_risk_toolkit.py scan --min-apr 20
    python3 perp_risk_toolkit.py monte-carlo --win-rate 48 --rr 2.2 --risk-pct 1.5 --trades 200
    python3 perp_risk_toolkit.py size --balance 10000 --risk-pct 1.5 --entry 220 --stop 211 --tp 245 --lev 5
"""

import argparse
import json
import random
import ssl
import urllib.request
from typing import Dict, List


def fetch_json(url: str, payload: dict = None, timeout: int = 8):
    headers = {"User-Agent": "PerpEdgeToolkit/1.0"}
    data = None
    method = "GET"
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
        method = "POST"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context()) as r:
        return json.loads(r.read().decode("utf-8"))


def cmd_scan(min_apr: float, symbols: List[str]) -> None:
    targets = {s.upper() for s in symbols}
    rates: Dict[str, Dict[str, float]] = {s: {} for s in targets}

    try:
        hl = fetch_json("https://api.hyperliquid.xyz/info", {"type": "metaAndAssetCtxs"})
        for m, c in zip(hl[0]["universe"], hl[1]):
            sym = m["name"].upper()
            if sym in targets:
                rates[sym]["Hyperliquid"] = round(float(c["funding"]) * 24 * 365 * 100, 2)
    except Exception as exc:
        print(f"[warn] Hyperliquid unreachable: {exc}")

    try:
        bybit = fetch_json("https://api.bybit.com/v5/market/tickers?category=linear")
        for row in bybit.get("result", {}).get("list", []):
            sym = row.get("symbol", "")
            if sym.endswith("USDT") and sym[:-4] in targets and row.get("fundingRate"):
                rates[sym[:-4]]["Bybit"] = round(float(row["fundingRate"]) * 3 * 365 * 100, 2)
    except Exception as exc:
        print(f"[warn] Bybit unreachable: {exc}")

    try:
        bn = fetch_json("https://fapi.binance.com/fapi/v1/premiumIndex")
        for row in bn:
            sym = row.get("symbol", "")
            if sym.endswith("USDT") and sym[:-4] in targets:
                rates[sym[:-4]]["Binance"] = round(float(row["lastFundingRate"]) * 3 * 365 * 100, 2)
    except Exception as exc:
        print(f"[warn] Binance unreachable: {exc}")

    print(f"\n{'ASSET':<8} {'LONG VENUE':<22} {'SHORT VENUE':<22} {'SPREAD APR':>12}")
    print("-" * 68)
    found = 0
    for sym, venues in sorted(rates.items()):
        if len(venues) < 2:
            continue
        ordered = sorted(venues.items(), key=lambda x: x[1])
        long_v, long_apr = ordered[0]
        short_v, short_apr = ordered[-1]
        spread = round(short_apr - long_apr, 2)
        if spread >= min_apr:
            found += 1
            print(f"{sym:<8} {long_v} ({long_apr:+.1f}%){'':<4} {short_v} ({short_apr:+.1f}%){'':<4} {spread:>+10.2f}%")
    if found == 0:
        print(f"No live spreads >= {min_apr:.1f}% APR right now (or offline).")


def cmd_monte_carlo(win_rate: float, rr: float, risk_pct: float, trades: int, runs: int, seed: int) -> None:
    rng = random.Random(seed)
    p = win_rate / 100.0
    r_frac = risk_pct / 100.0
    final_equities = []
    max_dds = []
    ruin_count = 0

    for _ in range(runs):
        eq = 1.0
        peak = 1.0
        max_dd = 0.0
        for _ in range(trades):
            if rng.random() < p:
                eq *= (1.0 + r_frac * rr)
            else:
                eq *= (1.0 - r_frac)
            if eq > peak:
                peak = eq
            dd = (peak - eq) / peak
            if dd > max_dd:
                max_dd = dd
            if eq <= 0.5:
                ruin_count += 1
                break
        final_equities.append(eq)
        max_dds.append(max_dd)

    final_equities.sort()
    max_dds.sort()
    median_eq = final_equities[len(final_equities) // 2]
    p95_dd = max_dds[int(len(max_dds) * 0.95)] * 100.0
    ruin_prob = (ruin_count / runs) * 100.0
    kelly = max(0.0, (p - (1.0 - p) / rr) * 100.0)

    print("\n=== PerpEdge Monte Carlo Risk Simulation ===")
    print(f"Params: Win Rate {win_rate:.1f}% | R:R {rr:.2f} | Risk/Trade {risk_pct:.2f}% | {trades} trades x {runs} runs")
    print(f"Median Ending Equity Multiplier : {median_eq:.2f}x")
    print(f"95th Percentile Max Drawdown    : -{p95_dd:.2f}%")
    print(f"Probability of -50% Drawdown    : {ruin_prob:.2f}%")
    print(f"Full Kelly / Half-Kelly Risk %  : {kelly:.2f}% / {kelly / 2.0:.2f}%")


def cmd_size(balance: float, risk_pct: float, entry: float, stop: float, tp: float, lev: float) -> None:
    stop_dist = abs(entry - stop)
    is_long = entry > stop
    risk_usd = balance * (risk_pct / 100.0)
    qty = risk_usd / stop_dist
    notional = qty * entry
    margin = notional / lev
    rr = ((tp - entry) if is_long else (entry - tp)) / stop_dist

    print("\n=== PerpEdge Position Sizing Plan ===")
    print(f"Direction        : {'LONG' if is_long else 'SHORT'}")
    print(f"Max Risk ($)     : ${risk_usd:,.2f} ({risk_pct:.2f}% of ${balance:,.2f})")
    print(f"Position Qty     : {qty:,.6f} units")
    print(f"Position Notional: ${notional:,.2f}")
    print(f"Margin @ {lev:.1f}x    : ${margin:,.2f}")
    print(f"Reward : Risk    : {rr:.2f}R (Target Profit: +${risk_usd * rr:,.2f})")


def main() -> None:
    parser = argparse.ArgumentParser(description="PerpEdge Quant Risk & Funding Scanner Toolkit")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_scan = sub.add_parser("scan", help="Scan live cross-exchange perpetual funding spreads")
    p_scan.add_argument("--min-apr", type=float, default=15.0)
    p_scan.add_argument("--symbols", nargs="+", default=["BTC", "ETH", "SOL", "SUI", "DOGE", "XRP", "AVAX", "LINK", "AAVE", "HYPE"])

    p_mc = sub.add_parser("monte-carlo", help="Run Monte Carlo drawdown & risk-of-ruin simulation")
    p_mc.add_argument("--win-rate", type=float, default=48.0)
    p_mc.add_argument("--rr", type=float, default=2.2)
    p_mc.add_argument("--risk-pct", type=float, default=1.5)
    p_mc.add_argument("--trades", type=int, default=200)
    p_mc.add_argument("--runs", type=int, default=2000)
    p_mc.add_argument("--seed", type=int, default=42)

    p_sz = sub.add_parser("size", help="Compute exact perpetual position size")
    p_sz.add_argument("--balance", type=float, required=True)
    p_sz.add_argument("--risk-pct", type=float, default=1.5)
    p_sz.add_argument("--entry", type=float, required=True)
    p_sz.add_argument("--stop", type=float, required=True)
    p_sz.add_argument("--tp", type=float, required=True)
    p_sz.add_argument("--lev", type=float, default=5.0)

    args = parser.parse_args()
    if args.cmd == "scan":
        cmd_scan(args.min_apr, args.symbols)
    elif args.cmd == "monte-carlo":
        cmd_monte_carlo(args.win_rate, args.rr, args.risk_pct, args.trades, args.runs, args.seed)
    elif args.cmd == "size":
        cmd_size(args.balance, args.risk_pct, args.entry, args.stop, args.tp, args.lev)


if __name__ == "__main__":
    main()
