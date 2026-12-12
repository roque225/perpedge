"""Exact quantitative formulas for perpetual futures funding arbitrage, liquidation, sizing, and fees."""

from typing import Dict, Any


def funding_rate_to_apr(rate_decimal: float, interval_hours: float = 8.0) -> float:
    """Convert a per-interval decimal funding rate (e.g. 0.0001 = 0.01%) to annualized APR %.

    Hyperliquid settles every 1h (8760/yr); Binance/Bybit/OKX default to 8h (1095/yr).
    """
    if interval_hours <= 0:
        raise ValueError("interval_hours must be positive")
    intervals_per_year = (24.0 / interval_hours) * 365.0
    return round(rate_decimal * intervals_per_year * 100.0, 2)


def funding_rate_to_8h_pct(rate_decimal: float, interval_hours: float = 8.0) -> float:
    """Normalize any venue's funding rate to an 8-hour equivalent percentage (e.g. 0.0100%)."""
    if interval_hours <= 0:
        raise ValueError("interval_hours must be positive")
    return round(rate_decimal * (8.0 / interval_hours) * 100.0, 4)


def compute_arbitrage_metrics(
    long_apr: float,
    short_apr: float,
    long_fee_bps: float,
    short_fee_bps: float,
    notional_per_leg_usd: float = 10000.0,
    hold_days: int = 30,
) -> Dict[str, Any]:
    """Calculate delta-neutral cross-exchange funding arbitrage economics.

    Strategy: Go LONG on the venue with lower (or more negative) funding rate,
    and SHORT on the venue with higher (more positive) funding rate.
    Net funding earned annually = short_apr - long_apr.
    """
    spread_apr = round(short_apr - long_apr, 2)
    # Round-trip (open + close) fee across both legs in percentage of one leg's notional
    # Leg 1 open + close = 2 * long_fee_bps; Leg 2 open + close = 2 * short_fee_bps
    round_trip_fee_pct = round(((2.0 * long_fee_bps) + (2.0 * short_fee_bps)) / 100.0, 4)
    total_fee_usd = round(notional_per_leg_usd * (round_trip_fee_pct / 100.0), 2)

    daily_yield_pct = spread_apr / 365.0
    hourly_yield_pct = spread_apr / 8760.0

    if hourly_yield_pct > 0:
        breakeven_hours = round(round_trip_fee_pct / hourly_yield_pct, 1)
        breakeven_days = round(breakeven_hours / 24.0, 2)
    else:
        breakeven_hours = None
        breakeven_days = None

    gross_period_usd = round(notional_per_leg_usd * (daily_yield_pct / 100.0) * hold_days, 2)
    net_period_usd = round(gross_period_usd - total_fee_usd, 2)
    # Capital deployed across 2 legs at 1x effective (or 2x margin = 1x notional total)
    # Using conservative 2x leverage per leg -> total collateral = notional_per_leg_usd
    effective_net_apr = round((net_period_usd / notional_per_leg_usd) * (365.0 / max(hold_days, 1)) * 100.0, 2)

    return {
        "spread_apr": spread_apr,
        "daily_yield_pct": round(daily_yield_pct, 4),
        "round_trip_fee_pct": round_trip_fee_pct,
        "total_fee_usd": total_fee_usd,
        "breakeven_hours": breakeven_hours,
        "breakeven_days": breakeven_days,
        "gross_period_usd": gross_period_usd,
        "net_period_usd": net_period_usd,
        "effective_net_apr": effective_net_apr,
    }


def calculate_liquidation_price(
    entry_price: float,
    leverage: float,
    side: str = "long",
    mmr: float = 0.005,
    wallet_extra_margin_usd: float = 0.0,
    position_notional_usd: float = 10000.0,
    taker_fee_bps: float = 5.0,
) -> Dict[str, Any]:
    """Calculate exact perpetual futures liquidation price, initial margin, and distance %.

    Supports isolated (wallet_extra_margin_usd=0) and cross margin (wallet_extra_margin_usd>0).
    """
    if entry_price <= 0 or leverage <= 0 or position_notional_usd <= 0:
        raise ValueError("entry_price, leverage, and position_notional_usd must be positive")

    side_norm = side.lower().strip()
    if side_norm not in ("long", "short"):
        raise ValueError("side must be 'long' or 'short'")

    initial_margin = position_notional_usd / leverage
    total_collateral = initial_margin + max(wallet_extra_margin_usd, 0.0)
    fee_rate = taker_fee_bps / 10000.0
    qty = position_notional_usd / entry_price

    # Available buffer before hitting maintenance margin + close fee
    effective_collateral_ratio = total_collateral / position_notional_usd

    if side_norm == "long":
        # Liq when: collateral + qty*(P_liq - P_entry) = qty*P_liq*(mmr + fee_rate)
        denom = 1.0 - (mmr + fee_rate)
        liq_price = entry_price * (1.0 - effective_collateral_ratio) / denom
        liq_price = max(liq_price, 0.0)
        distance_pct = ((entry_price - liq_price) / entry_price) * 100.0
    else:
        # Liq when: collateral + qty*(P_entry - P_liq) = qty*P_liq*(mmr + fee_rate)
        denom = 1.0 + (mmr + fee_rate)
        liq_price = entry_price * (1.0 + effective_collateral_ratio) / denom
        distance_pct = ((liq_price - entry_price) / entry_price) * 100.0

    return {
        "side": side_norm,
        "entry_price": entry_price,
        "liquidation_price": round(liq_price, 6 if entry_price < 1 else 2),
        "distance_pct": round(distance_pct, 2),
        "initial_margin_usd": round(initial_margin, 2),
        "total_collateral_usd": round(total_collateral, 2),
        "position_qty": round(qty, 6),
        "maintenance_margin_usd": round(position_notional_usd * mmr, 2),
    }


