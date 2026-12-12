/**
 * PerpEdge Serverless Edge API (Cloudflare Workers — $0/mo up to 100k req/day)
 *
 * Endpoints:
 *  POST /api/subscribe            -> Captures newsletter leads in KV + sends welcome email via Resend
 *  GET  /api/verify-key?key=...   -> Verifies Pro license keys issued after payment
 *  POST /api/webhooks/polar       -> Auto-provisions Pro key on Polar.sh checkout/subscription paid
 *  POST /api/webhooks/nowpayments -> Auto-provisions Pro key on USDC/USDT crypto payment confirmed
 *
 * Bindings required in Cloudflare Dashboard (Workers & Pages -> Settings):
 *  - KV Namespace: PERPEDGE_KV
 *  - Secrets: RESEND_API_KEY, POLAR_WEBHOOK_SECRET, NOWPAYMENTS_IPN_SECRET, PRO_TELEGRAM_INVITE_URL
 */

const CORS_HEADERS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, Authorization",
};

function jsonResp(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json", ...CORS_HEADERS },
  });
}

function generateLicenseKey() {
  const bytes = new Uint8Array(9);
  crypto.getRandomValues(bytes);
  const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("").toUpperCase();
  return `PE-PRO-${hex.slice(0, 6)}-${hex.slice(6, 12)}`;
}

async function hmacSha256Base64(secret, message) {
  const enc = new TextEncoder();
  const cleanSecret = secret.startsWith("whsec_") ? secret.slice(6) : secret;
  let keyBytes;
  try {
    const bin = atob(cleanSecret);
    keyBytes = Uint8Array.from(bin, (c) => c.charCodeAt(0));
  } catch (_) {
    keyBytes = enc.encode(cleanSecret);
  }
  const key = await crypto.subtle.importKey(
    "raw",
    keyBytes,
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"]
  );
  const sig = await crypto.subtle.sign("HMAC", key, enc.encode(message));
  return btoa(String.fromCharCode(...new Uint8Array(sig)));
}

async function hmacSha512Hex(secret, message) {
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey(
    "raw",
    enc.encode(secret),
    { name: "HMAC", hash: "SHA-512" },
    false,
    ["sign"]
  );
  const sig = await crypto.subtle.sign("HMAC", key, enc.encode(message));
  return Array.from(new Uint8Array(sig), (b) => b.toString(16).padStart(2, "0")).join("");
}

async function sendEmailResend(env, { to, subject, html }) {
  if (!env.RESEND_API_KEY || !to) return false;
  const fromEmail = env.FROM_EMAIL || "PerpEdge <hello@perpedge.io>";
  const res = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.RESEND_API_KEY}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ from: fromEmail, to: [to], subject, html }),
  });
  return res.ok;
}

async function provisionProCustomer(env, email, provider, orderId) {
  const key = generateLicenseKey();
  const record = {
    key,
    email,
    provider,
    order_id: orderId,
    active: true,
    created_at: new Date().toISOString(),
  };
  if (env.PERPEDGE_KV) {
    await env.PERPEDGE_KV.put(`license:${key}`, JSON.stringify(record));
    await env.PERPEDGE_KV.put(`customer:${email.toLowerCase()}`, key);
  }

  const tgInvite = env.PRO_TELEGRAM_INVITE_URL || "https://t.me/PerpEdgeAlerts";
  await sendEmailResend(env, {
    to: email,
    subject: "Your PerpEdge Pro Access Key + VIP Telegram Alert Channel",
    html: `
      <div style="font-family:sans-serif;background:#060a13;color:#f1f5f9;padding:24px;border-radius:12px;">
        <h2 style="color:#34d399;">Welcome to PerpEdge Pro!</h2>
        <p>Your payment via <strong>${provider}</strong> is confirmed. Here is your instant access key:</p>
        <div style="background:#0c1322;border:1px solid #10b981;padding:14px;font-family:monospace;font-size:18px;color:#6ee7b7;border-radius:8px;margin:14px 0;">
          ${key}
        </div>
        <p><strong>How to activate:</strong> Click "Unlock Pro" on perpedge.io and paste your key to unlock all 25+ perpetual spreads and CSV exports.</p>
        <p><strong>Private VIP Telegram Alerts (&ge;15% APR):</strong> <a href="${tgInvite}" style="color:#22d3ee;">Join Pro Channel →</a></p>
      </div>
    `,
  });
  return record;
}

