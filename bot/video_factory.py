"""Automated 1080x1920 Vertical MP4 Video Factory for TikTok, Instagram Reels & YouTube Shorts.

Renders broadcast-grade dark quant-terminal vertical videos directly from live perpetual
funding arbitrage data:
- Neural English studio voiceover via edge-tts (100% free, no API keys)
- Procedural copyright-free ambient synth pulse audio bed (pure Python stdlib)
- 4 dynamically timed, animated 1080x1920 scenes rendered via Pillow and piped to FFmpeg
- Safe UI margins respecting TikTok, Instagram Reels, and YouTube Shorts overlays

Runs automatically on GitHub Actions (ubuntu-latest with preinstalled ffmpeg + pillow + edge-tts).
"""

import asyncio
import json
import math
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional

from engine.market_data import BASE_DIR

VIDEO_W = 1080
VIDEO_H = 1920
FPS = 20
VOICE_NAME = "en-US-AndrewNeural"  # Crisp, confident American male narrator


def build_video_scenes(snapshot: Dict[str, Any], site_cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Build 4 high-retention, data-backed narration & visual scenes from live funding spreads."""
    opps = snapshot.get("opportunities", [])
    if len(opps) < 3:
        raise ValueError("Need at least 3 opportunities to build vertical video")

    top1, top2, top3 = opps[0], opps[1], opps[2]
    be_hours = top1.get("breakeven_hours") or 24.0
    net_30d = top1.get("net_period_usd") or 0.0
    tg_handle = site_cfg.get("telegram_channel", "https://t.me/PerpEdgeLive").replace("https://", "")

    return [
        {
            "id": "hook",
            "narration": (
                f"Right now, perp traders are leaving over {top1['spread_apr']:.0f} percent "
                f"annualized funding on the table on {top1['symbol']}. "
                f"Here are today's top 3 market neutral crypto spreads."
            ),
            "eyebrow": "LIVE PERP FUNDING RADAR",
            "big_metric": f"+{top1['spread_apr']:.1f}% APR",
            "headline": f"${top1['symbol']} Cross-Exchange Spread",
            "subtext": f"Long {top1['long_venue_name']} vs Short {top1['short_venue_name']}",
            "subtitle": f"{top1['symbol']} funding spread just hit +{top1['spread_apr']:.1f}% APR",
        },
        {
            "id": "leaderboard",
            "narration": (
                f"Number one: {top1['symbol']} at plus {top1['spread_apr']:.1f} percent, "
                f"long {top1['long_venue_name']} and short {top1['short_venue_name']}. "
                f"Number two: {top2['symbol']} at plus {top2['spread_apr']:.1f} percent. "
                f"And number three: {top3['symbol']} at plus {top3['spread_apr']:.1f} percent annualized."
            ),
            "eyebrow": f"TOP 3 LIVE SPREADS · {snapshot['generated_at_utc'][:10]}",
            "rows": [top1, top2, top3],
            "subtitle": f"#1 {top1['symbol']} +{top1['spread_apr']:.1f}%  |  #2 {top2['symbol']} +{top2['spread_apr']:.1f}%  |  #3 {top3['symbol']} +{top3['spread_apr']:.1f}%",
        },
        {
            "id": "catch",
            "narration": (
                f"Wait — here is the catch most people ignore. "
                f"On {top1['symbol']}, round trip trading fees take {be_hours:.0f} hours of funding "
                f"just to break even, and rates can flip fast. Always cap leverage at 2 to 3x max."
            ),
            "eyebrow": "THE CATCH NOBODY TELLS YOU",
            "metric_label": "FEE BREAK-EVEN TIME",
            "big_metric": f"{be_hours:.1f} HOURS",
            "bullets": [
                f"Round-trip taker fees: {top1['round_trip_fee_pct']:.2f}% across both legs",
                f"Est. 30d net ($10k/leg): {'+' if net_30d >= 0 else '-'}${abs(net_30d):,.0f} if spread holds",
                "Risk rule: Never exceed 2x–3x leverage per leg",
            ],
            "subtitle": f"Check fee break-even ({be_hours:.0f}h) & keep leverage <= 3x",
        },
        {
            "id": "cta",
            "narration": (
                "Want these spreads tracked live across Hyperliquid, Binance, Bybit, and OKX? "
                "Grab the free screener and Telegram alert channel in our bio. Not financial advice."
            ),
            "eyebrow": "100% FREE LIVE TRACKER",
            "headline": "Track All 25 Perp Pairs Live",
            "cta_primary": "LINK IN BIO → PERPEDGE",
            "cta_secondary": f"Free Alerts: {tg_handle}",
            "disclaimer": "Informational analytics only · Not financial advice",
            "subtitle": f"Free Live Screener in Bio · Telegram: {tg_handle}",
        },
    ]


def generate_ambient_bed_wav(out_path: Path, duration_sec: float, sample_rate: int = 24000) -> Path:
    """Synthesize a clean, subtle, 100% copyright-free dark fintech ambient pulse WAV."""
    n_samples = int(max(1.0, duration_sec) * sample_rate)
    # Soft dark minor chord drone (A1 55Hz + E2 82.4Hz + C3 130.8Hz) with subtle 120 BPM pulse
    with wave.open(str(out_path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(n_samples):
            t = i / sample_rate
            # Smooth fade in/out
            env = min(1.0, t / 0.8) * min(1.0, max(0.0, (duration_sec - t) / 1.0))
            beat = 0.65 + 0.35 * math.sin(2.0 * math.pi * 2.0 * t)  # 120 BPM gentle pulse
            s = (
                0.50 * math.sin(2.0 * math.pi * 55.0 * t)
                + 0.30 * math.sin(2.0 * math.pi * 82.41 * t)
                + 0.20 * math.sin(2.0 * math.pi * 130.81 * t)
            )
            val = int(max(-32767, min(32767, s * beat * env * 1900)))
            frames.extend(struct.pack("<h", val))
        wf.writeframes(bytes(frames))
    return out_path


def _probe_duration(media_path: Path) -> float:
    res = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return max(2.5, float(res.stdout.strip()))


async def _synthesize_edge_tts_async(text: str, out_mp3: Path, voice: str = VOICE_NAME) -> None:
    import edge_tts

    comm = edge_tts.Communicate(text=text, voice=voice, rate="+8%")
    await comm.save(str(out_mp3))


def _synthesize_one_scene(text: str, mp3_path: Path) -> bool:
    """Try edge-tts first (neural studio voice), then fall back cleanly to gTTS."""
    try:
        import edge_tts  # noqa: F401
        asyncio.run(_synthesize_edge_tts_async(text, mp3_path))
        if mp3_path.exists() and mp3_path.stat().st_size > 1000:
            return True
    except Exception as exc:
        print(f"      [video_factory] edge-tts unavailable ({str(exc)[:80]}), trying gTTS...")

    try:
        from gtts import gTTS
        tts = gTTS(text=text, lang="en", tld="com", slow=False)
        raw_mp3 = mp3_path.with_suffix(".raw.mp3")
        tts.save(str(raw_mp3))
        # Speed up gTTS slightly (+12%) for crisp, punchy Shorts pacing
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_mp3), "-af", "atempo=1.12", str(mp3_path)],
            capture_output=True,
            check=True,
        )
        if mp3_path.exists() and mp3_path.stat().st_size > 1000:
            return True
    except Exception as exc:
        print(f"      [video_factory] gTTS unavailable ({str(exc)[:80]})")
    return False


def _synthesize_scene_audio(scenes: List[Dict[str, Any]], tmp_dir: Path) -> Tuple[List[float], Optional[Path]]:
    """Generate per-scene English voiceovers (edge-tts -> gTTS -> ambient fallback)."""
    durations: List[float] = []
    audio_parts: List[Path] = []
    tts_ok = True

    for idx, sc in enumerate(scenes):
        mp3_path = tmp_dir / f"scene_{idx}.mp3"
        if _synthesize_one_scene(sc["narration"], mp3_path):
            try:
                dur = _probe_duration(mp3_path)
                padded = tmp_dir / f"scene_{idx}_pad.wav"
                subprocess.run(
                    [
                        "ffmpeg",
                        "-y",
                        "-loglevel",
                        "error",
                        "-i",
                        str(mp3_path),
                        "-af",
                        "apad=pad_dur=0.35",
                        "-ar",
                        "24000",
                        "-ac",
                        "1",
                        str(padded),
                    ],
                    capture_output=True,
                    check=True,
                )
                audio_parts.append(padded)
                durations.append(dur + 0.35)
            except Exception as exc:
                print(f"      [video_factory] audio pad failed on scene {idx}: {exc}")
                tts_ok = False
                break
        else:
            tts_ok = False
            break

    if not tts_ok or len(audio_parts) != len(scenes):
        durations = [5.0, 9.5, 7.5, 6.0]
        bed = generate_ambient_bed_wav(tmp_dir / "bed_only.wav", sum(durations))
        return durations, bed

    # Concatenate voice parts cleanly (re-encode PCM WAV to guarantee valid single header)
    concat_list = tmp_dir / "concat.txt"
    concat_list.write_text("\n".join(f"file '{p}'" for p in audio_parts), encoding="utf-8")
    voice_wav = tmp_dir / "voice_full.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-ar", "24000", "-ac", "1", str(voice_wav)],
        capture_output=True,
        check=True,
    )

    total_dur = sum(durations)
    bed_wav = generate_ambient_bed_wav(tmp_dir / "ambient_bed.wav", total_dur)
    mixed_aac = tmp_dir / "mixed_audio.m4a"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(voice_wav),
            "-i",
            str(bed_wav),
            "-filter_complex",
            "[0:a]volume=1.15[v];[1:a]volume=0.35[b];[v][b]amix=inputs=2:duration=first:dropout_transition=1:normalize=0[a]",
            "-map",
            "[a]",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            str(mixed_aac),
        ],
        capture_output=True,
        check=True,
    )
    return durations, mixed_aac


def _find_font(bold: bool = True, mono: bool = False) -> Optional[str]:
    candidates = []
    if mono:
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
            "/System/Library/Fonts/Menlo.ttc",
        ]
    elif bold:
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/ubuntu/Ubuntu-B.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ]
    else:
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ]
    for p in candidates:
        if Path(p).exists():
            return p
    return None


def _ease_out(x: float) -> float:
    c = max(0.0, min(1.0, x))
    return 1.0 - ((1.0 - c) ** 3)


def _wrap_text(draw, text: str, font, max_w: int) -> List[str]:
    words = text.split()
    lines = []
    cur = ""
    for w in words:
        trial = f"{cur} {w}".strip()
        bbox = draw.textbbox((0, 0), trial, font=font)
        if (bbox[2] - bbox[0]) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render_vertical_mp4(snapshot: Dict[str, Any], site_cfg: Dict[str, Any], out_mp4: Path) -> Dict[str, Any]:
    """Render complete 1080x1920 vertical MP4 Short with neural voiceover and animated graphics."""
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        return {"rendered": False, "status": "ffmpeg_not_installed", "path": None}

    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return {"rendered": False, "status": "pillow_not_installed", "path": None}

    scenes = build_video_scenes(snapshot, site_cfg)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp_str:
        tmp_dir = Path(tmp_str)
        durations, audio_path = _synthesize_scene_audio(scenes, tmp_dir)
        total_dur = sum(durations)

        # Load sharp fonts
        bold_path = _find_font(bold=True)
        reg_path = _find_font(bold=False) or bold_path
        mono_path = _find_font(mono=True) or bold_path

        def fnt(path, size):
            return ImageFont.truetype(path, size) if path else ImageFont.load_default()

        f_eyebrow = fnt(mono_path, 30)
        f_huge = fnt(mono_path, 118)
        f_title = fnt(bold_path, 66)
        f_sub = fnt(reg_path, 40)
        f_card_sym = fnt(bold_path, 48)
        f_card_apr = fnt(mono_path, 52)
        f_pill = fnt(mono_path, 24)
        f_bullet = fnt(reg_path, 36)
        f_caption = fnt(bold_path, 38)
        f_brand = fnt(bold_path, 34)

        # Pre-render static obsidian dark quant terminal background with subtle emerald/cyan glows
        bg_base = Image.new("RGB", (VIDEO_W, VIDEO_H), (6, 10, 19))
        bg_draw = ImageDraw.Draw(bg_base)
        for r in range(380, 0, -10):
            alpha = int(18 * (1.0 - r / 380.0))
            bg_draw.ellipse((680 - r, 240 - r, 680 + r, 240 + r), fill=(6, 10 + alpha * 2, 19 + alpha))
        for r in range(340, 0, -10):
            alpha = int(14 * (1.0 - r / 340.0))
            bg_draw.ellipse((200 - r, 1580 - r, 200 + r, 1580 + r), fill=(6, 10 + alpha, 19 + alpha * 2))
        # Subtle grid lines
        for gx in range(0, VIDEO_W, 120):
            bg_draw.line([(gx, 0), (gx, VIDEO_H)], fill=(14, 22, 38), width=1)
        for gy in range(0, VIDEO_H, 120):
            bg_draw.line([(0, gy), (VIDEO_W, gy)], fill=(14, 22, 38), width=1)

        # Start ffmpeg receiving raw RGB24 frames over stdin (stderr to file prevents any pipe deadlock)
        stderr_log = tmp_dir / "ffmpeg_err.log"
        ffmpeg_cmd = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{VIDEO_W}x{VIDEO_H}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-i",
            str(audio_path),
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "21",
            "-pix_fmt",
            "yuv420p",
            "-profile:v",
            "high",
            "-movflags",
            "+faststart",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            str(out_mp4),
        ]
        err_fh = open(stderr_log, "wb")
        proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err_fh)

        global_frame = 0
        total_frames = int(round(total_dur * FPS))
        brand = site_cfg["brand_name"].upper()

        for sc_idx, (sc, dur) in enumerate(zip(scenes, durations)):
            n_frames = max(1, int(round(dur * FPS)))
            for f_idx in range(n_frames):
                p = f_idx / max(1, n_frames - 1)  # 0.0 -> 1.0 progress inside scene
                t_sec = f_idx / FPS
                anim = _ease_out(min(1.0, t_sec / 0.65))

                img = bg_base.copy()
                d = ImageDraw.Draw(img)

                # Top progress bar & brand header (safe below top notch y=130)
                prog_w = int((global_frame / max(1, total_frames)) * (VIDEO_W - 140))
                d.rounded_rectangle((70, 125, VIDEO_W - 70, 137), radius=6, fill=(30, 41, 59))
                if prog_w > 8:
                    d.rounded_rectangle((70, 125, 70 + prog_w, 137), radius=6, fill=(16, 185, 129))

                d.rounded_rectangle((70, 168, 132, 230), radius=14, fill=(16, 185, 129))
                d.text((84, 181), "PE", fill=(4, 16, 25), font=f_brand)
                d.text((150, 180), brand, fill=(241, 245, 249), font=f_brand)
                d.rounded_rectangle((VIDEO_W - 260, 174, VIDEO_W - 70, 224), radius=24, fill=(6, 78, 59), outline=(16, 185, 129), width=2)
                d.text((VIDEO_W - 230, 184), "LIVE DATA", fill=(167, 243, 208), font=f_pill)

                # Eyebrow pill
                ey = sc["eyebrow"]
                ew = d.textbbox((0, 0), ey, font=f_eyebrow)[2]
                ex0 = (VIDEO_W - ew - 56) // 2
                d.rounded_rectangle((ex0, 310, ex0 + ew + 56, 374), radius=32, fill=(13, 25, 45), outline=(6, 182, 212), width=2)
                d.text((ex0 + 28, 326), ey, fill=(34, 211, 238), font=f_eyebrow)

                # Scene-specific kinetic body (center safe zone y=420..1380)
                sid = sc["id"]
                if sid == "hook":
                    y_off = int((1.0 - anim) * 45)
                    # Big glowing APR card
                    d.rounded_rectangle((72, 460 + y_off, VIDEO_W - 72, 920 + y_off), radius=34, fill=(12, 21, 38), outline=(16, 185, 129), width=4)
                    m_txt = sc["big_metric"]
                    mw = d.textbbox((0, 0), m_txt, font=f_huge)[2]
                    d.text(((VIDEO_W - mw) // 2, 535 + y_off), m_txt, fill=(52, 211, 153), font=f_huge)

                    h_lines = _wrap_text(d, sc["headline"], f_title, VIDEO_W - 200)
                    hy = 700 + y_off
                    for hl in h_lines:
                        hw = d.textbbox((0, 0), hl, font=f_title)[2]
                        d.text(((VIDEO_W - hw) // 2, hy), hl, fill=(248, 250, 252), font=f_title)
                        hy += 76

                    sub_lines = _wrap_text(d, sc["subtext"], f_sub, VIDEO_W - 180)
                    sy = 1000
                    for sl in sub_lines:
                        sw = d.textbbox((0, 0), sl, font=f_sub)[2]
                        d.text(((VIDEO_W - sw) // 2, sy), sl, fill=(148, 163, 184), font=f_sub)
                        sy += 56

                elif sid == "leaderboard":
                    rows = sc["rows"]
                    max_apr = max([r["spread_apr"] for r in rows] + [1.0])
                    cy = 440
                    for r_idx, opp in enumerate(rows):
                        # Staggered reveal per row
                        row_t = max(0.0, t_sec - (r_idx * 0.45))
                        r_anim = _ease_out(min(1.0, row_t / 0.55))
                        if r_anim <= 0.01:
                            cy += 305
                            continue
                        x_shift = int((1.0 - r_anim) * 120)
                        is_active = (r_idx == min(2, int(p * 3.1)))
                        border_col = (16, 185, 129) if is_active else (30, 41, 59)
                        b_width = 4 if is_active else 2

                        d.rounded_rectangle((70 + x_shift, cy, VIDEO_W - 70 + x_shift, cy + 275), radius=28, fill=(13, 21, 38), outline=border_col, width=b_width)
                        d.text((106 + x_shift, cy + 28), f"#{r_idx + 1}  {opp['symbol']}-PERP", fill=(248, 250, 252), font=f_card_sym)
                        apr_txt = f"+{opp['spread_apr']:.1f}%"
                        aw = d.textbbox((0, 0), apr_txt, font=f_card_apr)[2]
                        d.text((VIDEO_W - 106 - aw + x_shift, cy + 24), apr_txt, fill=(52, 211, 153), font=f_card_apr)

                        # Long / Short pills (full clean text, zero clipping)
                        long_lbl = f"LONG {opp['long_venue_name'].split()[0]} ({opp['long_apr']:+.0f}%)"
                        short_lbl = f"SHORT {opp['short_venue_name'].split()[0]} ({opp['short_apr']:+.0f}%)"
                        d.rounded_rectangle((102 + x_shift, cy + 112, 524 + x_shift, cy + 174), radius=14, fill=(6, 78, 59), outline=(16, 185, 129), width=2)
                        d.text((120 + x_shift, cy + 129), long_lbl, fill=(167, 243, 208), font=f_pill)
                        d.rounded_rectangle((542 + x_shift, cy + 112, VIDEO_W - 102 + x_shift, cy + 174), radius=14, fill=(76, 5, 25), outline=(244, 63, 94), width=2)
                        d.text((560 + x_shift, cy + 129), short_lbl, fill=(254, 205, 211), font=f_pill)

                        # Animated strength bar
                        bar_max = VIDEO_W - 212
                        bar_fill = int(max(30, (opp["spread_apr"] / max_apr) * bar_max * r_anim))
                        d.rounded_rectangle((106 + x_shift, cy + 206, 106 + bar_max + x_shift, cy + 232), radius=13, fill=(30, 41, 59))
                        d.rounded_rectangle((106 + x_shift, cy + 206, 106 + bar_fill + x_shift, cy + 232), radius=13, fill=(16, 185, 129))
                        cy += 305

                elif sid == "catch":
                    y_off = int((1.0 - anim) * 40)
                    d.rounded_rectangle((72, 450 + y_off, VIDEO_W - 72, 760 + y_off), radius=30, fill=(32, 18, 12), outline=(245, 158, 11), width=4)
                    lbl = sc["metric_label"]
                    lw = d.textbbox((0, 0), lbl, font=f_eyebrow)[2]
                    d.text(((VIDEO_W - lw) // 2, 495 + y_off), lbl, fill=(251, 191, 36), font=f_eyebrow)
                    bm = sc["big_metric"]
                    bmw = d.textbbox((0, 0), bm, font=f_huge)[2]
                    d.text(((VIDEO_W - bmw) // 2, 560 + y_off), bm, fill=(254, 243, 199), font=f_huge)

                    by = 825
                    for b_idx, btxt in enumerate(sc["bullets"]):
                        b_anim = _ease_out(min(1.0, max(0.0, t_sec - b_idx * 0.4) / 0.5))
                        if b_anim <= 0.01:
                            by += 155
                            continue
                        d.rounded_rectangle((72, by, VIDEO_W - 72, by + 130), radius=22, fill=(13, 21, 38), outline=(45, 63, 94), width=2)
                        blines = _wrap_text(d, f"•  {btxt}", f_bullet, VIDEO_W - 210)
                        ly = by + (40 if len(blines) == 1 else 20)
                        for bl in blines[:2]:
                            d.text((108, ly), bl, fill=(226, 232, 240), font=f_bullet)
                            ly += 48
                        by += 155

                else:  # cta
                    y_off = int((1.0 - anim) * 35)
                    h_lines = _wrap_text(d, sc["headline"], f_title, VIDEO_W - 180)
                    hy = 480 + y_off
                    for hl in h_lines:
                        hw = d.textbbox((0, 0), hl, font=f_title)[2]
                        d.text(((VIDEO_W - hw) // 2, hy), hl, fill=(248, 250, 252), font=f_title)
                        hy += 82

                    # High-contrast emerald CTA button box
                    d.rounded_rectangle((84, 720 + y_off, VIDEO_W - 84, 920 + y_off), radius=34, fill=(16, 185, 129))
                    c1 = sc["cta_primary"]
                    c1w = d.textbbox((0, 0), c1, font=f_card_sym)[2]
                    d.text(((VIDEO_W - c1w) // 2, 790 + y_off), c1, fill=(4, 16, 25), font=f_card_sym)

                    # Secondary Telegram CTA box
                    d.rounded_rectangle((84, 970 + y_off, VIDEO_W - 84, 1130 + y_off), radius=28, fill=(13, 25, 45), outline=(6, 182, 212), width=3)
                    c2 = sc["cta_secondary"]
                    c2w = d.textbbox((0, 0), c2, font=f_sub)[2]
                    d.text(((VIDEO_W - c2w) // 2, 1028 + y_off), c2, fill=(103, 232, 249), font=f_sub)

                    disc = sc["disclaimer"]
                    dw = d.textbbox((0, 0), disc, font=f_pill)[2]
                    d.text(((VIDEO_W - dw) // 2, 1210), disc, fill=(100, 116, 139), font=f_pill)

                # Bottom kinetic subtitle bar (safe above TikTok/Reels bottom overlay at y=1440..1580)
                cap_lines = _wrap_text(d, sc["subtitle"], f_caption, VIDEO_W - 190)
                cap_h = 46 + len(cap_lines) * 50
                cap_y = 1455
                d.rounded_rectangle((70, cap_y, VIDEO_W - 70, cap_y + cap_h), radius=22, fill=(10, 16, 30), outline=(30, 41, 59), width=2)
                cy_txt = cap_y + 24
                for cl in cap_lines[:2]:
                    clw = d.textbbox((0, 0), cl, font=f_caption)[2]
                    d.text(((VIDEO_W - clw) // 2, cy_txt), cl, fill=(248, 250, 252), font=f_caption)
                    cy_txt += 50

                proc.stdin.write(img.tobytes())
                global_frame += 1

        proc.stdin.close()
        ret = proc.wait()
        err_fh.close()
        stderr_out = stderr_log.read_text(encoding="utf-8", errors="ignore")
        if ret != 0 or not out_mp4.exists():
            return {"rendered": False, "status": f"ffmpeg_error_{ret}: {stderr_out[-240:]}", "path": None}

        return {
            "rendered": True,
            "status": "ok",
            "path": str(out_mp4),
            "duration_sec": round(total_dur, 1),
            "size_kb": round(out_mp4.stat().st_size / 1024.0, 1),
        }


if __name__ == "__main__":
    snap_path = BASE_DIR / "data" / "market_snapshot.json"
    with open(snap_path, "r", encoding="utf-8") as f:
        snap = json.load(f)
    with open(BASE_DIR / "config" / "site.json", "r", encoding="utf-8") as f:
        site = json.load(f)
    out = BASE_DIR / "output" / "social" / snap["generated_at_utc"][:10] / "daily_short.mp4"
    print(render_vertical_mp4(snap, site, out))