def calculate_position_size(
    account_balance_usd: float,
    risk_pct: float,
    entry_price: float,
    stop_loss_price: float,
    take_profit_price: float,
    leverage: float = 5.0,
    win_rate_pct: float = 50.0,
) -> Dict[str, Any]:
    """Calculate optimal perpetual position sizing, R-multiple, and Half-Kelly allocation."""
    if account_balance_usd <= 0 or risk_pct <= 0 or entry_price <= 0 or stop_loss_price <= 0:
        raise ValueError("Inputs must be positive")
    if abs(entry_price - stop_loss_price) < 1e-12:
        raise ValueError("entry_price and stop_loss_price cannot be identical")

    is_long = entry_price > stop_loss_price
    stop_distance = abs(entry_price - stop_loss_price)
    stop_distance_pct = (stop_distance / entry_price) * 100.0
    risk_usd = account_balance_usd * (risk_pct / 100.0)

    qty = risk_usd / stop_distance
    notional_usd = qty * entry_price
    margin_required_usd = notional_usd / max(leverage, 1.0)

    tp_distance = (take_profit_price - entry_price) if is_long else (entry_price - take_profit_price)
    rr_ratio = max(tp_distance / stop_distance, 0.0)
    potential_profit_usd = risk_usd * rr_ratio

    # Kelly Criterion: f* = p - (1 - p) / b
    p = max(0.01, min(0.99, win_rate_pct / 100.0))
    kelly_pct = ((p - ((1.0 - p) / rr_ratio)) * 100.0) if rr_ratio > 0 else 0.0
    half_kelly_pct = max(0.0, round(kelly_pct / 2.0, 2))

    return {
        "direction": "LONG" if is_long else "SHORT",
        "risk_usd": round(risk_usd, 2),
        "stop_distance_pct": round(stop_distance_pct, 2),
        "position_qty": round(qty, 6),
        "notional_usd": round(notional_usd, 2),
        "margin_required_usd": round(margin_required_usd, 2),
        "rr_ratio": round(rr_ratio, 2),
        "potential_profit_usd": round(potential_profit_usd, 2),
        "full_kelly_pct": round(max(0.0, kelly_pct), 2),
        "half_kelly_pct": half_kelly_pct,
    }


def compare_exchange_monthly_fees(
    monthly_volume_usd: float,
    maker_ratio: float,
    exchanges_cfg: Dict[str, Dict[str, Any]],
) -> list:
    """Rank exchanges by lowest total monthly execution cost for a trader's volume & maker/taker mix."""
    maker_share = max(0.0, min(1.0, maker_ratio))
    taker_share = 1.0 - maker_share
    rows = []
    for key, ex in exchanges_cfg.items():
        blended_bps = (maker_share * ex["maker_fee_bps"]) + (taker_share * ex["taker_fee_bps"])
        monthly_cost = round(monthly_volume_usd * (blended_bps / 10000.0), 2)
        annual_cost = round(monthly_cost * 12.0, 2)
        rows.append({
            "exchange_id": key,
            "name": ex["name"],
            "blended_bps": round(blended_bps, 2),
            "monthly_cost_usd": monthly_cost,
            "annual_cost_usd": annual_cost,
            "affiliate_url": ex["affiliate_url"],
        })
    rows.sort(key=lambda r: r["monthly_cost_usd"])
    if rows:
        worst_annual = rows[-1]["annual_cost_usd"]
        for r in rows:
            r["annual_savings_vs_worst"] = round(worst_annual - r["annual_cost_usd"], 2)
    return rows
