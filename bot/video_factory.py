"""Automated 1080x1920 Viral-Paced (18-21s) Vertical MP4 Video Factory.

Optimized for TikTok, Instagram Reels & YouTube Shorts retention algorithms:
- Punchy 18-21 second runtime (higher completion & replay rate)
- 3 rotating daily viral hooks (FOMO / Negative Funding / Quant Edge)
- Dynamic kinetic subtitles changing every ~1.2-1.6 seconds (3-4 words per chunk)
- English voiceover cascade: edge-tts -> gTTS (+16% viral pacing) -> copyright-free ambient bed
- Animated dark quant-terminal 1080x1920 graphics with zero text clipping & safe UI margins
"""

import asyncio
import json
import math
import shutil
import struct
import subprocess
import tempfile
import wave
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional

from engine.market_data import BASE_DIR

VIDEO_W = 1080
VIDEO_H = 1920
FPS = 24  # Strictly within Instagram Reels (23-60 FPS), YouTube Shorts & TikTok specs
VOICE_NAMES = ("en-US-AndrewNeural", "en-US-ChristopherNeural")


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


def select_video_mode(snapshot: Dict[str, Any]) -> str:
    """Alternate cleanly between 'squeeze' (4H Quant Squeeze Watch) and 'funding_arb' by day."""
    setups = snapshot.get("squeeze_setups") or []
    if not setups:
        return "funding_arb"
    try:
        dt = datetime.strptime(snapshot["generated_at_utc"][:19], "%Y-%m-%dT%H:%M:%S")
    except Exception:
        dt = datetime.now(timezone.utc)
    if dt.timetuple().tm_yday % 2 == 1 or float(snapshot.get("top_spread_apr") or 0.0) < 30.0:
        return "squeeze"
    return "funding_arb"


def _chunk_caption(text: str, words_per_chunk: int = 4) -> List[str]:
    """Split narration into snappy 3-4 word kinetic subtitle beats."""
    words = text.replace("—", "").split()
    chunks = []
    for i in range(0, len(words), words_per_chunk):
        chunks.append(" ".join(words[i : i + words_per_chunk]))
    return chunks or [text]


