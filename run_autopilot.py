#!/usr/bin/env python3
"""PerpEdge Master Autopilot Runner.

Single command to run the entire automated digital income pipeline:
1. Fetch live cross-exchange funding rates across 9 CEX & DEX venues (Hyperliquid, OKX, Kraken, Gate.io, Bitget, KuCoin, dYdX, Bybit, Binance)
2. Build 110+ programmatic SEO pages, JSON feed, sitemap.xml, llms.txt & SVG visual cards
3. Dispatch deduplicated Telegram & Discord arbitrage alerts
4. Generate daily X thread, YouTube Shorts script, and HTML email newsletter

Examples:
    python3 run_autopilot.py --all --offline
    python3 run_autopilot.py --all --live
    python3 run_autopilot.py --serve --port 8080
"""

import argparse
import functools
import http.server
import json
import socketserver
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from engine.market_data import collect_market_snapshot, DATA_OUT_PATH
from generator.build_site import build_site, DIST_DIR
from bot.alert_engine import dispatch_alerts
from bot.squeeze_engine import dispatch_squeeze_watches, scan_squeeze_setups
from bot.content_factory import generate_daily_content_pack
from bot.x_autoposter import run_x_autoposter
from bot.video_factory import render_vertical_mp4
from bot.video_distributor import distribute_daily_video


def serve_dist(port: int) -> None:
    if not (DIST_DIR / "index.html").exists():
        print("dist/ not found — running initial site build...")
        snap = collect_market_snapshot(live=False, save=True)
        build_site(snapshot=snap)

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(DIST_DIR))
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", port), handler) as httpd:
        print(f"\nPerpEdge live preview running at: http://127.0.0.1:{port}/")
        print("Tip: Try Pro unlock demo key: PE-PRO-DEMO01")
        print("Press Ctrl+C to stop.\n")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServer stopped.")


def main() -> None:
    parser = argparse.ArgumentParser(description="PerpEdge Automated Digital Income Engine")
    parser.add_argument("--all", action="store_true", help="Run full pipeline (fetch, build, alerts, content)")
    parser.add_argument("--live", action="store_true", help="Attempt live exchange API fetch (default falls back gracefully)")
    parser.add_argument("--offline", action="store_true", help="Use local seed snapshot without network calls")
    parser.add_argument("--dry-run-alerts", action="store_true", help="Do not send external Telegram/Discord requests")
    parser.add_argument("--send-newsletter", action="store_true", help="Send HTML digest via Resend if configured")
    parser.add_argument("--render-video", action="store_true", help="Render 1080x1920 vertical MP4 Short (requires ffmpeg + pillow)")
    parser.add_argument("--force-video", action="store_true", help="Bypass 22h (1x/day) cooldown when distributing video (manual test)")
    parser.add_argument("--skip-video-send", action="store_true", help="Render MP4 without immediately calling video_distributor")
    parser.add_argument("--serve", action="store_true", help="Serve built dist/ folder locally for preview")
    parser.add_argument("--port", type=int, default=8080, help="Local preview port (default: 8080)")
    args = parser.parse_args()

    if args.serve and not args.all:
        serve_dist(args.port)
        return

    use_live = args.live and not args.offline
    print(f"[1/5] Collecting perpetual funding market data (live={use_live})...")
    snapshot = collect_market_snapshot(live=use_live, save=True)
    print(
        f"      Source: {snapshot['source']} | Live venues ({len(snapshot.get('live_venues', []))}): {snapshot.get('live_venues', [])} | "
        f"Coins: {snapshot['total_coins']} | Top Spread: +{snapshot['top_spread_apr']:.2f}% APR"
    )
    if snapshot.get("venue_errors"):
        print(f"      Venue errors (non-fatal): {snapshot['venue_errors']}")

    # Pre-scan live 4H Quant Squeeze setups once so homepage, funding.json, alerts & video all share them
    sq_candles = None
    if use_live:
        sq_setups, sq_candles = scan_squeeze_setups(snapshot, live=True)
        snapshot["squeeze_setups"] = sq_setups
        DATA_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(DATA_OUT_PATH, "w", encoding="utf-8") as f:
            json.dump(snapshot, f, indent=2)

    print("[2/5] Building programmatic SEO site + SVG social cards...")
    build_stats = build_site(snapshot=snapshot)
    print(
        f"      Generated {build_stats['pages_generated']} HTML pages + "
        f"{build_stats['cards_generated']} SVG cards in {build_stats['dist_dir']}"
    )

    print("[3/5] Running automated alert engine (Funding Arb + 4H Quant Squeeze Watch)...")
    alert_stats = dispatch_alerts(snapshot=snapshot, dry_run=(args.dry_run_alerts or args.offline))
    print(
        f"      Funding Arb -> Triggered: {alert_stats['alerts_triggered']} alerts | "
        f"Exit watches: {alert_stats.get('exit_watches_triggered', 0)} | "
        f"Cooldown-skipped: {alert_stats['dedup_skipped']}"
    )
    sq_stats = dispatch_squeeze_watches(
        snapshot=snapshot,
        live=use_live,
        dry_run=(args.dry_run_alerts or args.offline),
        candles_override=sq_candles,
    )
    print(
        f"      Quant Squeeze -> Scored: {sq_stats['candidates_scored']} | "
        f"Triggered: {sq_stats['squeezes_triggered']} | "
        f"Outcomes: {sq_stats['outcomes_triggered']}"
    )

    print("[4/5] Generating daily social content & newsletter pack...")
    content_stats = generate_daily_content_pack(snapshot=snapshot, send_newsletter=args.send_newsletter)
    print(f"      Pack saved to: {content_stats['output_dir']}")
    for fpath in content_stats["files"]:
        print(f"      - {fpath}")

    print("[5/5] Running X (Twitter) auto-poster (10h cooldown)...")
    x_stats = run_x_autoposter(snapshot=snapshot, dry_run=(args.dry_run_alerts or args.offline))
    print(f"      Status: {x_stats['status']} | Posted: {x_stats['posted']}" + (f" | Tweet ID: {x_stats['tweet_id']}" if x_stats.get("tweet_id") else ""))

    if args.render_video:
        print("[6/7] Rendering 1080x1920 vertical MP4 Short (TikTok / Reels / YouTube Shorts)...")
        with open(BASE_DIR / "config" / "site.json", "r", encoding="utf-8") as f:
            site_cfg = json.load(f)
        mp4_path = Path(content_stats["output_dir"]) / "daily_short.mp4"
        v_stats = render_vertical_mp4(snapshot, site_cfg, mp4_path)
        print(f"      Video status: {v_stats['status']} | Rendered: {v_stats['rendered']}" + (f" | {v_stats.get('duration_sec')}s ({v_stats.get('size_kb')} KB) -> {v_stats.get('path')}" if v_stats.get("rendered") else ""))
        if v_stats.get("rendered") and not args.skip_video_send:
            print("[7/7] Distributing Short video (Make.com Webhook + Telegram, 1x/day · 22h cooldown)...")
            dist_stats = distribute_daily_video(
                snapshot=snapshot,
                video_path=mp4_path,
                dry_run=(args.dry_run_alerts or args.offline),
                min_hours=(0 if args.force_video else 22),
            )
            print(f"      Make.com: {dist_stats['make_status']} | Telegram Video: {dist_stats['telegram_status']}")

    if args.serve:
        serve_dist(args.port)


if __name__ == "__main__":
    main()
