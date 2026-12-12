"""Zero-dependency X (Twitter) API v2 OAuth 1.0a Auto-Poster for PerpEdge.

Automatically publishes high-value, non-spammy live perpetual funding arbitrage updates
to X using the Free Tier API (POST https://api.x.com/2/tweets) with:
- Pure Python stdlib OAuth 1.0a HMAC-SHA1 signing (no tweepy/requests needed)
- SQLite cooldown protection (max ~2 posts/day, min 10h gap -> safely within Free Tier limits)
- 3 rotating data-driven post templates strictly capped <= 280 chars
"""

import base64
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, Any, Optional

from engine.market_data import BASE_DIR

STATE_DB = BASE_DIR / "data" / "state.db"
X_TWEETS_ENDPOINT = "https://api.x.com/2/tweets"


def _rfc3986_quote(val: str) -> str:
    return urllib.parse.quote(str(val), safe="")


def build_oauth1_header(
    method: str,
    url: str,
    consumer_key: str,
    consumer_secret: str,
    access_token: str,
    access_token_secret: str,
    nonce: Optional[str] = None,
    timestamp: Optional[str] = None,
) -> str:
    """Build RFC 5849 OAuth 1.0a Authorization header for JSON-body POST requests."""
    oauth_params = {
        "oauth_consumer_key": consumer_key,
        "oauth_nonce": nonce or secrets.token_hex(16),
        "oauth_signature_method": "HMAC-SHA1",
        "oauth_timestamp": timestamp or str(int(time.time())),
        "oauth_token": access_token,
        "oauth_version": "1.0",
    }

    param_str = "&".join(
        f"{_rfc3986_quote(k)}={_rfc3986_quote(oauth_params[k])}"
        for k in sorted(oauth_params.keys())
    )
    base_string = "&".join([
        method.upper(),
        _rfc3986_quote(url),
        _rfc3986_quote(param_str),
    ])
    signing_key = f"{_rfc3986_quote(consumer_secret)}&{_rfc3986_quote(access_token_secret)}"
    digest = hmac.new(signing_key.encode("utf-8"), base_string.encode("utf-8"), hashlib.sha1).digest()
    oauth_params["oauth_signature"] = base64.b64encode(digest).decode("utf-8")

    header_parts = ", ".join(
        f'{_rfc3986_quote(k)}="{_rfc3986_quote(oauth_params[k])}"'
        for k in sorted(oauth_params.keys())
    )
    return f"OAuth {header_parts}"


def _init_x_table(db_path: Path = STATE_DB) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS sent_x_posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tweet_id TEXT,
            style_index INTEGER NOT NULL,
            top_symbol TEXT NOT NULL,
            text TEXT NOT NULL,
            sent_at_utc TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def _can_post_now(conn: sqlite3.Connection, min_hours_between_posts: int = 10) -> tuple:
    cur = conn.execute(
        "SELECT style_index, sent_at_utc FROM sent_x_posts ORDER BY id DESC LIMIT 1"
    )
    row = cur.fetchone()
    if not row:
        return True, 0
    last_style, last_ts = row
    last_dt = datetime.fromisoformat(last_ts.replace("Z", "+00:00"))
    now_dt = datetime.now(timezone.utc)
    if (now_dt - last_dt) >= timedelta(hours=min_hours_between_posts):
        return True, (int(last_style) + 1) % 3
    return False, int(last_style)


def compose_tweet(snapshot: Dict[str, Any], site_cfg: Dict[str, Any], style_index: int = 0) -> str:
    """Compose a concise, high-signal English crypto perp tweet strictly <= 280 chars."""
    opps = snapshot.get("opportunities", [])
    if not opps:
        return ""
    domain = site_cfg["domain"].rstrip("/")
    top = opps[0]
    style = style_index % 3

    if style == 0 and len(opps) >= 3:
        lines = [
            f"Live Perp Funding Arb Spreads ({snapshot['generated_at_utc'][:10]}):",
            f"1. ${opps[0]['symbol']}: +{opps[0]['spread_apr']:.1f}% APR ({opps[0]['long_venue_name'].split()[0]}/{opps[0]['short_venue_name'].split()[0]})",
            f"2. ${opps[1]['symbol']}: +{opps[1]['spread_apr']:.1f}% APR",
            f"3. ${opps[2]['symbol']}: +{opps[2]['spread_apr']:.1f}% APR",
            f"Free live screener & fee math:\n{domain}/",
        ]
        text = "\n".join(lines)
    elif style == 1:
        be = f"{top['breakeven_hours']}h" if top.get("breakeven_hours") is not None else "N/A"
        text = (
            f"Funding Dislocation Radar: ${top['symbol']}-PERP\n\n"
            f"Long {top['long_venue_name'].split()[0]} ({top['long_apr']:+.1f}% APR)\n"
            f"Short {top['short_venue_name'].split()[0]} ({top['short_apr']:+.1f}% APR)\n"
            f"Spread: +{top['spread_apr']:.1f}% APR | Fee BE: {be}\n\n"
            f"Simulate net carry:\n{domain}/funding-rate/{top['slug']}/"
        )
    else:
        neg_opps = sorted(opps, key=lambda o: o["long_apr"])
        best_neg = neg_opps[0]
        text = (
            f"Getting paid to go LONG?\n\n"
            f"${best_neg['symbol']} funding on {best_neg['long_venue_name'].split()[0]} is {best_neg['long_apr']:+.1f}% APR right now "
            f"(+{best_neg['spread_apr']:.1f}% cross-venue spread).\n\n"
            f"Check live rates & liq buffers:\n{domain}/funding-rate/{best_neg['slug']}/"
        )

    # Safety clamp: X counts any https URL as 23 chars; ensure raw text stays well within limits
    if len(text) > 278:
        url_idx = text.rfind("http")
        if url_idx > 0:
            url_part = text[url_idx:]
            prefix = text[:url_idx].rstrip()
            max_prefix = 278 - len(url_part) - 2
            text = prefix[:max_prefix].rstrip() + "\n" + url_part
        else:
            text = text[:275] + "..."
    return text