def build_video_scenes(
    snapshot: Dict[str, Any],
    site_cfg: Dict[str, Any],
    hook_variant: Optional[int] = None,
    mode: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Build 4 high-retention scenes (~18-21s total) alternating Funding Arb & 4H Squeeze Watch."""
    tg_handle = site_cfg.get("telegram_channel", "https://t.me/PerpEdgeLive").replace("https://", "")
    active_mode = mode or select_video_mode(snapshot)
    setups = snapshot.get("squeeze_setups") or []

    if active_mode == "squeeze" and setups:
        s = setups[0]
        is_bull = s["direction"] == "SHORT_SQUEEZE"
        side_word = "short" if is_bull else "long"
        crowded_cnt = s["neg_venues"] if is_bull else s["pos_venues"]
        total_v = max(1, s["total_venues"])
        setup_word = "short squeeze" if is_bull else "long flush"

        hook_narration = (
            f"{crowded_cnt} out of {total_v} exchanges are crowded {side_word} on {s['symbol']} right now. "
            f"Here is the 4 hour {setup_word} map."
        )
        ladder_narration = (
            f"Average funding sits at {s['mean_apr']:+.0f} percent with 4 hour RSI at {s['rsi_4h']:.0f}. "
            f"Key invalidation is {s['risk_pct']:.1f} percent away, targeting {s['t1_pct']:.1f} to {s['t2_pct']:.1f} percent."
        )
        catch_narration = (
            f"Never chase blind leverage. With a 2.5 R structure, size with Half Kelly and cap risk at 1.5 percent."
        )
        cta_narration = "Free 4 hour squeeze radar and position size calculator in bio. Follow for daily quant maps."

        inv_sign = "-" if is_bull else "+"
        tgt_sign = "+" if is_bull else "-"
        return [
            {
                "id": "hook",
                "mode": "squeeze",
                "is_bull": is_bull,
                "narration": hook_narration,
                "captions": _chunk_caption(hook_narration, 4),
                "eyebrow": "4H SHORT SQUEEZE RADAR" if is_bull else "4H LONG FLUSH RADAR",
                "big_metric": f"{s['mean_apr']:+.1f}% APR",
                "headline": f"${s['symbol']} Crowded {'Shorts' if is_bull else 'Longs'}",
                "subtext": f"{crowded_cnt}/{total_v} Exchanges Extreme · Score {s['score']}/100",
            },
            {
                "id": "squeeze_ladder",
                "mode": "squeeze",
                "is_bull": is_bull,
                "narration": ladder_narration,
                "captions": _chunk_caption(ladder_narration, 4),
                "eyebrow": f"4H STRUCTURE MAP · ${s['symbol']}-PERP",
                "setup": s,
                "levels": [
                    ("TARGET 2 (2.5R)", _fmt_px(s["target_2"]), f"{tgt_sign}{s['t2_pct']:.1f}%", "emerald"),
                    ("TARGET 1 (1.5R)", _fmt_px(s["target_1"]), f"{tgt_sign}{s['t1_pct']:.1f}%", "cyan"),
                    ("CURRENT MARK", _fmt_px(s["ref_price"]), f"RSI {s['rsi_4h']:.0f}", "white"),
                    ("INVALIDATION", _fmt_px(s["invalidation"]), f"{inv_sign}{s['risk_pct']:.1f}%", "rose"),
                ],
                "stats_pill": f"4H RSI {s['rsi_4h']:.1f}  ·  ATR {s['atr_pct']:.1f}%  ·  5D RANGE {s['range_pos_pct']:.0f}%",
            },
            {
                "id": "catch",
                "mode": "squeeze",
                "is_bull": is_bull,
                "narration": catch_narration,
                "captions": _chunk_caption(catch_narration, 4),
                "eyebrow": "DISCIPLINED QUANT RISK",
                "metric_label": "ASYMMETRIC STRUCTURE",
                "big_metric": "2.5R : 1R",
                "bullets": [
                    f"Technical invalidation buffer: {s['risk_pct']:.1f}% (1.5x 4H ATR)",
                    f"4H confluence score: {s['score']}/100 across {total_v} live venues",
                    "Position rule: Size with Half-Kelly · Risk <= 1.5% equity",
                ],
            },
            {
                "id": "cta",
                "mode": "squeeze",
                "is_bull": is_bull,
                "narration": cta_narration,
                "captions": _chunk_caption(cta_narration, 4),
                "eyebrow": "FREE 4H QUANT TERMINAL",
                "headline": "Live Squeeze & Size Calc",
                "cta_primary": "LINK IN BIO → PERPEDGE",
                "cta_secondary": f"Free Alerts: {tg_handle}",
                "disclaimer": "Quantitative analytics only · Not financial advice",
            },
        ]

    opps = snapshot.get("opportunities", [])
    if len(opps) < 3:
        raise ValueError("Need at least 3 opportunities to build vertical video")

    top1, top2, top3 = opps[0], opps[1], opps[2]
    neg_best = sorted(opps, key=lambda o: o["long_apr"])[0]
    be_hours = top1.get("breakeven_hours") or 24.0
    net_30d = top1.get("net_period_usd") or 0.0

    if hook_variant is None:
        try:
            dt = datetime.strptime(snapshot["generated_at_utc"][:19], "%Y-%m-%dT%H:%M:%S")
        except Exception:
            dt = datetime.now(timezone.utc)
        hook_variant = dt.timetuple().tm_yday % 3

    if hook_variant == 1 and neg_best["long_apr"] < 0:
        hook_narration = (
            f"Exchanges are literally paying traders {abs(neg_best['long_apr']):.0f} percent "
            f"to go long {neg_best['symbol']} today."
        )
        hook_eyebrow = "NEGATIVE FUNDING ALERT"
        hook_metric = f"{neg_best['long_apr']:+.1f}% APR"
        hook_headline = f"Get Paid to Long ${neg_best['symbol']}"
        hook_sub = f"Long {neg_best['long_venue_name']} vs Short {neg_best['short_venue_name']}"
    elif hook_variant == 2:
        hook_narration = (
            f"Stop only watching charts. Quant desks are tracking a {top1['spread_apr']:.0f} percent "
            f"carry spread on {top1['symbol']} right now."
        )
        hook_eyebrow = "QUANT FUNDING EDGE"
        hook_metric = f"+{top1['spread_apr']:.1f}% APR"
        hook_headline = f"${top1['symbol']} Live Carry Spread"
        hook_sub = f"Long {top1['long_venue_name']} vs Short {top1['short_venue_name']}"
    else:
        hook_narration = (
            f"Most perp traders are missing this {top1['spread_apr']:.0f} percent "
            f"funding spread on {top1['symbol']} across 9 exchanges."
        )
        hook_eyebrow = "LIVE PERP RADAR · 9 VENUES"
        hook_metric = f"+{top1['spread_apr']:.1f}% APR"
        hook_headline = f"${top1['symbol']} Funding Dislocation"
        hook_sub = f"Long {top1['long_venue_name']} vs Short {top1['short_venue_name']}"

    lb_narration = (
        f"Top 3 live spreads: Number 1 {top1['symbol']} at plus {top1['spread_apr']:.0f} percent. "
        f"Number 2 {top2['symbol']} at {top2['spread_apr']:.0f} percent. "
        f"Number 3 {top3['symbol']} at {top3['spread_apr']:.0f} percent."
    )
    catch_narration = (
        f"The catch? Round trip fees on {top1['symbol']} take {be_hours:.0f} hours to break even. "
        f"Never exceed 2 to 3x leverage."
    )
    cta_narration = "Free live screener and Telegram alerts in bio. Follow for daily alpha."

    return [
        {
            "id": "hook",
            "mode": "funding_arb",
            "narration": hook_narration,
            "captions": _chunk_caption(hook_narration, 4),
            "eyebrow": hook_eyebrow,
            "big_metric": hook_metric,
            "headline": hook_headline,
            "subtext": hook_sub,
        },
        {
            "id": "leaderboard",
            "mode": "funding_arb",
            "narration": lb_narration,
            "captions": _chunk_caption(lb_narration, 4),
            "eyebrow": f"PAUSE TO SAVE · {snapshot['generated_at_utc'][:10]}",
            "rows": [top1, top2, top3],
        },
        {
            "id": "catch",
            "mode": "funding_arb",
            "narration": catch_narration,
            "captions": _chunk_caption(catch_narration, 4),
            "eyebrow": "THE CATCH MOST IGNORE",
            "metric_label": "FEE BREAK-EVEN TIME",
            "big_metric": f"{be_hours:.1f} HOURS",
            "bullets": [
                f"Round-trip taker fees: {top1['round_trip_fee_pct']:.2f}% across both legs",
                f"Est. 30d net ($10k/leg): {'+' if net_30d >= 0 else '-'}${abs(net_30d):,.0f} if spread holds",
                "Risk rule: Cap leverage at 2x–3x max per leg",
            ],
        },
        {
            "id": "cta",
            "mode": "funding_arb",
            "narration": cta_narration,
            "captions": _chunk_caption(cta_narration, 4),
            "eyebrow": "100% FREE LIVE TRACKER",
            "headline": "Track All 25 Perps Live",
            "cta_primary": "LINK IN BIO → PERPEDGE",
            "cta_secondary": f"Free Alerts: {tg_handle}",
            "disclaimer": "Informational data only · Not financial advice",
        },
    ]


def generate_ambient_bed_wav(out_path: Path, duration_sec: float, sample_rate: int = 24000, mode: str = "funding_arb") -> Path:
    """Synthesize a clean, subtle, 100% copyright-free dark fintech ambient pulse WAV."""
    n_samples = int(max(1.0, duration_sec) * sample_rate)
    # Vary chord key & pulse tempo across modes so daily uploads have distinct audio signatures
    if mode == "squeeze":
        f1, f2, f3, pulse_hz = 65.41, 98.00, 155.56, 2.35  # C minor tense pulse
    else:
        f1, f2, f3, pulse_hz = 55.00, 82.41, 130.81, 2.15  # A minor quant pulse
    with wave.open(str(out_path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(n_samples):
            t = i / sample_rate
            env = min(1.0, t / 0.5) * min(1.0, max(0.0, (duration_sec - t) / 0.6))
            beat = 0.60 + 0.40 * math.sin(2.0 * math.pi * pulse_hz * t)
            s = (
                0.50 * math.sin(2.0 * math.pi * f1 * t)
                + 0.30 * math.sin(2.0 * math.pi * f2 * t)
                + 0.20 * math.sin(2.0 * math.pi * f3 * t)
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
    return max(2.0, float(res.stdout.strip()))


async def _synthesize_edge_tts_async(text: str, out_mp3: Path, voice: str = VOICE_NAMES[0]) -> None:
    import edge_tts

    comm = edge_tts.Communicate(text=text, voice=voice, rate="+14%")
    await comm.save(str(out_mp3))


def _synthesize_one_scene(text: str, mp3_path: Path, voice_idx: int = 0) -> bool:
    """Try edge-tts neural voices first, then fall back cleanly to gTTS (+15% snappy pace)."""
    try:
        import edge_tts  # noqa: F401
        v_order = [VOICE_NAMES[voice_idx % len(VOICE_NAMES)], VOICE_NAMES[(voice_idx + 1) % len(VOICE_NAMES)]]
        for vname in v_order:
            try:
                asyncio.run(_synthesize_edge_tts_async(text, mp3_path, voice=vname))
                if mp3_path.exists() and mp3_path.stat().st_size > 1000:
                    return True
            except Exception as exc:
                print(f"      [video_factory] edge-tts ({vname}) unavailable ({str(exc)[:70]})...")
    except Exception:
        pass

    try:
        from gtts import gTTS
        tts = gTTS(text=text, lang="en", tld="com", slow=False)
        raw_mp3 = mp3_path.with_suffix(".raw.mp3")
        tts.save(str(raw_mp3))
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_mp3), "-af", "atempo=1.15", str(mp3_path)],
            capture_output=True,
            check=True,
        )
        if mp3_path.exists() and mp3_path.stat().st_size > 1000:
            return True
    except Exception as exc:
        print(f"      [video_factory] gTTS unavailable ({str(exc)[:80]})")
    return False


def _synthesize_scene_audio(scenes: List[Dict[str, Any]], tmp_dir: Path, mode: str = "funding_arb") -> Tuple[List[float], Optional[Path]]:
    """Generate per-scene English voiceovers (edge-tts -> gTTS -> ambient fallback)."""
    durations: List[float] = []
    audio_parts: List[Path] = []
    tts_ok = True
    voice_idx = 1 if mode == "squeeze" else 0

    for idx, sc in enumerate(scenes):
        mp3_path = tmp_dir / f"scene_{idx}.mp3"
        if _synthesize_one_scene(sc["narration"], mp3_path, voice_idx=voice_idx):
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
                        "apad=pad_dur=0.22",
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
                durations.append(dur + 0.22)
            except Exception as exc:
                print(f"      [video_factory] audio pad failed on scene {idx}: {exc}")
                tts_ok = False
                break
        else:
            tts_ok = False
            break

    if not tts_ok or len(audio_parts) != len(scenes):
        durations = [3.6, 6.8, 5.2, 3.6]  # 19.2s viral fallback pacing
        bed = generate_ambient_bed_wav(tmp_dir / "bed_only.wav", sum(durations), mode=mode)
        return durations, bed

    concat_list = tmp_dir / "concat.txt"
    concat_list.write_text("\n".join(f"file '{p}'" for p in audio_parts), encoding="utf-8")
    voice_wav = tmp_dir / "voice_full.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-ar", "24000", "-ac", "1", str(voice_wav)],
        capture_output=True,
        check=True,
    )

    total_dur = sum(durations)
    bed_wav = generate_ambient_bed_wav(tmp_dir / "ambient_bed.wav", total_dur, mode=mode)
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
            "[0:a]volume=1.18[v];[1:a]volume=0.32[b];[v][b]amix=inputs=2:duration=first:dropout_transition=1:normalize=0[a]",
            "-map",
            "[a]",
            "-c:a",
            "aac",
            "-ar",
            "44100",
            "-b:a",
            "128k",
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
    """Render complete 1080x1920 viral-paced vertical MP4 Short with dynamic kinetic captions."""
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        return {"rendered": False, "status": "ffmpeg_not_installed", "path": None}

    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return {"rendered": False, "status": "pillow_not_installed", "path": None}

    active_mode = select_video_mode(snapshot)
    scenes = build_video_scenes(snapshot, site_cfg, mode=active_mode)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp_str:
        tmp_dir = Path(tmp_str)
        durations, audio_path = _synthesize_scene_audio(scenes, tmp_dir, mode=active_mode)
        total_dur = sum(durations)

        bold_path = _find_font(bold=True)
        reg_path = _find_font(bold=False) or bold_path
        mono_path = _find_font(mono=True) or bold_path

        def fnt(path, size):
            return ImageFont.truetype(path, size) if path else ImageFont.load_default()

        f_eyebrow = fnt(mono_path, 30)
        f_huge = fnt(mono_path, 122)
        f_title = fnt(bold_path, 66)
        f_sub = fnt(reg_path, 40)
        f_card_sym = fnt(bold_path, 48)
        f_card_apr = fnt(mono_path, 52)
        f_pill = fnt(mono_path, 24)
        f_bullet = fnt(reg_path, 36)
        f_caption = fnt(bold_path, 52)
        f_brand = fnt(bold_path, 34)

        # Distinct visual canvas per alternating show mode so YouTube sees non-repetitive originals
        if active_mode == "squeeze":
            bg_base = Image.new("RGB", (VIDEO_W, VIDEO_H), (10, 8, 22))
            bg_draw = ImageDraw.Draw(bg_base)
            for r in range(400, 0, -10):
                alpha = int(18 * (1.0 - r / 400.0))
                bg_draw.ellipse((320 - r, 260 - r, 320 + r, 260 + r), fill=(10 + alpha * 2, 8 + alpha, 22 + alpha * 2))
            for r in range(360, 0, -10):
                alpha = int(15 * (1.0 - r / 360.0))
                bg_draw.ellipse((860 - r, 1520 - r, 860 + r, 1520 + r), fill=(10, 8 + alpha * 2, 22 + alpha * 3))
            for gx in range(0, VIDEO_W, 120):
                bg_draw.line([(gx, 0), (gx, VIDEO_H)], fill=(20, 18, 40), width=1)
            for gy in range(0, VIDEO_H, 120):
                bg_draw.line([(0, gy), (VIDEO_W, gy)], fill=(20, 18, 40), width=1)
            accent_rgb = (6, 182, 212)
            accent_hi = (103, 232, 249)
        else:
            bg_base = Image.new("RGB", (VIDEO_W, VIDEO_H), (6, 10, 19))
            bg_draw = ImageDraw.Draw(bg_base)
            for r in range(380, 0, -10):
                alpha = int(18 * (1.0 - r / 380.0))
                bg_draw.ellipse((680 - r, 240 - r, 680 + r, 240 + r), fill=(6, 10 + alpha * 2, 19 + alpha))
            for r in range(340, 0, -10):
                alpha = int(14 * (1.0 - r / 340.0))
                bg_draw.ellipse((200 - r, 1580 - r, 200 + r, 1580 + r), fill=(6, 10 + alpha, 19 + alpha * 2))
            for gx in range(0, VIDEO_W, 120):
                bg_draw.line([(gx, 0), (gx, VIDEO_H)], fill=(14, 22, 38), width=1)
            for gy in range(0, VIDEO_H, 120):
                bg_draw.line([(0, gy), (VIDEO_W, gy)], fill=(14, 22, 38), width=1)
            accent_rgb = (16, 185, 129)
            accent_hi = (52, 211, 153)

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
            "-ar",
            "44100",
            "-b:a",
            "128k",
            "-shortest",
            str(out_mp4),
        ]
        err_fh = open(stderr_log, "wb")
        proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err_fh)

        global_frame = 0
        total_frames = int(round(total_dur * FPS))
        brand = site_cfg["brand_name"].upper()

        for sc, dur in zip(scenes, durations):
            n_frames = max(1, int(round(dur * FPS)))
            cap_chunks = sc["captions"]
            for f_idx in range(n_frames):
                p = f_idx / max(1, n_frames - 1)
                t_sec = f_idx / FPS
                anim = _ease_out(min(1.0, t_sec / 0.42))
                pulse = 0.5 + 0.5 * math.sin(global_frame * 0.35)

                img = bg_base.copy()
                d = ImageDraw.Draw(img)

                # Progress bar & header
                prog_w = int((global_frame / max(1, total_frames)) * (VIDEO_W - 140))
                d.rounded_rectangle((70, 125, VIDEO_W - 70, 137), radius=6, fill=(30, 41, 59))
                if prog_w > 8:
                    d.rounded_rectangle((70, 125, 70 + prog_w, 137), radius=6, fill=accent_rgb)

                d.rounded_rectangle((70, 168, 132, 230), radius=14, fill=accent_rgb)
                d.text((84, 181), "PE", fill=(4, 16, 25), font=f_brand)
                d.text((150, 180), brand, fill=(241, 245, 249), font=f_brand)

                # Pulsing LIVE indicator
                badge_txt = "4H MAP" if active_mode == "squeeze" else "LIVE"
                d.rounded_rectangle((VIDEO_W - 265, 174, VIDEO_W - 70, 224), radius=24, fill=(6, 48, 62) if active_mode == "squeeze" else (6, 78, 59), outline=accent_rgb, width=2)
                dot_g = int(160 + 95 * pulse)
                d.ellipse((VIDEO_W - 244, 191, VIDEO_W - 228, 207), fill=(6, dot_g, 212) if active_mode == "squeeze" else (16, dot_g, 129))
                d.text((VIDEO_W - 216, 185), badge_txt, fill=accent_hi, font=f_pill)

                # Eyebrow pill
                ey = sc["eyebrow"]
                ew = d.textbbox((0, 0), ey, font=f_eyebrow)[2]
                ex0 = (VIDEO_W - ew - 56) // 2
                d.rounded_rectangle((ex0, 295, ex0 + ew + 56, 359), radius=32, fill=(13, 25, 45), outline=accent_rgb, width=2)
                d.text((ex0 + 28, 311), ey, fill=accent_hi, font=f_eyebrow)

                sid = sc["id"]
                if sid == "hook":
                    y_off = int((1.0 - anim) * 45)
                    glow_w = 4 if pulse > 0.5 else 6
                    d.rounded_rectangle((72, 435 + y_off, VIDEO_W - 72, 915 + y_off), radius=34, fill=(12, 21, 38), outline=accent_rgb, width=glow_w)
                    m_txt = sc["big_metric"]
                    mw = d.textbbox((0, 0), m_txt, font=f_huge)[2]
                    d.text(((VIDEO_W - mw) // 2, 515 + y_off), m_txt, fill=accent_hi, font=f_huge)

                    h_lines = _wrap_text(d, sc["headline"], f_title, VIDEO_W - 190)
                    hy = 685 + y_off
                    for hl in h_lines:
                        hw = d.textbbox((0, 0), hl, font=f_title)[2]
                        d.text(((VIDEO_W - hw) // 2, hy), hl, fill=(248, 250, 252), font=f_title)
                        hy += 76

                    sub_lines = _wrap_text(d, sc["subtext"], f_sub, VIDEO_W - 180)
                    sy = 980
                    for sl in sub_lines:
                        sw = d.textbbox((0, 0), sl, font=f_sub)[2]
                        d.text(((VIDEO_W - sw) // 2, sy), sl, fill=(148, 163, 184), font=f_sub)
                        sy += 56

                elif sid == "squeeze_ladder":
                    palette = {
                        "emerald": ((6, 78, 59), (16, 185, 129), (110, 231, 183)),
                        "cyan": ((8, 51, 68), (6, 182, 212), (103, 232, 249)),
                        "white": ((20, 30, 52), (148, 163, 184), (248, 250, 252)),
                        "rose": ((76, 5, 25), (244, 63, 94), (253, 164, 175)),
                    }
                    cy = 430
                    for r_idx, (lbl, px_str, pct_str, col_key) in enumerate(sc["levels"]):
                        row_t = max(0.0, t_sec - (r_idx * 0.22))
                        r_anim = _ease_out(min(1.0, row_t / 0.35))
                        if r_anim <= 0.01:
                            cy += 205
                            continue
                        x_shift = int((1.0 - r_anim) * 120)
                        bg_c, brd_c, txt_c = palette[col_key]
                        is_active = (r_idx == min(3, int(p * 4.1)))
                        d.rounded_rectangle(
                            (70 + x_shift, cy, VIDEO_W - 70 + x_shift, cy + 172),
                            radius=24,
                            fill=bg_c,
                            outline=brd_c,
                            width=(5 if is_active else 2),
                        )
                        d.text((104 + x_shift, cy + 28), lbl, fill=txt_c, font=f_eyebrow)
                        d.text((104 + x_shift, cy + 84), px_str, fill=(248, 250, 252), font=f_card_sym)
                        pw = d.textbbox((0, 0), pct_str, font=f_card_apr)[2]
                        d.text((VIDEO_W - 104 - pw + x_shift, cy + 62), pct_str, fill=txt_c, font=f_card_apr)
                        cy += 205

                    # Bottom 4H RSI / ATR / Range bar
                    sp_txt = sc["stats_pill"]
                    spw = d.textbbox((0, 0), sp_txt, font=f_pill)[2]
                    d.rounded_rectangle((70, 1265, VIDEO_W - 70, 1345), radius=20, fill=(13, 21, 38), outline=(45, 63, 94), width=2)
                    d.text(((VIDEO_W - spw) // 2, 1291), sp_txt, fill=(203, 213, 225), font=f_pill)

                elif sid == "leaderboard":
                    rows = sc["rows"]
                    max_apr = max([r["spread_apr"] for r in rows] + [1.0])
                    cy = 425
                    for r_idx, opp in enumerate(rows):
                        row_t = max(0.0, t_sec - (r_idx * 0.28))
                        r_anim = _ease_out(min(1.0, row_t / 0.38))
                        if r_anim <= 0.01:
                            cy += 305
                            continue
                        x_shift = int((1.0 - r_anim) * 140)
                        is_active = (r_idx == min(2, int(p * 3.1)))
                        border_col = (16, 185, 129) if is_active else (30, 41, 59)
                        b_width = 5 if is_active else 2

                        d.rounded_rectangle((70 + x_shift, cy, VIDEO_W - 70 + x_shift, cy + 275), radius=28, fill=(13, 21, 38), outline=border_col, width=b_width)
                        d.text((102 + x_shift, cy + 28), f"#{r_idx + 1}  {opp['symbol']}-PERP", fill=(248, 250, 252), font=f_card_sym)
                        apr_txt = f"+{opp['spread_apr']:.1f}%"
                        aw = d.textbbox((0, 0), apr_txt, font=f_card_apr)[2]
                        d.text((VIDEO_W - 102 - aw + x_shift, cy + 24), apr_txt, fill=(52, 211, 153), font=f_card_apr)

                        long_lbl = f"LONG {opp['long_venue_name'].split()[0]} ({opp['long_apr']:+.0f}%)"
                        short_lbl = f"SHORT {opp['short_venue_name'].split()[0]} ({opp['short_apr']:+.0f}%)"
                        d.rounded_rectangle((102 + x_shift, cy + 112, 524 + x_shift, cy + 174), radius=14, fill=(6, 78, 59), outline=(16, 185, 129), width=2)
                        d.text((120 + x_shift, cy + 129), long_lbl, fill=(167, 243, 208), font=f_pill)
                        d.rounded_rectangle((542 + x_shift, cy + 112, VIDEO_W - 102 + x_shift, cy + 174), radius=14, fill=(76, 5, 25), outline=(244, 63, 94), width=2)
                        d.text((560 + x_shift, cy + 129), short_lbl, fill=(254, 205, 211), font=f_pill)

                        bar_max = VIDEO_W - 204
                        bar_fill = int(max(30, (opp["spread_apr"] / max_apr) * bar_max * r_anim))
                        d.rounded_rectangle((102 + x_shift, cy + 206, 102 + bar_max + x_shift, cy + 232), radius=13, fill=(30, 41, 59))
                        d.rounded_rectangle((102 + x_shift, cy + 206, 102 + bar_fill + x_shift, cy + 232), radius=13, fill=(16, 185, 129))
                        cy += 305

                elif sid == "catch":
                    y_off = int((1.0 - anim) * 40)
                    d.rounded_rectangle((72, 435 + y_off, VIDEO_W - 72, 745 + y_off), radius=30, fill=(32, 18, 12), outline=(245, 158, 11), width=5)
                    lbl = sc["metric_label"]
                    lw = d.textbbox((0, 0), lbl, font=f_eyebrow)[2]
                    d.text(((VIDEO_W - lw) // 2, 480 + y_off), lbl, fill=(251, 191, 36), font=f_eyebrow)
                    bm = sc["big_metric"]
                    bmw = d.textbbox((0, 0), bm, font=f_huge)[2]
                    d.text(((VIDEO_W - bmw) // 2, 545 + y_off), bm, fill=(254, 243, 199), font=f_huge)

                    by = 805
                    for b_idx, btxt in enumerate(sc["bullets"]):
                        b_anim = _ease_out(min(1.0, max(0.0, t_sec - b_idx * 0.25) / 0.35))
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
                    hy = 465 + y_off
                    for hl in h_lines:
                        hw = d.textbbox((0, 0), hl, font=f_title)[2]
                        d.text(((VIDEO_W - hw) // 2, hy), hl, fill=(248, 250, 252), font=f_title)
                        hy += 82

                    btn_pad = int(6 * pulse)
                    d.rounded_rectangle((84 - btn_pad, 705 + y_off - btn_pad, VIDEO_W - 84 + btn_pad, 905 + y_off + btn_pad), radius=34, fill=(16, 185, 129))
                    c1 = sc["cta_primary"]
                    c1w = d.textbbox((0, 0), c1, font=f_card_sym)[2]
                    d.text(((VIDEO_W - c1w) // 2, 775 + y_off), c1, fill=(4, 16, 25), font=f_card_sym)

                    d.rounded_rectangle((84, 955 + y_off, VIDEO_W - 84, 1115 + y_off), radius=28, fill=(13, 25, 45), outline=(6, 182, 212), width=3)
                    c2 = sc["cta_secondary"]
                    c2w = d.textbbox((0, 0), c2, font=f_sub)[2]
                    d.text(((VIDEO_W - c2w) // 2, 1013 + y_off), c2, fill=(103, 232, 249), font=f_sub)

                    disc = sc["disclaimer"]
                    dw = d.textbbox((0, 0), disc, font=f_pill)[2]
                    d.text(((VIDEO_W - dw) // 2, 1190), disc, fill=(100, 116, 139), font=f_pill)

                # Dynamic Viral Kinetic Subtitles (changes every ~1.2-1.6s, bold high-contrast pop)
                c_idx = min(len(cap_chunks) - 1, int(p * len(cap_chunks)))
                chunk_txt = cap_chunks[c_idx].upper()
                cap_lines = _wrap_text(d, chunk_txt, f_caption, VIDEO_W - 180)
                cap_h = 44 + len(cap_lines) * 64
                cap_y = 1410
                d.rounded_rectangle((68, cap_y, VIDEO_W - 68, cap_y + cap_h), radius=24, fill=(6, 12, 24), outline=accent_rgb, width=3)
                cy_txt = cap_y + 22
                for cl in cap_lines[:2]:
                    clw = d.textbbox((0, 0), cl, font=f_caption)[2]
                    # Alternate crisp white & theme highlight for eye-catching viral rhythm
                    txt_col = accent_hi if (c_idx % 2 == 1) else (255, 255, 255)
                    d.text(((VIDEO_W - clw) // 2, cy_txt), cl, fill=txt_col, font=f_caption)
                    cy_txt += 64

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
            "mode": active_mode,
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
