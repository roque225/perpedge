"""Automated unit & integration test suite for PerpEdge."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from engine.calculators import (
    funding_rate_to_apr,
    funding_rate_to_8h_pct,
    compute_arbitrage_metrics,
    calculate_liquidation_price,
    calculate_position_size,
    compare_exchange_monthly_fees,
)
from engine.market_data import collect_market_snapshot
from generator.build_site import build_site, DIST_DIR
from bot.alert_engine import dispatch_alerts
from bot.squeeze_engine import dispatch_squeeze_watches, compute_atr, compute_rsi
from bot.content_factory import generate_daily_content_pack
from bot.x_autoposter import build_oauth1_header, compose_tweet, run_x_autoposter
from bot.video_factory import build_video_scenes, generate_ambient_bed_wav
from bot.video_distributor import build_multipart_form, build_video_metadata, distribute_daily_video


class TestCalculators(unittest.TestCase):
    def test_funding_normalization_1h_vs_8h(self):
        # 0.0001 per 8h = 0.01% per 8h -> 10.95% APR
        self.assertAlmostEqual(funding_rate_to_apr(0.0001, 8.0), 10.95, places=2)
        self.assertAlmostEqual(funding_rate_to_8h_pct(0.0001, 8.0), 0.01, places=4)
        # 4h funding (e.g. Gate.io / Bitget / KuCoin HYPE): 0.00005 per 4h -> same 10.95% APR
        self.assertAlmostEqual(funding_rate_to_apr(0.00005, 4.0), 10.95, places=2)
        self.assertAlmostEqual(funding_rate_to_8h_pct(0.00005, 4.0), 0.01, places=4)
        # 1h funding (Hyperliquid / Kraken / dYdX): 0.0000125 per 1h -> same 10.95% APR
        self.assertAlmostEqual(funding_rate_to_apr(0.0000125, 1.0), 10.95, places=2)
        self.assertAlmostEqual(funding_rate_to_8h_pct(0.0000125, 1.0), 0.01, places=4)

    def test_arbitrage_metrics(self):
        res = compute_arbitrage_metrics(
            long_apr=10.0,
            short_apr=50.0,
            long_fee_bps=3.5,
            short_fee_bps=5.5,
            notional_per_leg_usd=10000.0,
            hold_days=30,
        )
        self.assertEqual(res["spread_apr"], 40.0)
        # Round-trip fee = 2*3.5 + 2*5.5 = 18 bps = 0.18% -> $18 on $10k
        self.assertAlmostEqual(res["round_trip_fee_pct"], 0.18, places=4)
        self.assertAlmostEqual(res["total_fee_usd"], 18.0, places=2)
        self.assertGreater(res["net_period_usd"], 300.0)
        self.assertIsNotNone(res["breakeven_hours"])
        self.assertLess(res["breakeven_hours"], 50.0)

    def test_liquidation_price_long_and_short(self):
        long_res = calculate_liquidation_price(
            entry_price=100000.0,
            leverage=10.0,
            side="long",
            mmr=0.005,
            position_notional_usd=10000.0,
            taker_fee_bps=5.0,
        )
        # 10x long should liquidate roughly ~9.5% below entry
        self.assertGreater(long_res["liquidation_price"], 89000.0)
        self.assertLess(long_res["liquidation_price"], 91500.0)

        short_res = calculate_liquidation_price(
            entry_price=100000.0,
            leverage=10.0,
            side="short",
            mmr=0.005,
            position_notional_usd=10000.0,
            taker_fee_bps=5.0,
        )
        self.assertGreater(short_res["liquidation_price"], 108500.0)
        self.assertLess(short_res["liquidation_price"], 111000.0)

    def test_position_size_and_kelly(self):
        res = calculate_position_size(
            account_balance_usd=10000.0,
            risk_pct=1.0,
            entry_price=100.0,
            stop_loss_price=95.0,
            take_profit_price=115.0,
            leverage=5.0,
            win_rate_pct=50.0,
        )
        self.assertEqual(res["direction"], "LONG")
        self.assertAlmostEqual(res["risk_usd"], 100.0)
        self.assertAlmostEqual(res["position_qty"], 20.0)
        self.assertAlmostEqual(res["notional_usd"], 2000.0)
        self.assertAlmostEqual(res["rr_ratio"], 3.0)
        self.assertGreater(res["half_kelly_pct"], 10.0)

    def test_exchange_fee_ranking(self):
        with open(BASE_DIR / "config" / "affiliates.json", "r", encoding="utf-8") as f:
            ex = json.load(f)["exchanges"]
        ranked = compare_exchange_monthly_fees(1_000_000.0, 0.5, ex)
        self.assertEqual(ranked[0]["exchange_id"], "hyperliquid")
        self.assertGreater(ranked[0]["annual_savings_vs_worst"], 0.0)


class TestEndToEndPipeline(unittest.TestCase):
    def test_snapshot_build_alerts_and_content(self):
        snap = collect_market_snapshot(live=False, save=True)
        self.assertEqual(snap["total_coins"], 25)
        self.assertGreater(len(snap["opportunities"]), 20)
        self.assertGreater(snap["top_spread_apr"], 30.0)

        # Build pSEO static site
        with open(BASE_DIR / "config" / "affiliates.json", "r", encoding="utf-8") as f:
            n_ex = len(json.load(f)["exchanges"])
        expected_pages = 2 + (25 * 3) + (n_ex * (n_ex - 1) // 2)
        stats = build_site(snapshot=snap)
        self.assertEqual(stats["pages_generated"], expected_pages)
        self.assertEqual(stats["cards_generated"], 2)

        # Verify critical SEO & product artifacts exist and are valid
        self.assertTrue((DIST_DIR / "index.html").exists())
        self.assertTrue((DIST_DIR / "pro" / "index.html").exists())
        self.assertTrue((DIST_DIR / "funding-rate" / "btc" / "index.html").exists())
        self.assertTrue((DIST_DIR / "liquidation-calculator" / "sol" / "index.html").exists())
        self.assertTrue((DIST_DIR / "position-size-calculator" / "eth" / "index.html").exists())
        self.assertTrue((DIST_DIR / "compare" / "hyperliquid-vs-bybit" / "index.html").exists())
        self.assertTrue((DIST_DIR / "compare" / "hyperliquid-vs-kraken" / "index.html").exists())
        self.assertTrue((DIST_DIR / "compare" / "okx-vs-gateio" / "index.html").exists())
        self.assertTrue((DIST_DIR / "sitemap.xml").exists())
        self.assertTrue((DIST_DIR / "robots.txt").exists())
        self.assertTrue((DIST_DIR / "llms.txt").exists())
        self.assertTrue((DIST_DIR / "cards" / "daily_arb_landscape.svg").exists())
        self.assertTrue((DIST_DIR / "cards" / "daily_arb_vertical.svg").exists())

        sitemap = (DIST_DIR / "sitemap.xml").read_text(encoding="utf-8")
        self.assertEqual(sitemap.count("<url>"), expected_pages)

        svg_land = (DIST_DIR / "cards" / "daily_arb_landscape.svg").read_text(encoding="utf-8")
        self.assertIn("<svg", svg_land)
        self.assertIn("Top Delta-Neutral Funding Rate Spreads", svg_land)

        # Test SQLite alert deduplication, entry/exit specs, EXIT WATCH & anti-flood cap using isolated temp DB
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_db = Path(tmpdir) / "test_state.db"
            first_run = dispatch_alerts(snap, dry_run=True, db_path=tmp_db)
            self.assertEqual(first_run["alerts_triggered"], 6)  # Top 3 pro + Top 3 free cap
            pro_previews = [a["preview"] for a in first_run["alerts"] if a["tier"] == "pro"]
            self.assertIn("Entry Price Basis:", pro_previews[0])
            self.assertIn("Exit Rule:", pro_previews[0])

            second_run = dispatch_alerts(snap, dry_run=True, db_path=tmp_db)
            self.assertGreaterEqual(second_run["dedup_skipped"], 6)
            first_keys = {(a["tier"], a["symbol"]) for a in first_run["alerts"]}
            second_keys = {(a["tier"], a["symbol"]) for a in second_run["alerts"]}
            self.assertTrue(first_keys.isdisjoint(second_keys))

            # Simulate spread compression on first tracked VIP symbol -> must trigger 1 EXIT WATCH
            watched_sym = first_run["alerts"][0]["symbol"]
            compressed_snap = json.loads(json.dumps(snap))
            for vdata in compressed_snap["markets"][watched_sym]["venues"].values():
                vdata["apr"] = 5.0
            exit_run = dispatch_alerts(compressed_snap, dry_run=True, db_path=tmp_db)
            self.assertGreaterEqual(exit_run["exit_watches_triggered"], 1)
            self.assertTrue(any(e["symbol"] == watched_sym and "EXIT WATCH" in e["preview"] for e in exit_run["exit_alerts"]))

        # Test daily social content factory (x_thread, shorts_script, captions_and_launch, newsletter)
        content = generate_daily_content_pack(snap, send_newsletter=False)
        self.assertEqual(len(content["files"]), 4)
        for fp in content["files"]:
            self.assertTrue(Path(fp).exists())
            self.assertGreater(Path(fp).stat().st_size, 300)

        # Test video factory scene generation & copyright-free synth audio bed
        with open(BASE_DIR / "config" / "site.json", "r", encoding="utf-8") as f:
            site_cfg = json.load(f)
        scenes = build_video_scenes(snap, site_cfg)
        self.assertEqual(len(scenes), 4)
        with tempfile.TemporaryDirectory() as tmpdir:
            wav_p = generate_ambient_bed_wav(Path(tmpdir) / "bed.wav", 2.0)
            self.assertTrue(wav_p.exists())
            self.assertGreater(wav_p.stat().st_size, 40000)

    def test_digital_kit_cli(self):
        kit_path = BASE_DIR / "digital_kit" / "perp_risk_toolkit.py"
        res = subprocess.run(
            [sys.executable, str(kit_path), "monte-carlo", "--win-rate", "50", "--rr", "2.0", "--risk-pct", "1.0", "--trades", "100", "--runs", "200"],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("PerpEdge Monte Carlo Risk Simulation", res.stdout)
        self.assertIn("Half-Kelly", res.stdout)

    def test_x_autoposter_oauth_styles_and_cooldown(self):
        # Deterministic OAuth 1.0a header check
        hdr = build_oauth1_header(
            method="POST",
            url="https://api.x.com/2/tweets",
            consumer_key="ck",
            consumer_secret="cs",
            access_token="at",
            access_token_secret="as",
            nonce="fixednonce123",
            timestamp="1700000000",
        )
        self.assertTrue(hdr.startswith("OAuth "))
        self.assertIn('oauth_signature_method="HMAC-SHA1"', hdr)
        self.assertIn('oauth_signature="', hdr)

        snap = collect_market_snapshot(live=False, save=False)
        with open(BASE_DIR / "config" / "site.json", "r", encoding="utf-8") as f:
            site_cfg = json.load(f)

        # Verify all 3 rotating tweet formats fit <= 280 chars and contain real domain
        for style_i in range(3):
            tw = compose_tweet(snap, site_cfg, style_index=style_i)
            self.assertGreater(len(tw), 50)
            self.assertLessEqual(len(tw), 280)
            self.assertIn(site_cfg["domain"], tw)

        # Verify SQLite 10-hour cooldown deduplication
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_db = Path(tmpdir) / "x_state.db"
            r1 = run_x_autoposter(snap, dry_run=True, min_hours=10, db_path=tmp_db)
            self.assertEqual(r1["status"], "dry_run")
            self.assertIn(site_cfg["domain"], r1["text"])
            r2 = run_x_autoposter(snap, dry_run=True, min_hours=10, db_path=tmp_db)
            self.assertEqual(r2["status"], "cooldown_skipped")

    def test_video_distributor_multipart_and_cooldown(self):
        snap = collect_market_snapshot(live=False, save=False)
        with open(BASE_DIR / "config" / "site.json", "r", encoding="utf-8") as f:
            site_cfg = json.load(f)

        meta = build_video_metadata(snap, site_cfg, mode="funding_arb")
        self.assertEqual(meta["mode"], "funding_arb")
        self.assertLessEqual(len(meta["title"]), 95)
        self.assertLessEqual(len(meta["telegram_caption"]), 1024)
        self.assertNotIn("#shorts", meta["title"].lower())
        self.assertIn("#shorts", meta["description"].lower())

        # Also test alternating 4H Quant Squeeze video mode scenes & metadata
        sq_snap = json.loads(json.dumps(snap))
        sq_snap["squeeze_setups"] = [{
            "symbol": "PEPE",
            "slug": "pepe",
            "direction": "SHORT_SQUEEZE",
            "bias_label": "Short Squeeze Watch (Contrarian Bullish)",
            "score": 92,
            "mean_apr": -35.9,
            "neg_venues": 7,
            "pos_venues": 0,
            "total_venues": 8,
            "crowding_text": "Avg -35.9% APR (7/8 venues negative · min -80.9%)",
            "ref_price": 0.00000385,
            "invalidation": 0.00000368,
            "target_1": 0.00000410,
            "target_2": 0.00000427,
            "risk_pct": 4.4,
            "t1_pct": 6.6,
            "t2_pct": 11.0,
            "rsi_4h": 43.0,
            "atr_pct": 2.9,
            "range_pos_pct": 3.5,
        }]
        sq_scenes = build_video_scenes(sq_snap, site_cfg, mode="squeeze")
        self.assertEqual(len(sq_scenes), 4)
        self.assertEqual(sq_scenes[1]["id"], "squeeze_ladder")
        sq_meta = build_video_metadata(sq_snap, site_cfg, mode="squeeze")
        self.assertEqual(sq_meta["mode"], "squeeze")
        self.assertIn("7/8 Exchanges Are Crowded Short", sq_meta["title"])
        self.assertNotIn("#shorts", sq_meta["title"].lower())

        body, ctype = build_multipart_form({"title": meta["title"]}, "video", "test.mp4", b"FAKE_MP4_BYTES")
        self.assertIn("multipart/form-data; boundary=", ctype)
        self.assertIn(b'name="video"; filename="test.mp4"', body)
        self.assertIn(b"FAKE_MP4_BYTES", body)

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_mp4 = Path(tmpdir) / "daily_short.mp4"
            tmp_mp4.write_bytes(b"FAKE_MP4_BYTES")
            tmp_db = Path(tmpdir) / "vid_state.db"
            d1 = distribute_daily_video(snap, tmp_mp4, dry_run=True, min_hours=22, db_path=tmp_db)
            self.assertEqual(d1["make_status"], "dry_run")
            self.assertEqual(d1["telegram_status"], "dry_run")
            d2 = distribute_daily_video(snap, tmp_mp4, dry_run=True, min_hours=22, db_path=tmp_db)
            self.assertEqual(d2["make_status"], "cooldown_skipped")
            self.assertEqual(d2["telegram_status"], "cooldown_skipped")

    def test_quant_squeeze_watch_and_outcome_tracking(self):
        # Synthetic downtrending 4H candles (oversold RSI + valid ATR) with extreme negative funding
        base_ts = 1_700_000_000_000
        candles = []
        px = 100.0
        for i in range(25):
            o = px
            c = px - 0.8 if i < 24 else px + 0.5  # Coiled downtrend + latest bounce
            h = max(o, c) + 0.6
            l = min(o, c) - 0.6
            candles.append({"t": base_ts + i * 14_400_000, "o": o, "h": h, "l": l, "c": c})
            px = c

        self.assertGreater(compute_atr(candles), 1.0)
        self.assertLess(compute_rsi([c["c"] for c in candles]), 40.0)

        synth_snap = {
            "generated_at_utc": "2026-12-22T12:00:00Z",
            "markets": {
                "INJ": {
                    "mark_price": candles[-1]["c"],
                    "venues": {
                        "kraken": {"apr": -55.0, "rate_8h_pct": -0.05, "interval_h": 1},
                        "hyperliquid": {"apr": -28.0, "rate_8h_pct": -0.025, "interval_h": 1},
                        "okx": {"apr": -18.0, "rate_8h_pct": -0.016, "interval_h": 8},
                    },
                }
            },
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_db = Path(tmpdir) / "sq_state.db"
            r1 = dispatch_squeeze_watches(
                synth_snap, live=False, dry_run=True, db_path=tmp_db, candles_override={"INJ": candles}
            )
            self.assertEqual(r1["candidates_scored"], 1)
            self.assertEqual(r1["squeezes_triggered"], 2)  # 1 VIP + 1 Free teaser
            vip_msg = [a["preview"] for a in r1["alerts"] if a["tier"] == "pro"][0]
            self.assertIn("Short Squeeze Watch", vip_msg)
            self.assertIn("Invalidation Ref:", vip_msg)
            self.assertIn("Target 1 (1.5R):", vip_msg)
            self.assertIn("not financial advice", vip_msg.lower())

            # Re-run within 12h cooldown -> no duplicate alerts
            r2 = dispatch_squeeze_watches(
                synth_snap, live=False, dry_run=True, db_path=tmp_db, candles_override={"INJ": candles}
            )
            self.assertEqual(r2["squeezes_triggered"], 0)

            # Simulate future candle hitting Target 1 (1.5R) -> must emit T1 outcome alert
            t1_px = r1["setups"][0]["target_1"]
            future_ts = int(4_000_000_000_000)
            hit_candles = list(candles) + [
                {"t": future_ts, "o": candles[-1]["c"], "h": t1_px + 0.5, "l": candles[-1]["c"], "c": t1_px + 0.2}
            ]
            r3 = dispatch_squeeze_watches(
                synth_snap, live=False, dry_run=True, db_path=tmp_db, candles_override={"INJ": hit_candles}
            )
            self.assertEqual(r3["outcomes_triggered"], 1)
            self.assertEqual(r3["outcomes"][0]["outcome"], "T1")
            self.assertIn("TARGET 1 (1.5R) REACHED", r3["outcomes"][0]["preview"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