export default {
  async fetch(request, env) {
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: CORS_HEADERS });
    }

    const url = new URL(request.url);
    const path = url.pathname;

    // 1) Email lead capture
    if (path === "/api/subscribe" && request.method === "POST") {
      try {
        const body = await request.json();
        const email = String(body.email || "").trim().toLowerCase();
        if (!email || !email.includes("@")) {
          return jsonResp({ error: "Invalid email" }, 400);
        }
        if (env.PERPEDGE_KV) {
          await env.PERPEDGE_KV.put(
            `lead:${email}`,
            JSON.stringify({ email, source: body.source || "/", subscribed_at: new Date().toISOString() })
          );
        }
        await sendEmailResend(env, {
          to: email,
          subject: "Welcome to PerpEdge — Daily Funding Arb Digest + Risk Rules",
          html: `
            <div style="font-family:sans-serif;background:#060a13;color:#f1f5f9;padding:24px;border-radius:12px;">
              <h2 style="color:#34d399;">You're in — PerpEdge Daily Funding Digest</h2>
              <p>Every day when cross-exchange perpetual funding spreads spike above 30% APR across Hyperliquid, Binance, Bybit &amp; OKX, you'll receive the clean spread table + fee break-even math.</p>
              <p><strong>3 Golden Perp Risk Rules:</strong></p>
              <ul>
                <li>Never exceed 2x–3x leverage on delta-neutral altcoin carry legs.</li>
                <li>Confirm round-trip taker fees before entering (prefer limit/maker legs).</li>
                <li>Size directional trades with Half-Kelly or &le;1.5% account equity risk.</li>
              </ul>
            </div>
          `,
        });
        return jsonResp({ ok: true });
      } catch (err) {
        return jsonResp({ error: "Malformed request" }, 400);
      }
    }

    // 2) Verify Pro license key
    if (path === "/api/verify-key" && request.method === "GET") {
      const key = (url.searchParams.get("key") || "").trim();
      if (!key) return jsonResp({ valid: false }, 400);
      if (env.PERPEDGE_KV) {
        const raw = await env.PERPEDGE_KV.get(`license:${key}`);
        if (raw) {
          const parsed = JSON.parse(raw);
          return jsonResp({ valid: Boolean(parsed.active), tier: "pro" });
        }
      }
      return jsonResp({ valid: false });
    }

    // 3) Polar.sh Merchant of Record Webhook (Standard Webhooks verification)
    if (path === "/api/webhooks/polar" && request.method === "POST") {
      const rawBody = await request.text();
      if (env.POLAR_WEBHOOK_SECRET) {
        const msgId = request.headers.get("webhook-id") || "";
        const msgTs = request.headers.get("webhook-timestamp") || "";
        const providedSig = request.headers.get("webhook-signature") || "";
        const expected = await hmacSha256Base64(env.POLAR_WEBHOOK_SECRET, `${msgId}.${msgTs}.${rawBody}`);
        if (!providedSig.includes(`v1,${expected}`)) {
          return jsonResp({ error: "Invalid webhook signature" }, 401);
        }
      }
      const event = JSON.parse(rawBody);
      const eventType = event.type || "";
      if (["order.paid", "subscription.active", "checkout.updated"].includes(eventType)) {
        const email = event.data?.customer?.email || event.data?.customer_email || "";
        const orderId = event.data?.id || "polar-order";
        if (email) {
          const rec = await provisionProCustomer(env, email, "Polar.sh", orderId);
          return jsonResp({ ok: true, key_issued: rec.key.slice(0, 10) + "..." });
        }
      }
      return jsonResp({ ok: true, ignored: eventType });
    }

    // 4) NOWPayments USDC/USDT Crypto Webhook (HMAC-SHA512 IPN verification)
    if (path === "/api/webhooks/nowpayments" && request.method === "POST") {
      const rawBody = await request.text();
      const payload = JSON.parse(rawBody);
      if (env.NOWPAYMENTS_IPN_SECRET) {
        const provided = (request.headers.get("x-nowpayments-sig") || "").toLowerCase();
        const sortedPayload = Object.keys(payload)
          .sort()
          .reduce((acc, k) => {
            acc[k] = payload[k];
            return acc;
          }, {});
        const expected = await hmacSha512Hex(env.NOWPAYMENTS_IPN_SECRET, JSON.stringify(sortedPayload));
        if (provided !== expected) {
          return jsonResp({ error: "Invalid IPN signature" }, 401);
        }
      }
      if (payload.payment_status === "finished" || payload.payment_status === "confirmed") {
        const email = payload.order_description || payload.customer_email || "";
        if (email.includes("@")) {
          const rec = await provisionProCustomer(env, email, "NOWPayments USDC", String(payload.payment_id || ""));
          return jsonResp({ ok: true, key_issued: rec.key.slice(0, 10) + "..." });
        }
      }
      return jsonResp({ ok: true, status: payload.payment_status || "pending" });
    }

    return jsonResp({ error: "Not found" }, 404);
  },
};