def post_tweet_v2(
    text: str,
    consumer_key: str,
    consumer_secret: str,
    access_token: str,
    access_token_secret: str,
) -> Dict[str, Any]:
    """Post a single tweet to X API v2 using OAuth 1.0a."""
    auth_header = build_oauth1_header(
        method="POST",
        url=X_TWEETS_ENDPOINT,
        consumer_key=consumer_key,
        consumer_secret=consumer_secret,
        access_token=access_token,
        access_token_secret=access_token_secret,
    )
    payload = json.dumps({"text": text}).encode("utf-8")
    req = urllib.request.Request(
        X_TWEETS_ENDPOINT,
        data=payload,
        headers={
            "Authorization": auth_header,
            "Content-Type": "application/json",
            "User-Agent": "PerpEdgeXBot/1.0",
        },
        method="POST",
    )
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=12, context=ctx) as resp:
        return json.loads(resp.read().decode("utf-8"))


def run_x_autoposter(
    snapshot: Dict[str, Any],
    dry_run: bool = False,
    min_hours: int = 10,
    db_path: Path = STATE_DB,
) -> Dict[str, Any]:
    """Publish one scheduled data-driven tweet if cooldown elapsed and X keys are present."""
    with open(BASE_DIR / "config" / "site.json", "r", encoding="utf-8") as f:
        site_cfg = json.load(f)

    api_key = os.environ.get("X_API_KEY", "").strip()
    api_secret = os.environ.get("X_API_SECRET", "").strip()
    access_token = os.environ.get("X_ACCESS_TOKEN", "").strip()
    access_secret = os.environ.get("X_ACCESS_TOKEN_SECRET", "").strip()
    has_creds = all([api_key, api_secret, access_token, access_secret])

    conn = _init_x_table(db_path)
    can_post, style_idx = _can_post_now(conn, min_hours_between_posts=min_hours)
    if not can_post:
        conn.close()
        return {"posted": False, "status": "cooldown_skipped", "tweet_id": None, "text": ""}

    text = compose_tweet(snapshot, site_cfg, style_index=style_idx)
    if not text:
        conn.close()
        return {"posted": False, "status": "no_opportunities", "tweet_id": None, "text": ""}

    if dry_run or not has_creds:
        reason = "dry_run" if dry_run else "missing_x_credentials"
        if dry_run:
            now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            conn.execute(
                "INSERT INTO sent_x_posts (tweet_id, style_index, top_symbol, text, sent_at_utc) VALUES (?, ?, ?, ?, ?)",
                ("DRY_RUN", style_idx, snapshot["opportunities"][0]["symbol"], text, now_iso),
            )
            conn.commit()
        conn.close()
        return {"posted": False, "status": reason, "tweet_id": None, "text": text}

    try:
        res = post_tweet_v2(text, api_key, api_secret, access_token, access_secret)
        tweet_id = res.get("data", {}).get("id", "")
        now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        conn.execute(
            "INSERT INTO sent_x_posts (tweet_id, style_index, top_symbol, text, sent_at_utc) VALUES (?, ?, ?, ?, ?)",
            (tweet_id, style_idx, snapshot["opportunities"][0]["symbol"], text, now_iso),
        )
        conn.commit()
        conn.close()
        return {"posted": True, "status": "published", "tweet_id": tweet_id, "text": text}
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="ignore")[:240]
        conn.close()
        return {"posted": False, "status": f"http_error_{exc.code}: {err_body}", "tweet_id": None, "text": text}
    except Exception as exc:
        conn.close()
        return {"posted": False, "status": f"error: {str(exc)[:180]}", "tweet_id": None, "text": text}
