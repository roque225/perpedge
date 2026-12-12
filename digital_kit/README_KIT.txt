PerpEdge Quant Risk & Funding Scanner Toolkit (v1.0)
====================================================

Thank you for purchasing the PerpEdge Quant Risk & Funding Scanner Toolkit!

Requirements:
- Python 3.9+ (Zero third-party packages required — runs out of the box on macOS, Linux, and Windows)

Quick Start Commands:
1) Scan LIVE Cross-Exchange Perpetual Funding Arbitrage Spreads (Hyperliquid, Bybit, Binance):
   python3 perp_risk_toolkit.py scan --min-apr 15

2) Run a 2,000-Path Monte Carlo Drawdown & Risk-of-Ruin Simulation:
   python3 perp_risk_toolkit.py monte-carlo --win-rate 48 --rr 2.2 --risk-pct 1.5 --trades 200

3) Calculate Exact Perpetual Position Size, Margin Required & R-Multiple:
   python3 perp_risk_toolkit.py size --balance 10000 --risk-pct 1.5 --entry 220 --stop 211 --tp 245 --lev 5

Disclaimer:
For informational and quantitative risk-modeling purposes only. Not financial advice.
