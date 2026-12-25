"""Production HTML, CSS, and interactive JS templates for PerpEdge pSEO Micro-SaaS."""

import html
import json
from typing import Dict, Any, List, Optional


def esc(val: Any) -> str:
    return html.escape(str(val), quote=True)


def fmt_price(p: float) -> str:
    if p == 0:
        return "$0.00"
    if p < 0.0001:
        return f"${p:.8f}"
    if p < 0.001:
        return f"${p:.7f}"
    if p < 1:
        return f"${p:.4f}"
    return f"${p:,.2f}"


SITE_CSS = """/* PerpEdge — Institutional Dark Quant Fintech Theme */
:root {
  --bg: #060a13;
  --surface: #0c1322;
  --surface-2: #111b2e;
  --surface-hover: #16233b;
  --border: #1e293b;
  --border-bright: #2d3f5e;
  --text: #f1f5f9;
  --text-soft: #cbd5e1;
  --muted: #8b9bb4;
  --emerald: #10b981;
  --emerald-soft: rgba(16, 185, 129, 0.14);
  --cyan: #06b6d4;
  --cyan-soft: rgba(6, 182, 212, 0.14);
  --rose: #f43f5e;
  --rose-soft: rgba(244, 63, 94, 0.14);
  --amber: #f59e0b;
  --amber-soft: rgba(245, 158, 11, 0.14);
  --radius: 14px;
  --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  --sans: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
}

* { box-sizing: border-box; margin: 0; padding: 0; }
html { scroll-behavior: smooth; }
body {
  background: radial-gradient(circle at 85% -10%, rgba(16, 185, 129, 0.09), transparent 42%),
              radial-gradient(circle at 10% 10%, rgba(6, 182, 212, 0.07), transparent 36%),
              var(--bg);
  color: var(--text);
  font-family: var(--sans);
  line-height: 1.55;
  min-height: 100vh;
}
a { color: inherit; text-decoration: none; }
.mono { font-family: var(--mono); font-variant-numeric: tabular-nums; }
.container { max-width: 1180px; margin: 0 auto; padding: 0 20px; }

/* Top Ticker */
.ticker {
  background: #04070e;
  border-bottom: 1px solid var(--border);
  font-size: 12.5px;
  color: var(--muted);
  padding: 8px 0;
}
.ticker-inner {
  display: flex; align-items: center; justify-content: space-between;
  gap: 12px; flex-wrap: wrap;
}
.pulse-dot {
  display: inline-block; width: 8px; height: 8px; border-radius: 50%;
  background: var(--emerald); box-shadow: 0 0 10px var(--emerald); margin-right: 7px;
}

/* Navbar */
.nav {
  position: sticky; top: 0; z-index: 40;
  background: rgba(6, 10, 19, 0.86);
  backdrop-filter: blur(14px);
  border-bottom: 1px solid var(--border);
}
.nav-inner {
  display: flex; align-items: center; justify-content: space-between;
  height: 66px; gap: 16px;
}
.brand {
  display: flex; align-items: center; gap: 10px;
  font-weight: 800; font-size: 19px; letter-spacing: -0.02em;
}
.brand-mark {
  width: 32px; height: 32px; border-radius: 9px;
  background: linear-gradient(135deg, var(--emerald), var(--cyan));
  display: grid; place-items: center; font-weight: 900; color: #041019; font-size: 15px;
}
.nav-links { display: flex; align-items: center; gap: 22px; font-size: 14px; color: var(--text-soft); }
.nav-links a:hover { color: #fff; }
.nav-actions { display: flex; align-items: center; gap: 10px; }

/* Buttons */
.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 7px;
  padding: 10px 16px; border-radius: 10px; font-weight: 600; font-size: 13.5px;
  cursor: pointer; border: 1px solid transparent; transition: all 0.16s ease;
}
.btn-primary {
  background: linear-gradient(135deg, #10b981, #06b6d4);
  color: #04131c; font-weight: 700;
}
.btn-primary:hover { filter: brightness(1.08); transform: translateY(-1px); }
.btn-secondary {
  background: var(--surface-2); border-color: var(--border-bright); color: var(--text);
}
.btn-secondary:hover { background: var(--surface-hover); border-color: var(--emerald); }
.btn-sm { padding: 6px 11px; font-size: 12px; border-radius: 8px; }
.btn-ghost { background: transparent; border-color: var(--border); color: var(--text-soft); }
.btn-ghost:hover { border-color: var(--cyan); color: #fff; }

/* Hero */
.hero { padding: 48px 0 32px; }
.eyebrow {
  display: inline-flex; align-items: center; gap: 8px;
  padding: 5px 12px; border-radius: 999px;
  background: var(--emerald-soft); border: 1px solid rgba(16, 185, 129, 0.35);
  color: #6ee7b7; font-size: 12px; font-weight: 700; letter-spacing: 0.03em; text-transform: uppercase;
  margin-bottom: 16px;
}
h1 {
  font-size: clamp(28px, 4.2vw, 46px);
  line-height: 1.12; letter-spacing: -0.03em; font-weight: 850; margin-bottom: 14px;
}
.gradient-text {
  background: linear-gradient(90deg, #34d399, #22d3ee);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.lead { color: var(--muted); font-size: 16.5px; max-width: 720px; margin-bottom: 24px; }

/* KPI Row */
.kpi-grid {
  display: grid; grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px; margin: 22px 0 32px;
}
.kpi-card {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: var(--radius); padding: 18px;
}
.kpi-label { font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }
.kpi-val { font-size: 26px; font-weight: 800; margin-top: 6px; }
.kpi-sub { font-size: 12px; color: var(--muted); margin-top: 4px; }
.pos { color: #34d399; }
.neg { color: #fb7185; }
.warn { color: #fbbf24; }
.cyan { color: #22d3ee; }

/* Panels & Tables */
.panel {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: 16px; padding: 22px; margin-bottom: 26px;
}
.panel-header {
  display: flex; align-items: center; justify-content: space-between;
  gap: 12px; flex-wrap: wrap; margin-bottom: 18px;
}
.panel-title { font-size: 19px; font-weight: 750; letter-spacing: -0.01em; }
.table-wrap { overflow-x: auto; position: relative; }
table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
th {
  text-align: left; padding: 11px 12px; color: var(--muted);
  font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.05em;
  border-bottom: 1px solid var(--border); white-space: nowrap;
}
td {
  padding: 13px 12px; border-bottom: 1px solid rgba(30, 41, 59, 0.65);
  white-space: nowrap; vertical-align: middle;
}
tr:hover td { background: rgba(22, 35, 59, 0.45); }
.pill {
  display: inline-flex; align-items: center; padding: 3px 9px; border-radius: 7px;
  font-size: 12px; font-weight: 700;
}
.pill-long { background: var(--emerald-soft); color: #6ee7b7; border: 1px solid rgba(16,185,129,0.3); }
.pill-short { background: var(--rose-soft); color: #fda4af; border: 1px solid rgba(244,63,94,0.3); }
.pill-neutral { background: var(--surface-2); color: var(--text-soft); border: 1px solid var(--border-bright); }

/* Paywall blur for rows > 6 */
.pro-locked-row td { filter: blur(5px); user-select: none; pointer-events: none; opacity: 0.55; }
.paywall-banner {
  margin-top: -12px; position: relative; z-index: 5;
  background: linear-gradient(180deg, rgba(12,19,34,0.65), rgba(12,19,34,0.98) 38%);
  border: 1px solid rgba(16, 185, 129, 0.35);
  border-radius: 14px; padding: 26px; text-align: center;
}

/* Interactive Calculators */
.calc-grid { display: grid; grid-template-columns: 1.05fr 0.95fr; gap: 22px; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.field { display: flex; flex-direction: column; gap: 6px; }
.field label { font-size: 12.5px; color: var(--muted); font-weight: 600; }
.field input, .field select {
  background: #070c17; border: 1px solid var(--border-bright); color: var(--text);
  border-radius: 10px; padding: 10px 12px; font-size: 14px; font-family: var(--mono);
}
.field input:focus, .field select:focus { outline: none; border-color: var(--emerald); }
.toggle-group { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.toggle-btn {
  padding: 10px; border-radius: 10px; border: 1px solid var(--border-bright);
  background: #070c17; color: var(--muted); font-weight: 700; cursor: pointer;
}
.toggle-btn.active-long { background: var(--emerald-soft); border-color: var(--emerald); color: #6ee7b7; }
.toggle-btn.active-short { background: var(--rose-soft); border-color: var(--rose); color: #fda4af; }
.result-box {
  background: linear-gradient(160deg, #0b1426, #08101e);
  border: 1px solid var(--border-bright); border-radius: 14px; padding: 20px;
  display: flex; flex-direction: column; justify-content: space-between; gap: 14px;
}
.result-main { font-size: 34px; font-weight: 850; letter-spacing: -0.02em; }
.result-rows { display: grid; gap: 10px; }
.result-row {
  display: flex; justify-content: space-between; align-items: center;
  padding-bottom: 8px; border-bottom: 1px dashed rgba(45, 63, 94, 0.7); font-size: 13.5px;
}
.safety-track { height: 10px; background: #1e293b; border-radius: 99px; overflow: hidden; margin-top: 6px; }
.safety-fill { height: 100%; background: linear-gradient(90deg, var(--rose), var(--amber), var(--emerald)); transition: width 0.2s; }

/* Cards Grid */
.cards-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
.cards-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
.card {
  background: var(--surface-2); border: 1px solid var(--border);
  border-radius: 14px; padding: 18px; display: flex; flex-direction: column; gap: 10px;
}
.card:hover { border-color: var(--border-bright); }
.chip-list { display: flex; flex-wrap: wrap; gap: 8px; }
.chip {
  padding: 6px 12px; border-radius: 999px; font-size: 12.5px; font-weight: 600;
  background: var(--surface-2); border: 1px solid var(--border); color: var(--text-soft);
}
.chip:hover { border-color: var(--emerald); color: #fff; }

/* Lead Capture */
.lead-strip {
  background: linear-gradient(135deg, rgba(16,185,129,0.12), rgba(6,182,212,0.10));
  border: 1px solid rgba(16,185,129,0.35);
  border-radius: 16px; padding: 26px; margin: 28px 0;
  display: flex; align-items: center; justify-content: space-between; gap: 20px; flex-wrap: wrap;
}
.lead-form { display: flex; gap: 10px; flex-wrap: wrap; }
.lead-form input {
  min-width: 250px; background: #060a13; border: 1px solid var(--border-bright);
  color: #fff; border-radius: 10px; padding: 11px 14px; font-size: 14px;
}

/* FAQ & Breadcrumb */
.breadcrumb { font-size: 12.5px; color: var(--muted); margin-bottom: 14px; display: flex; gap: 8px; flex-wrap: wrap; }
.faq-item { border-bottom: 1px solid var(--border); padding: 14px 0; }
.faq-item h3 { font-size: 15.5px; margin-bottom: 6px; color: #fff; }
.faq-item p { font-size: 14px; color: var(--muted); }

/* Modal */
.modal-backdrop {
  position: fixed; inset: 0; background: rgba(2, 6, 15, 0.8); backdrop-filter: blur(8px);
  display: none; align-items: center; justify-content: center; z-index: 100; padding: 20px;
}
.modal-backdrop.open { display: flex; }
.modal {
  background: var(--surface); border: 1px solid var(--border-bright);
  border-radius: 18px; max-width: 540px; width: 100%; padding: 26px;
}

footer {
  border-top: 1px solid var(--border); margin-top: 48px; padding: 34px 0 46px;
  color: var(--muted); font-size: 13px;
}
.footer-grid { display: grid; grid-template-columns: 2fr 1fr 1fr 1fr; gap: 24px; margin-bottom: 24px; }
.footer-grid h4 { color: var(--text); font-size: 13.5px; margin-bottom: 10px; }
.footer-grid ul { list-style: none; display: grid; gap: 7px; }
.footer-grid a:hover { color: var(--emerald); }

@media (max-width: 900px) {
  .kpi-grid { grid-template-columns: repeat(2, 1fr); }
  .calc-grid, .cards-3, .cards-2, .footer-grid { grid-template-columns: 1fr; }
  .nav-links { display: none; }
}
@media (max-width: 540px) {
  .form-grid { grid-template-columns: 1fr; }
}
"""

SITE_JS = """/* PerpEdge Interactive Terminal Engine (Zero Dependencies) */
(function () {
  const PRO_KEY_STORAGE = "perpedge_pro_key";

  function isProUnlocked() {
    const k = localStorage.getItem(PRO_KEY_STORAGE);
    return Boolean(k && k.length >= 6);
  }

  function applyProState() {
    const unlocked = isProUnlocked();
    document.querySelectorAll(".pro-locked-row").forEach((el) => {
      if (unlocked) el.classList.remove("pro-locked-row");
    });
    const paywall = document.getElementById("screener-paywall");
    if (paywall && unlocked) {
      paywall.innerHTML = '<div class="pos mono" style="font-weight:700;">PRO ACTIVE · Full 25-Asset Screener &amp; CSV Export Unlocked</div>';
    }
  }

  window.openProModal = function () {
    const m = document.getElementById("pro-modal");
    if (m) m.classList.add("open");
  };
  window.closeProModal = function () {
    const m = document.getElementById("pro-modal");
    if (m) m.classList.remove("open");
  };

  window.activateProKey = async function (e) {
    e.preventDefault();
    const input = document.getElementById("pro-key-input");
    const msg = document.getElementById("pro-key-msg");
    if (!input) return;
    const key = input.value.trim();
    if (key.length < 6) {
      msg.textContent = "Please enter a valid Pro license key (starts with PE-PRO-).";
      msg.className = "neg";
      return;
    }
    try {
      const resp = await fetch("/api/verify-key?key=" + encodeURIComponent(key));
      if (resp.ok) {
        const data = await resp.json();
        if (data.valid) {
          localStorage.setItem(PRO_KEY_STORAGE, key);
          applyProState();
          msg.textContent = "Pro license verified! All rows unlocked.";
          msg.className = "pos";
          setTimeout(window.closeProModal, 900);
          return;
        }
      }
    } catch (_) {
      // Static local preview fallback for PE-PRO- demo keys
      if (key.toUpperCase().startsWith("PE-PRO-")) {
        localStorage.setItem(PRO_KEY_STORAGE, key);
        applyProState();
        msg.textContent = "Pro key activated locally! Full screener unlocked.";
        msg.className = "pos";
        setTimeout(window.closeProModal, 900);
        return;
      }
    }
    msg.textContent = "Key not recognized. Complete checkout above to receive your instant key.";
    msg.className = "neg";
  };

  /* CSV Export */
  window.exportOpportunitiesCSV = function () {
    if (!isProUnlocked()) {
      window.openProModal();
      return;
    }
    const rows = [["Symbol", "LongVenue", "LongAPR%", "ShortVenue", "ShortAPR%", "SpreadAPR%", "BreakEvenHours", "Net30dUSD($10k)"]];
    document.querySelectorAll("#arb-table tbody tr").forEach((tr) => {
      const d = tr.dataset;
      if (d.symbol) {
        rows.push([d.symbol, d.long, d.longApr, d.short, d.shortApr, d.spread, d.be, d.net30]);
      }
    });
    const csv = rows.map((r) => r.join(",")).join("\\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "perpedge_funding_arbitrage.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  /* Filter Screener Table */
  window.filterScreener = function () {
    const q = (document.getElementById("screener-search")?.value || "").toLowerCase();
    const sector = (document.getElementById("screener-sector")?.value || "ALL");
    document.querySelectorAll("#arb-table tbody tr").forEach((tr) => {
      const sym = (tr.dataset.symbol || "").toLowerCase();
      const sec = (tr.dataset.sector || "");
      const okQ = !q || sym.includes(q) || sec.toLowerCase().includes(q);
      const okS = sector === "ALL" || sec === sector;
      tr.style.display = (okQ && okS) ? "" : "none";
    });
  };

  /* Live Client-Side Hyperliquid Refresh (CORS-enabled public API) */
  window.refreshLiveHyperliquid = async function (btn) {
    if (btn) btn.textContent = "Syncing live feed...";
    try {
      const res = await fetch("https://api.hyperliquid.xyz/info", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ type: "metaAndAssetCtxs" }),
      });
      if (!res.ok) throw new Error("Feed unreachable");
      const json = await res.json();
      const uni = json[0]?.universe || [];
      const ctxs = json[1] || [];
      const liveMap = {};
      uni.forEach((m, i) => {
        const c = ctxs[i];
        if (c && m.name) {
          liveMap[m.name.toUpperCase()] = {
            apr: (parseFloat(c.funding) * 24 * 365 * 100),
            px: parseFloat(c.markPx),
          };
        }
      });
      let updated = 0;
      document.querySelectorAll("[data-hl-coin]").forEach((el) => {
        const sym = el.dataset.hlCoin;
        if (liveMap[sym]) {
          el.textContent = (liveMap[sym].apr >= 0 ? "+" : "") + liveMap[sym].apr.toFixed(1) + "%";
          updated++;
        }
      });
      if (btn) btn.textContent = updated > 0 ? "Live Synced (" + updated + " pairs)" : "Synced Snapshot";
    } catch (_) {
      if (btn) btn.textContent = "Using Fresh Snapshot";
    }
  };

  /* Lead Capture Form */
  document.querySelectorAll(".js-lead-form").forEach((form) => {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const emailInput = form.querySelector('input[type="email"]');
      const status = form.parentElement.querySelector(".js-lead-status");
      const email = emailInput.value.trim();
      if (!email || !email.includes("@")) return;
      if (status) status.textContent = "Subscribing...";
      try {
        const r = await fetch("/api/subscribe", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email, source: window.location.pathname }),
        });
        if (!r.ok) throw new Error("offline");
        if (status) status.textContent = "Confirmed! Check your inbox for the Daily Funding Arb Digest + Risk Sheet.";
      } catch (_) {
        localStorage.setItem("perpedge_lead_email", email);
        if (status) status.textContent = "Saved! You're on the Daily 30%+ Funding Arb Digest list.";
      }
      emailInput.value = "";
    });
  });

  /* 1) Funding Arbitrage Simulator */
  function initArbSim() {
    const root = document.getElementById("arb-sim");
    if (!root) return;
    function calc() {
      const notional = parseFloat(document.getElementById("sim-notional").value) || 10000;
      const days = parseFloat(document.getElementById("sim-days").value) || 30;
      const longApr = parseFloat(document.getElementById("sim-long-apr").value) || 0;
      const shortApr = parseFloat(document.getElementById("sim-short-apr").value) || 0;
      const feeMode = document.getElementById("sim-fee-mode").value;
      const longBps = parseFloat(root.dataset[feeMode === "maker" ? "longMaker" : "longTaker"]) || 3.5;
      const shortBps = parseFloat(root.dataset[feeMode === "maker" ? "shortMaker" : "shortTaker"]) || 5.0;

      const spreadApr = shortApr - longApr;
      const rtFeePct = ((2 * longBps) + (2 * shortBps)) / 100;
      const totalFees = notional * (rtFeePct / 100);
      const grossUsd = notional * ((spreadApr / 365) / 100) * days;
      const netUsd = grossUsd - totalFees;
      const hourlyPct = spreadApr / 8760;
      const beHours = hourlyPct > 0 ? (rtFeePct / hourlyPct) : null;

      document.getElementById("sim-out-net").textContent = (netUsd >= 0 ? "+$" : "-$") + Math.abs(netUsd).toFixed(2);
      document.getElementById("sim-out-net").className = "result-main mono " + (netUsd >= 0 ? "pos" : "neg");
      document.getElementById("sim-out-spread").textContent = (spreadApr >= 0 ? "+" : "") + spreadApr.toFixed(2) + "% APR";
      document.getElementById("sim-out-gross").textContent = "$" + grossUsd.toFixed(2);
      document.getElementById("sim-out-fees").textContent = "-$" + totalFees.toFixed(2) + " (" + rtFeePct.toFixed(3) + "%)";
      document.getElementById("sim-out-be").textContent = beHours ? beHours.toFixed(1) + " hours (" + (beHours / 24).toFixed(1) + "d)" : "Negative spread";
    }
    root.querySelectorAll("input, select").forEach((el) => el.addEventListener("input", calc));
    calc();
  }

  /* 2) Perpetual Liquidation Calculator */
  function initLiqCalc() {
    const root = document.getElementById("liq-calc");
    if (!root) return;
    let side = "long";
    const btnLong = document.getElementById("liq-btn-long");
    const btnShort = document.getElementById("liq-btn-short");

    function updateToggle() {
      btnLong.className = "toggle-btn " + (side === "long" ? "active-long" : "");
      btnShort.className = "toggle-btn " + (side === "short" ? "active-short" : "");
      calc();
    }
    btnLong.addEventListener("click", () => { side = "long"; updateToggle(); });
    btnShort.addEventListener("click", () => { side = "short"; updateToggle(); });

    function calc() {
      const entry = parseFloat(document.getElementById("liq-entry").value) || 1;
      const lev = Math.max(1, parseFloat(document.getElementById("liq-lev").value) || 10);
      const notional = parseFloat(document.getElementById("liq-notional").value) || 10000;
      const extra = Math.max(0, parseFloat(document.getElementById("liq-extra").value) || 0);
      const mmr = (parseFloat(document.getElementById("liq-mmr").value) || 0.5) / 100;
      const feeRate = (parseFloat(document.getElementById("liq-fee").value) || 5) / 10000;

      const initMargin = notional / lev;
      const totalCollat = initMargin + extra;
      const ratio = totalCollat / notional;
      let liqPx = 0;
      let distPct = 0;
      if (side === "long") {
        liqPx = Math.max(0, entry * (1 - ratio) / (1 - (mmr + feeRate)));
        distPct = ((entry - liqPx) / entry) * 100;
      } else {
        liqPx = entry * (1 + ratio) / (1 + (mmr + feeRate));
        distPct = ((liqPx - entry) / entry) * 100;
      }
      const decimals = entry < 0.01 ? 7 : entry < 1 ? 4 : 2;
      document.getElementById("liq-out-price").textContent = "$" + liqPx.toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
      document.getElementById("liq-out-dist").textContent = distPct.toFixed(2) + "% away from entry";
      document.getElementById("liq-out-margin").textContent = "$" + initMargin.toFixed(2);
      document.getElementById("liq-out-qty").textContent = (notional / entry).toFixed(4);
      document.getElementById("liq-out-mm").textContent = "$" + (notional * mmr).toFixed(2);
      const bar = document.getElementById("liq-safety-bar");
      if (bar) bar.style.width = Math.min(100, Math.max(4, distPct * 2.5)) + "%";
    }
    root.querySelectorAll("input, select").forEach((el) => el.addEventListener("input", calc));
    updateToggle();
  }

  /* 3) Position Size & Kelly Calculator */
  function initPosCalc() {
    const root = document.getElementById("pos-calc");
    if (!root) return;
    function calc() {
      const bal = parseFloat(document.getElementById("pos-bal").value) || 10000;
      const riskPct = parseFloat(document.getElementById("pos-risk").value) || 1.5;
      const entry = parseFloat(document.getElementById("pos-entry").value) || 100;
      const sl = parseFloat(document.getElementById("pos-sl").value) || 95;
      const tp = parseFloat(document.getElementById("pos-tp").value) || 115;
      const lev = Math.max(1, parseFloat(document.getElementById("pos-lev").value) || 5);
      const wr = (parseFloat(document.getElementById("pos-wr").value) || 50) / 100;

      const stopDist = Math.abs(entry - sl);
      if (stopDist < 1e-12) return;
      const isLong = entry > sl;
      const riskUsd = bal * (riskPct / 100);
      const qty = riskUsd / stopDist;
      const notional = qty * entry;
      const marginReq = notional / lev;
      const tpDist = isLong ? (tp - entry) : (entry - tp);
      const rr = Math.max(0, tpDist / stopDist);
      const profitUsd = riskUsd * rr;
      const kelly = rr > 0 ? Math.max(0, (wr - (1 - wr) / rr) * 100) : 0;

      document.getElementById("pos-out-notional").textContent = "$" + notional.toLocaleString(undefined, { maximumFractionDigits: 2 });
      document.getElementById("pos-out-dir").textContent = isLong ? "LONG SETUP" : "SHORT SETUP";
      document.getElementById("pos-out-dir").className = "pill " + (isLong ? "pill-long" : "pill-short");
      document.getElementById("pos-out-qty").textContent = qty.toFixed(4);
      document.getElementById("pos-out-risk").textContent = "$" + riskUsd.toFixed(2) + " (" + ((stopDist / entry) * 100).toFixed(2) + "% SL)";
      document.getElementById("pos-out-margin").textContent = "$" + marginReq.toFixed(2) + " @ " + lev + "x";
      document.getElementById("pos-out-rr").textContent = rr.toFixed(2) + "R (+$" + profitUsd.toFixed(2) + ")";
      document.getElementById("pos-out-kelly").textContent = (kelly / 2).toFixed(2) + "% (Half-Kelly)";
    }
    root.querySelectorAll("input").forEach((el) => el.addEventListener("input", calc));
    calc();
  }

  /* 4) Exchange Fee Comparator */
  function initFeeCalc() {
    const root = document.getElementById("fee-calc");
    if (!root) return;
    function calc() {
      const vol = parseFloat(document.getElementById("fee-vol").value) || 500000;
      const makerPct = Math.min(100, Math.max(0, parseFloat(document.getElementById("fee-maker").value) || 40)) / 100;
      const takerPct = 1 - makerPct;
      let worstAnnual = 0;
      const items = [];
      root.querySelectorAll("[data-ex-row]").forEach((tr) => {
        const mBps = parseFloat(tr.dataset.makerBps);
        const tBps = parseFloat(tr.dataset.takerBps);
        const blended = (makerPct * mBps) + (takerPct * tBps);
        const monthly = vol * (blended / 10000);
        const annual = monthly * 12;
        if (annual > worstAnnual) worstAnnual = annual;
        items.push({ tr, blended, monthly, annual });
      });
      items.forEach((it) => {
        it.tr.querySelector(".js-blended").textContent = it.blended.toFixed(2) + " bps";
        it.tr.querySelector(".js-monthly").textContent = "$" + it.monthly.toLocaleString(undefined, { maximumFractionDigits: 0 }) + "/mo";
        it.tr.querySelector(".js-annual").textContent = "$" + it.annual.toLocaleString(undefined, { maximumFractionDigits: 0 }) + "/yr";
        const sav = worstAnnual - it.annual;
        it.tr.querySelector(".js-savings").textContent = sav > 0 ? "Save $" + sav.toLocaleString(undefined, { maximumFractionDigits: 0 }) + "/yr" : "Baseline";
      });
    }
    root.querySelectorAll("input").forEach((el) => el.addEventListener("input", calc));
    calc();
  }

  document.addEventListener("DOMContentLoaded", () => {
    applyProState();
    initArbSim();
    initLiqCalc();
    initPosCalc();
    initFeeCalc();
  });
})();
"""


def render_base_layout(
    *,
    title: str,
    description: str,
    canonical_path: str,
    body_html: str,
    site_cfg: Dict[str, Any],
    snapshot: Dict[str, Any],
    affiliates_cfg: Dict[str, Any],
    coins_cfg: List[Dict[str, Any]],
    json_ld: Optional[Dict[str, Any]] = None,
    depth: int = 0,
) -> str:
    prefix = "../" * depth
    home_href = prefix if prefix else "./"
    domain = site_cfg["domain"].rstrip("/")
    canonical_url = f"{domain}{canonical_path}"
    top_opp = snapshot["opportunities"][0] if snapshot.get("opportunities") else None
    ticker_text = (
        f"Top Live Spread: <strong>{esc(top_opp['symbol'])} +{top_opp['spread_apr']:.1f}% APR</strong> "
        f"(Long {esc(top_opp['long_venue_name'])} / Short {esc(top_opp['short_venue_name'])})"
        if top_opp
        else "Live Perpetual Funding Radar Active"
    )
    ld_tag = (
        f'<script type="application/ld+json">{json.dumps(json_ld, ensure_ascii=False)}</script>'
        if json_ld
        else ""
    )
    pricing = site_cfg["pricing"]
    brand = esc(site_cfg["brand_name"])
    usdc_url = (pricing.get("usdc_checkout_url") or "").strip()
    usdc_modal_btn = (
        f'<a href="{esc(usdc_url)}" target="_blank" rel="noopener" class="btn btn-ghost" style="width:100%;margin-bottom:16px;">Prefer Crypto? Pay with USDC / USDT (Instant Activation)</a>'
        if usdc_url and "REPLACE_WITH" not in usdc_url
        else ""
    )

    popular_funding = "".join(
        f'<li><a href="{prefix}funding-rate/{c["slug"]}/">{esc(c["symbol"])} Funding Rate Arb</a></li>'
        for c in coins_cfg[:6]
    )
    popular_liq = "".join(
        f'<li><a href="{prefix}liquidation-calculator/{c["slug"]}/">{esc(c["symbol"])} Liquidation Calculator</a></li>'
        for c in coins_cfg[:6]
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta name="google-site-verification" content="RgEeDqO3V6grmOCV0rBXMUpD5ZbbsX4u5rqUyjrgZIQ" />
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}" />
  <link rel="canonical" href="{esc(canonical_url)}" />
  <meta property="og:type" content="website" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(description)}" />
  <meta property="og:url" content="{esc(canonical_url)}" />
  <meta property="og:image" content="{domain}/cards/daily_arb_landscape.svg" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:site" content="{esc(site_cfg['twitter_handle'])}" />
  <meta name="twitter:title" content="{esc(title)}" />
  <meta name="twitter:description" content="{esc(description)}" />
  <link rel="icon" href="{prefix}favicon.svg" type="image/svg+xml" />
  <link rel="stylesheet" href="{prefix}assets/style.css" />
  {ld_tag}
</head>
<body>
  <div class="ticker">
    <div class="container ticker-inner">
      <div><span class="pulse-dot"></span>{ticker_text}</div>
      <div class="mono">Updated {esc(snapshot['generated_at_utc'][:16].replace('T', ' '))} UTC · <a href="{prefix}pro/" class="pos">Get Real-Time Telegram Alerts →</a></div>
    </div>
  </div>

  <header class="nav">
    <div class="container nav-inner">
      <a href="{home_href}" class="brand">
        <span class="brand-mark">PE</span>
        <span>{brand}</span>
      </a>
      <nav class="nav-links">
        <a href="{home_href}">Funding Screener</a>
        <a href="{prefix}liquidation-calculator/btc/">Liquidation Calc</a>
        <a href="{prefix}position-size-calculator/btc/">Position Sizing</a>
        <a href="{prefix}compare/hyperliquid-vs-bybit/">Exchange Fees</a>
        <a href="{prefix}pro/">Pro &amp; Risk Kit</a>
      </nav>
      <div class="nav-actions">
        <a href="{esc(site_cfg['telegram_channel'])}" target="_blank" rel="noopener" class="btn btn-ghost btn-sm">Free Alerts</a>
        <button type="button" onclick="openProModal()" class="btn btn-primary btn-sm">Unlock Pro · ${pricing['pro_monthly_usd']}/mo</button>
      </div>
    </div>
  </header>

  <main class="container">
    {body_html}

    <section class="lead-strip">
      <div>
        <div class="eyebrow" style="margin-bottom:8px;">Free Automated Alpha</div>
        <h2 style="font-size:22px;margin-bottom:4px;">Daily 30%+ Funding Arbitrage Digest + Perp Risk Cheat Sheet</h2>
        <p style="color:var(--muted);font-size:14px;">Sent automatically once daily when cross-exchange spreads spike. Zero spam, unsubscribe in 1 click.</p>
      </div>
      <div>
        <form class="lead-form js-lead-form">
          <input type="email" required placeholder="trader@domain.com" aria-label="Email address" />
          <button type="submit" class="btn btn-primary">Send Free Digest</button>
        </form>
        <div class="js-lead-status mono" style="font-size:12px;color:#6ee7b7;margin-top:8px;"></div>
      </div>
    </section>
  </main>

  <footer>
    <div class="container">
      <div class="footer-grid">
        <div>
          <div class="brand" style="margin-bottom:10px;"><span class="brand-mark">PE</span><span>{brand}</span></div>
          <p style="max-width:340px;">Automated perpetual futures intelligence across 9 leading CEX &amp; DEX venues (Hyperliquid, OKX, Kraken, Gate.io, Bitget, KuCoin, dYdX, Binance &amp; Bybit). Built for quantitative traders who measure fees, carry, and liquidation risk before clicking execute.</p>
          <p style="margin-top:10px;font-size:11.5px;color:#64748b;">Disclaimer: Informational tools only, not financial advice. Perpetual futures carry high risk of loss. Some exchange links are partner referral links that give you fee discounts at no extra cost.</p>
        </div>
        <div>
          <h4>Funding Arbitrage</h4>
          <ul>{popular_funding}</ul>
        </div>
        <div>
          <h4>Risk Calculators</h4>
          <ul>{popular_liq}</ul>
        </div>
        <div>
          <h4>Compare &amp; Pro</h4>
          <ul>
            <li><a href="{prefix}compare/hyperliquid-vs-bybit/">Hyperliquid vs Bybit</a></li>
            <li><a href="{prefix}compare/hyperliquid-vs-kraken/">Hyperliquid vs Kraken</a></li>
            <li><a href="{prefix}compare/hyperliquid-vs-dydx/">Hyperliquid vs dYdX</a></li>
            <li><a href="{prefix}compare/okx-vs-gateio/">OKX vs Gate.io</a></li>
            <li><a href="{prefix}pro/">Pro Alerts (${pricing['pro_monthly_usd']}/mo)</a></li>
            <li><a href="{prefix}pro/#kit">Python Risk Kit (${pricing['digital_kit_usd']})</a></li>
            <li><a href="{esc(affiliates_cfg['partners']['koinly']['affiliate_url'])}" target="_blank" rel="nofollow sponsored noopener">Crypto Futures Tax (Koinly)</a></li>
          </ul>
        </div>
      </div>
      <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:10px;border-top:1px solid var(--border);padding-top:18px;">
        <span>© 2026 {brand}. All rights reserved.</span>
        <span class="mono">Source: {esc(snapshot['source'].upper())} · <a href="{prefix}data/funding.json">JSON Feed</a> · <a href="{prefix}sitemap.xml">Sitemap</a></span>
      </div>
    </div>
  </footer>

  <!-- Pro Upgrade Modal -->
  <div id="pro-modal" class="modal-backdrop" onclick="if(event.target===this)closeProModal()">
    <div class="modal">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
        <span class="eyebrow" style="margin:0;">PerpEdge Pro Access</span>
        <button type="button" onclick="closeProModal()" class="btn btn-ghost btn-sm">✕</button>
      </div>
      <h2 style="font-size:24px;margin-bottom:8px;">Never Miss a 30%+ Funding Dislocation</h2>
      <p style="color:var(--muted);font-size:14px;margin-bottom:18px;">Unlock all 25+ perpetual pairs, instant CSV export, and sub-5-minute Telegram/Webhook alerts whenever funding spreads cross your threshold.</p>
      <div class="cards-2" style="margin-bottom:16px;">
        <div class="card">
          <div class="kpi-label">Monthly Pro</div>
          <div class="kpi-val mono">${pricing['pro_monthly_usd']}<span style="font-size:13px;color:var(--muted)">/mo</span></div>
          <a href="{esc(pricing['polar_pro_monthly_url'])}" target="_blank" rel="noopener" class="btn btn-primary btn-sm">Pay Card / Apple Pay</a>
        </div>
        <div class="card">
          <div class="kpi-label">Annual Pro (Save 35%)</div>
          <div class="kpi-val mono pos">${pricing['pro_annual_usd']}<span style="font-size:13px;color:var(--muted)">/yr</span></div>
          <a href="{esc(pricing['polar_pro_annual_url'])}" target="_blank" rel="noopener" class="btn btn-secondary btn-sm">Pay Annual (Polar)</a>
        </div>
      </div>
      {usdc_modal_btn}
      <form onsubmit="activateProKey(event)" style="border-top:1px solid var(--border);padding-top:14px;">
        <label style="font-size:12px;color:var(--muted);display:block;margin-bottom:6px;">Already have a Pro license key?</label>
        <div style="display:flex;gap:8px;">
          <input id="pro-key-input" type="text" placeholder="PE-PRO-XXXXXX" style="flex:1;background:#070c17;border:1px solid var(--border-bright);color:#fff;border-radius:8px;padding:8px 10px;font-family:var(--mono);" />
          <button type="submit" class="btn btn-secondary btn-sm">Activate</button>
        </div>
        <div id="pro-key-msg" class="mono" style="font-size:12px;margin-top:6px;"></div>
      </form>
    </div>
  </div>

  <script src="{prefix}assets/app.js"></script>
  <!-- Cloudflare Web Analytics -->
  <script type="module" src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon='{{"token": "62fa6d63049a4f22bd3bf7d5824606ce"}}'></script>
</body>
</html>
"""


def render_home_page(
    snapshot: Dict[str, Any],
    site_cfg: Dict[str, Any],
    affiliates_cfg: Dict[str, Any],
    coins_cfg: List[Dict[str, Any]],
) -> str:
    opps = snapshot["opportunities"]
    top = opps[0] if opps else None
    high_yield_count = sum(1 for o in opps if o["spread_apr"] >= 25.0)
    avg_top5 = round(sum(o["spread_apr"] for o in opps[:5]) / max(len(opps[:5]), 1), 1)
    exchanges = affiliates_cfg["exchanges"]
    sectors = sorted({c["sector"] for c in coins_cfg})
    sector_opts = "".join(f'<option value="{esc(s)}">{esc(s)}</option>' for s in sectors)

    rows_html = []
    for idx, opp in enumerate(opps):
        locked_cls = "pro-locked-row" if idx >= 6 else ""
        long_url = exchanges.get(opp["long_venue"], {}).get("affiliate_url", "#")
        short_url = exchanges.get(opp["short_venue"], {}).get("affiliate_url", "#")
        be_str = f"{opp['breakeven_hours']}h" if opp.get("breakeven_hours") is not None else "—"
        net_cls = "pos" if opp["net_period_usd"] >= 0 else "neg"
        hl_attr = f'data-hl-coin="{esc(opp["symbol"])}"' if opp["short_venue"] == "hyperliquid" else ""
        rows_html.append(f"""
        <tr class="{locked_cls}" data-symbol="{esc(opp['symbol'])}" data-sector="{esc(opp['sector'])}"
            data-long="{esc(opp['long_venue_name'])}" data-long-apr="{opp['long_apr']}"
            data-short="{esc(opp['short_venue_name'])}" data-short-apr="{opp['short_apr']}"
            data-spread="{opp['spread_apr']}" data-be="{be_str}" data-net30="{opp['net_period_usd']}">
          <td>
            <a href="funding-rate/{esc(opp['slug'])}/" style="font-weight:750;color:#fff;">{esc(opp['symbol'])}-PERP</a>
            <div style="font-size:11.5px;color:var(--muted);">{esc(opp['name'])} · {esc(opp['sector'])}</div>
          </td>
          <td class="mono">{fmt_price(opp['mark_price'])}</td>
          <td>
            <a href="{esc(long_url)}" target="_blank" rel="nofollow sponsored noopener" class="pill pill-long">LONG {esc(opp['long_venue_name'])}</a>
            <div class="mono" style="font-size:11.5px;color:var(--muted);margin-top:3px;">{opp['long_apr']:+.1f}% APR</div>
          </td>
          <td>
            <a href="{esc(short_url)}" target="_blank" rel="nofollow sponsored noopener" class="pill pill-short">SHORT {esc(opp['short_venue_name'])}</a>
            <div class="mono" {hl_attr} style="font-size:11.5px;color:var(--muted);margin-top:3px;">{opp['short_apr']:+.1f}% APR</div>
          </td>
          <td class="mono pos" style="font-weight:800;font-size:15px;">+{opp['spread_apr']:.1f}%</td>
          <td class="mono">{be_str}</td>
          <td class="mono {net_cls}" style="font-weight:700;">${opp['net_period_usd']:+,.0f}</td>
          <td>
            <a href="funding-rate/{esc(opp['slug'])}/" class="btn btn-secondary btn-sm">Analyze →</a>
          </td>
        </tr>""")

    # Exchange fee quick cards
    ex_cards = []
    for ex_id, ex in exchanges.items():
        ex_cards.append(f"""
        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <strong>{esc(ex['name'])}</strong>
            <span class="pill pill-neutral">{esc(ex['badge'])}</span>
          </div>
          <div class="mono" style="font-size:13px;color:var(--text-soft);">
            Maker: <strong>{ex['maker_fee_bps']} bps</strong> · Taker: <strong>{ex['taker_fee_bps']} bps</strong> · Funding: <strong>{ex['funding_interval_hours']}h</strong>
          </div>
          <a href="{esc(ex['affiliate_url'])}" target="_blank" rel="nofollow sponsored noopener" class="btn btn-secondary btn-sm" style="margin-top:auto;">{esc(ex['cta_label'])}</a>
        </div>""")

    coin_chips = "".join(
        f'<a class="chip" href="funding-rate/{c["slug"]}/">{esc(c["symbol"])} Funding</a>'
        for c in coins_cfg
    )
    live_cnt = len(snapshot.get("live_venues", []))
    venue_sub = f"{live_cnt} live feeds · 1h/4h/8h normalized" if live_cnt else "Normalized 1h, 4h &amp; 8h rates"
    tg_url = site_cfg.get("telegram_channel", "https://t.me/PerpEdgeLive")

    # Build live 4H Quant Squeeze & Crowding Radar cards (top 2 free + VIP teaser)
    squeeze_setups = snapshot.get("squeeze_setups") or []
    squeeze_cards_html = []
    for s_idx, sq in enumerate(squeeze_setups[:3]):
        is_bull = sq.get("direction") == "SHORT_SQUEEZE"
        pill_cls = "pill-long" if is_bull else "pill-short"
        dir_lbl = "Short Squeeze Watch" if is_bull else "Long Flush Watch"
        inv_sign = "-" if is_bull else "+"
        tgt_sign = "+" if is_bull else "-"
        if s_idx < 2:
            levels_html = f"""
            <div class="result-rows" style="margin:6px 0;">
              <div class="result-row"><span>4H Mark / RSI / ATR</span><strong class="mono">{fmt_price(sq['ref_price'])} · RSI {sq['rsi_4h']} · {sq['atr_pct']}%</strong></div>
              <div class="result-row"><span>Invalidation Ref</span><strong class="mono neg">{fmt_price(sq['invalidation'])} ({inv_sign}{sq['risk_pct']}%)</strong></div>
              <div class="result-row"><span>Target 1 (1.5R) / Target 2 (2.5R)</span><strong class="mono pos">{tgt_sign}{sq['t1_pct']}% / {tgt_sign}{sq['t2_pct']}%</strong></div>
            </div>
            <a href="position-size-calculator/{esc(sq['slug'])}/" class="btn btn-secondary btn-sm" style="margin-top:auto;">Size {esc(sq['symbol'])} Setup (Half-Kelly) →</a>"""
        else:
            levels_html = f"""
            <div class="result-rows" style="margin:6px 0;filter:blur(4px);user-select:none;opacity:0.65;">
              <div class="result-row"><span>Invalidation Ref</span><strong class="mono neg">$0.0000 (-4.2%)</strong></div>
              <div class="result-row"><span>Target 1 (1.5R) / Target 2 (2.5R)</span><strong class="mono pos">+6.3% / +10.5%</strong></div>
            </div>
            <button type="button" onclick="openProModal()" class="btn btn-primary btn-sm" style="margin-top:auto;">Unlock All VIP 4H Maps →</button>"""
        squeeze_cards_html.append(f"""
        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
            <strong style="font-size:16px;">{esc(sq['symbol'])}-PERP</strong>
            <span class="pill {pill_cls}">{dir_lbl} · {sq['score']}/100</span>
          </div>
          <div style="font-size:12.5px;color:var(--muted);">{esc(sq['crowding_text'])}</div>
          {levels_html}
        </div>""")

    if squeeze_cards_html:
        squeeze_section = f"""
    <section id="squeeze-radar" class="panel">
      <div class="panel-header">
        <div>
          <h2 class="panel-title">Live 4H Quant Squeeze &amp; Funding Crowding Radar</h2>
          <div style="font-size:13px;color:var(--muted);">Multi-exchange extreme funding combined with live 4H ATR/RSI structure. Quantitative analytics only — not financial advice.</div>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <a href="{esc(tg_url)}" target="_blank" rel="noopener" class="btn btn-primary btn-sm">⚡ Free Telegram Alerts</a>
          <a href="pro/" class="btn btn-secondary btn-sm">VIP Auto-Tracking →</a>
        </div>
      </div>
      <div class="cards-3">{''.join(squeeze_cards_html)}</div>
    </section>"""
    else:
        squeeze_section = f"""
    <section id="squeeze-radar" class="panel">
      <div class="panel-header" style="margin-bottom:0;">
        <div>
          <h2 class="panel-title">4H Quant Squeeze &amp; Crowding Radar · Market Balanced</h2>
          <div style="font-size:13px;color:var(--muted);">No extreme multi-exchange crowding (&ge;55/100 confluence score) right now. Join Telegram to get alerted the moment crowded shorts or longs form.</div>
        </div>
        <a href="{esc(tg_url)}" target="_blank" rel="noopener" class="btn btn-primary btn-sm">⚡ Join Free Telegram Radar</a>
      </div>
    </section>"""

    body = f"""
    <section class="hero">
      <div class="eyebrow"><span class="pulse-dot"></span>Live Delta-Neutral &amp; 4H Quant Radar</div>
      <h1>Capture <span class="gradient-text">Perpetual Funding Arbitrage</span><br/>Across {len(exchanges)} Top Crypto Perp Exchanges</h1>
      <p class="lead">Compare normalized annualized funding spreads in real time, spot crowded 4H short squeezes, verify fee break-even hours, and calculate exact liquidation &amp; position sizing—100% free, no signup.</p>
      <div style="display:flex;gap:12px;flex-wrap:wrap;">
        <a href="#screener" class="btn btn-primary">View Live Arb Screener ↓</a>
        <a href="{esc(tg_url)}" target="_blank" rel="noopener" class="btn btn-secondary">⚡ Free Live Telegram Alerts</a>
        <a href="#squeeze-radar" class="btn btn-secondary">4H Squeeze Radar</a>
        <a href="liquidation-calculator/btc/" class="btn btn-ghost">Liquidation Calc</a>
        <a href="pro/" class="btn btn-ghost">VIP Pro (${site_cfg['pricing']['pro_monthly_usd']}/mo)</a>
      </div>

      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-label">Top Live Spread</div>
          <div class="kpi-val mono pos">+{top['spread_apr']:.1f}% APR</div>
          <div class="kpi-sub">{esc(top['symbol'])} · Long {esc(top['long_venue_name'])} / Short {esc(top['short_venue_name'])}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Avg Top-5 Carry</div>
          <div class="kpi-val mono cyan">+{avg_top5:.1f}% APR</div>
          <div class="kpi-sub">Market-neutral gross funding yield</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Pairs &ge; 25% APR</div>
          <div class="kpi-val mono">{high_yield_count} / {len(opps)}</div>
          <div class="kpi-sub">Active cross-exchange dislocations</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Venues Tracked</div>
          <div class="kpi-val mono">{len(exchanges)} Exchanges</div>
          <div class="kpi-sub">{venue_sub}</div>
        </div>
      </div>
    </section>

    <section id="screener" class="panel">
      <div class="panel-header">
        <div>
          <h2 class="panel-title">Live Cross-Exchange Funding Arbitrage Screener</h2>
          <div style="font-size:13px;color:var(--muted);">30-day net profit assumes $10,000 notional per leg after round-trip taker fees. Click any exchange pill to open with fee rebates.</div>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
          <input id="screener-search" oninput="filterScreener()" type="search" placeholder="Filter coin (BTC, SOL...)" style="background:#070c17;border:1px solid var(--border-bright);color:#fff;border-radius:9px;padding:7px 11px;font-size:13px;" />
          <select id="screener-sector" onchange="filterScreener()" style="background:#070c17;border:1px solid var(--border-bright);color:#fff;border-radius:9px;padding:7px 11px;font-size:13px;">
            <option value="ALL">All Sectors</option>
            {sector_opts}
          </select>
          <button type="button" onclick="refreshLiveHyperliquid(this)" class="btn btn-secondary btn-sm">Sync Live DEX</button>
          <button type="button" onclick="exportOpportunitiesCSV()" class="btn btn-ghost btn-sm">Export CSV</button>
        </div>
      </div>

      <div class="table-wrap">
        <table id="arb-table">
          <thead>
            <tr>
              <th>Asset</th>
              <th>Mark Price</th>
              <th>Long Leg (Pay Low / Earn)</th>
              <th>Short Leg (Collect High)</th>
              <th>Gross Spread</th>
              <th>Fee Breakeven</th>
              <th>Est. 30d Net</th>
              <th>Tool</th>
            </tr>
          </thead>
          <tbody>
            {''.join(rows_html)}
          </tbody>
        </table>
      </div>

      <div id="screener-paywall" class="paywall-banner">
        <h3 style="font-size:20px;margin-bottom:6px;">Unlock All {len(opps)} Live Perpetual Pairs + VIP Entry/Exit Telegram Alerts</h3>
        <p style="color:var(--muted);font-size:14px;max-width:560px;margin:0 auto 16px;">Top 6 setups are free forever. Upgrade to PerpEdge Pro to unlock all blurred altcoin &amp; memecoin spreads, instant CSV downloads, Entry Price Basis %, EXIT WATCH alerts, and VIP 4H Squeeze levels.</p>
        <div style="display:flex;justify-content:center;gap:10px;flex-wrap:wrap;">
          <button type="button" onclick="openProModal()" class="btn btn-primary">Unlock Pro (${site_cfg['pricing']['pro_monthly_usd']}/mo)</button>
          <a href="{esc(tg_url)}" target="_blank" rel="noopener" class="btn btn-secondary">Join Free Telegram First</a>
          <a href="pro/#kit" class="btn btn-ghost">Python Risk Kit (${site_cfg['pricing']['digital_kit_usd']} once)</a>
        </div>
      </div>
    </section>

    {squeeze_section}

    <section class="panel">
      <div class="panel-header">
        <div>
          <h2 class="panel-title">Best Perpetual Exchanges for Funding Arbitrage (Fee Rebates)</h2>
          <div style="font-size:13px;color:var(--muted);">Lower taker/maker fees cut your arbitrage break-even time in half. Compare exact execution costs across venues.</div>
        </div>
        <a href="compare/hyperliquid-vs-bybit/" class="btn btn-secondary btn-sm">Open Interactive Fee Comparator →</a>
      </div>
      <div class="cards-3">{''.join(ex_cards)}</div>
    </section>

    <section class="panel">
      <h2 class="panel-title" style="margin-bottom:12px;">Explore Live Funding &amp; Risk Tools by Asset ({len(coins_cfg)} Perpetual Contracts)</h2>
      <div class="chip-list">{coin_chips}</div>
    </section>
    """

    json_ld = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": f"{site_cfg['brand_name']} Perpetual Funding Arbitrage Screener",
        "applicationCategory": "FinanceApplication",
        "operatingSystem": "Web",
        "url": site_cfg["domain"],
        "offers": {
            "@type": "Offer",
            "price": "0",
            "priceCurrency": "USD",
        },
    }

    return render_base_layout(
        title=site_cfg["seo"]["default_title"],
        description=site_cfg["seo"]["default_description"],
        canonical_path="/",
        body_html=body,
        site_cfg=site_cfg,
        snapshot=snapshot,
        affiliates_cfg=affiliates_cfg,
        coins_cfg=coins_cfg,
        json_ld=json_ld,
        depth=0,
    )


def render_coin_funding_page(
    coin: Dict[str, Any],
    opp: Dict[str, Any],
    market_entry: Dict[str, Any],
    site_cfg: Dict[str, Any],
    affiliates_cfg: Dict[str, Any],
    coins_cfg: List[Dict[str, Any]],
) -> str:
    sym = coin["symbol"]
    slug = coin["slug"]
    exchanges = affiliates_cfg["exchanges"]
    venues = market_entry.get("venues", {})

    long_ex = exchanges.get(opp["long_venue"], {"maker_fee_bps": 2.0, "taker_fee_bps": 5.0, "affiliate_url": "#", "name": opp["long_venue_name"]})
    short_ex = exchanges.get(opp["short_venue"], {"maker_fee_bps": 2.0, "taker_fee_bps": 5.0, "affiliate_url": "#", "name": opp["short_venue_name"]})

    venue_rows = []
    for vid, vdata in sorted(venues.items(), key=lambda kv: kv[1]["apr"], reverse=True):
        ecfg = exchanges.get(vid, {"name": vid.title(), "maker_fee_bps": 2.0, "taker_fee_bps": 5.0, "affiliate_url": "#"})
        role_badge = (
            '<span class="pill pill-short">Best Short Leg</span>' if vid == opp["short_venue"]
            else ('<span class="pill pill-long">Best Long Leg</span>' if vid == opp["long_venue"] else '<span class="pill pill-neutral">Neutral</span>')
        )
        venue_rows.append(f"""
        <tr>
          <td><strong>{esc(ecfg['name'])}</strong> <span style="font-size:12px;color:var(--muted);">({vdata['interval_h']}h interval)</span></td>
          <td class="mono">{vdata['rate_8h_pct']:+.4f}%</td>
          <td class="mono {'pos' if vdata['apr']>=0 else 'neg'}" style="font-weight:750;">{vdata['apr']:+.2f}% APR</td>
          <td class="mono">{ecfg['maker_fee_bps']} / {ecfg['taker_fee_bps']} bps</td>
          <td>{role_badge}</td>
          <td><a href="{esc(ecfg['affiliate_url'])}" target="_blank" rel="nofollow sponsored noopener" class="btn btn-secondary btn-sm">Trade {esc(sym)} →</a></td>
        </tr>""")

    peers = [c for c in coins_cfg if c["slug"] != slug and (c["sector"] == coin["sector"] or c["slug"] in ("btc", "eth", "sol"))][:6]
    peer_chips = "".join(
        f'<a class="chip" href="../../funding-rate/{c["slug"]}/">{esc(c["symbol"])} Funding Rate</a>'
        for c in peers
    )

    body = f"""
    <div style="padding-top:26px;">
      <div class="breadcrumb">
        <a href="../../">Home</a> / <span>Funding Rates</span> / <strong>{esc(sym)}-PERP</strong>
      </div>
      <div class="eyebrow">{esc(coin['sector'])} · Volatility: {esc(coin['volatility_profile'])}</div>
      <h1>{esc(coin['name'])} ({esc(sym)}) <span class="gradient-text">Funding Rate &amp; Arbitrage Calculator</span></h1>
      <p class="lead">{esc(coin['summary'])} Current best delta-neutral spread: <strong class="pos">+{opp['spread_apr']:.2f}% APR</strong> (Long {esc(opp['long_venue_name'])} / Short {esc(opp['short_venue_name'])}).</p>
    </div>

    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-label">{esc(sym)} Mark Price</div>
        <div class="kpi-val mono">{fmt_price(opp['mark_price'])}</div>
        <div class="kpi-sub">Max leverage up to {coin['max_leverage']}x</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Cross-Exchange Spread</div>
        <div class="kpi-val mono pos">+{opp['spread_apr']:.2f}%</div>
        <div class="kpi-sub">Annualized delta-neutral carry</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Fee Break-Even</div>
        <div class="kpi-val mono cyan">{opp['breakeven_hours'] or '—'}h</div>
        <div class="kpi-sub">Round-trip taker fees ({opp['round_trip_fee_pct']}%)</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Est. 30d Net ($10K/leg)</div>
        <div class="kpi-val mono {'pos' if opp['net_period_usd']>=0 else 'neg'}">${opp['net_period_usd']:+,.2f}</div>
        <div class="kpi-sub">After exchange execution fees</div>
      </div>
    </div>

    <section class="panel">
      <div class="panel-header">
        <h2 class="panel-title">Live {esc(sym)} Perpetual Funding Rates by Exchange</h2>
        <div style="display:flex;gap:8px;">
          <a href="../../liquidation-calculator/{slug}/" class="btn btn-secondary btn-sm">{esc(sym)} Liquidation Calc</a>
          <a href="../../position-size-calculator/{slug}/" class="btn btn-secondary btn-sm">{esc(sym)} Position Size</a>
        </div>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr><th>Exchange</th><th>8h Normalized Rate</th><th>Annualized APR</th><th>Maker / Taker</th><th>Arb Role</th><th>Action</th></tr>
          </thead>
          <tbody>{''.join(venue_rows)}</tbody>
        </table>
      </div>
    </section>

    <section class="panel" id="arb-sim"
      data-long-maker="{long_ex['maker_fee_bps']}" data-long-taker="{long_ex['taker_fee_bps']}"
      data-short-maker="{short_ex['maker_fee_bps']}" data-short-taker="{short_ex['taker_fee_bps']}">
      <h2 class="panel-title" style="margin-bottom:14px;">Interactive {esc(sym)} Funding Arbitrage Profit Simulator</h2>
      <div class="calc-grid">
        <div class="form-grid">
          <div class="field">
            <label>Notional Per Leg (USD)</label>
            <input id="sim-notional" type="number" value="10000" min="100" step="500" />
          </div>
          <div class="field">
            <label>Holding Period (Days)</label>
            <input id="sim-days" type="number" value="30" min="1" max="365" />
          </div>
          <div class="field">
            <label>Long Venue APR ({esc(opp['long_venue_name'])}) %</label>
            <input id="sim-long-apr" type="number" value="{opp['long_apr']}" step="0.5" />
          </div>
          <div class="field">
            <label>Short Venue APR ({esc(opp['short_venue_name'])}) %</label>
            <input id="sim-short-apr" type="number" value="{opp['short_apr']}" step="0.5" />
          </div>
          <div class="field" style="grid-column:span 2;">
            <label>Execution Order Type</label>
            <select id="sim-fee-mode">
              <option value="taker">Market / Taker Orders (Conservative)</option>
              <option value="maker">Limit / Maker Orders (Lower Fees)</option>
            </select>
          </div>
        </div>
        <div class="result-box">
          <div>
            <div class="kpi-label">Projected Net Arbitrage Profit</div>
            <div id="sim-out-net" class="result-main mono pos">+$0.00</div>
          </div>
          <div class="result-rows">
            <div class="result-row"><span>Annualized Funding Spread</span><strong id="sim-out-spread" class="mono"></strong></div>
            <div class="result-row"><span>Gross Funding Earned</span><strong id="sim-out-gross" class="mono"></strong></div>
            <div class="result-row"><span>Total Round-Trip Fees (Both Legs)</span><strong id="sim-out-fees" class="mono neg"></strong></div>
            <div class="result-row"><span>Fee Break-Even Time</span><strong id="sim-out-be" class="mono cyan"></strong></div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <a href="{esc(long_ex['affiliate_url'])}" target="_blank" rel="nofollow sponsored noopener" class="btn btn-primary btn-sm" style="flex:1;">Long on {esc(opp['long_venue_name'])}</a>
            <a href="{esc(short_ex['affiliate_url'])}" target="_blank" rel="nofollow sponsored noopener" class="btn btn-secondary btn-sm" style="flex:1;">Short on {esc(opp['short_venue_name'])}</a>
          </div>
        </div>
      </div>
    </section>

    <section class="panel">
      <h2 class="panel-title" style="margin-bottom:10px;">{esc(sym)} Perpetual Funding FAQ</h2>
      <div class="faq-item">
        <h3>How does {esc(sym)} cross-exchange funding rate arbitrage work?</h3>
        <p>You open equal-sized opposite perpetual positions—Long {esc(sym)} on {esc(opp['long_venue_name'])} ({opp['long_apr']:+.2f}% APR) and Short {esc(sym)} on {esc(opp['short_venue_name'])} ({opp['short_apr']:+.2f}% APR). Price moves offset each other while you collect the net {opp['spread_apr']:.2f}% annualized funding spread.</p>
      </div>
      <div class="faq-item">
        <h3>What is the main risk of delta-neutral {esc(sym)} funding trades?</h3>
        <p>The two main risks are (1) funding rate compression or inversion before you recover round-trip trading fees ({opp['round_trip_fee_pct']}%), and (2) liquidation on one leg during sharp {esc(coin['volatility_profile'].lower())} volatility spikes. Keep leverage conservative (2x–3x max) and verify liquidation buffers with our <a href="../../liquidation-calculator/{slug}/" class="pos">{esc(sym)} Liquidation Calculator</a>.</p>
      </div>
      <div class="faq-item">
        <h3>How often does {esc(sym)} funding settle?</h3>
        <p>Hyperliquid, Kraken Futures, and dYdX v4 settle perpetual funding every 1 hour, whereas OKX, Gate.io, Bitget, KuCoin, Binance, and Bybit settle every 4h or 8h depending on the pair. PerpEdge normalizes every venue to both 8-hour equivalent percentages and annualized APR so comparisons are exact.</p>
      </div>
    </section>

    <section class="panel">
      <h2 class="panel-title" style="margin-bottom:12px;">Related Perpetual Tools</h2>
      <div class="chip-list">
        <a class="chip" href="../../liquidation-calculator/{slug}/">{esc(sym)} Liquidation Calculator</a>
        <a class="chip" href="../../position-size-calculator/{slug}/">{esc(sym)} Position Size Calculator</a>
        {peer_chips}
      </div>
    </section>
    """

    json_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": f"How does {sym} cross-exchange funding rate arbitrage work?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": f"Open a delta-neutral pair: Long {sym} on {opp['long_venue_name']} and Short {sym} on {opp['short_venue_name']} to capture the annualized funding spread.",
                },
            },
            {
                "@type": "Question",
                "name": f"How often does {sym} perpetual funding settle?",
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": "Hyperliquid, Kraken Futures, and dYdX settle every 1 hour while OKX, Gate.io, Bitget, KuCoin, Binance, and Bybit settle every 4h or 8h.",
                },
            },
        ],
    }

    return render_base_layout(
        title=f"{coin['name']} ({sym}) Funding Rate & Arbitrage Calculator — Live Spreads | {site_cfg['brand_name']}",
        description=f"Live {sym} perpetual funding rate across {len(exchanges)} top CEX & DEX venues (Hyperliquid, OKX, Kraken, Gate.io, Bitget, KuCoin, dYdX, Binance & Bybit). Current spread: +{opp['spread_apr']:.1f}% APR.",
        canonical_path=f"/funding-rate/{slug}/",
        body_html=body,
        site_cfg=site_cfg,
        snapshot={"generated_at_utc": market_entry.get("generated_at_utc", ""), "source": market_entry.get("source", "snapshot"), "opportunities": [opp]},
        affiliates_cfg=affiliates_cfg,
        coins_cfg=coins_cfg,
        json_ld=json_ld,
        depth=2,
    )


def render_coin_liquidation_page(
    coin: Dict[str, Any],
    mark_price: float,
    snapshot: Dict[str, Any],
    site_cfg: Dict[str, Any],
    affiliates_cfg: Dict[str, Any],
    coins_cfg: List[Dict[str, Any]],
) -> str:
    sym = coin["symbol"]
    slug = coin["slug"]
    mmr_pct = round(coin["mmr"] * 100.0, 2)
    exchanges = affiliates_cfg["exchanges"]
    peer_links = "".join(
        f'<a class="chip" href="../../liquidation-calculator/{c["slug"]}/">{esc(c["symbol"])} Liquidation Calc</a>'
        for c in coins_cfg[:10] if c["slug"] != slug
    )

    body = f"""
    <div style="padding-top:26px;">
      <div class="breadcrumb">
        <a href="../../">Home</a> / <span>Calculators</span> / <strong>{esc(sym)} Liquidation Price</strong>
      </div>
      <div class="eyebrow">Isolated &amp; Cross Margin · Up to {coin['max_leverage']}x</div>
      <h1>{esc(coin['name'])} ({esc(sym)}) <span class="gradient-text">Perpetual Liquidation Calculator</span></h1>
      <p class="lead">Calculate exact {esc(sym)}-USDT perpetual liquidation price, required initial margin, and liquidation buffer across {len(exchanges)} leading perp exchanges (Hyperliquid, OKX, Kraken, Gate.io, Bitget, KuCoin, dYdX, Binance &amp; Bybit) including maintenance margin ({mmr_pct}%) and closing taker fees.</p>
    </div>

    <section class="panel" id="liq-calc">
      <div class="calc-grid">
        <div style="display:flex;flex-direction:column;gap:14px;">
          <div class="toggle-group">
            <button type="button" id="liq-btn-long" class="toggle-btn active-long">LONG {esc(sym)}</button>
            <button type="button" id="liq-btn-short" class="toggle-btn">SHORT {esc(sym)}</button>
          </div>
          <div class="form-grid">
            <div class="field">
              <label>Entry Price (USD)</label>
              <input id="liq-entry" type="number" value="{mark_price}" step="any" />
            </div>
            <div class="field">
              <label>Leverage (1x – {coin['max_leverage']}x)</label>
              <input id="liq-lev" type="number" value="10" min="1" max="{coin['max_leverage']}" />
            </div>
            <div class="field">
              <label>Position Notional Size (USD)</label>
              <input id="liq-notional" type="number" value="10000" min="50" step="100" />
            </div>
            <div class="field">
              <label>Extra Cross-Margin Buffer (USD)</label>
              <input id="liq-extra" type="number" value="0" min="0" step="100" />
            </div>
            <div class="field">
              <label>Maintenance Margin Rate (%)</label>
              <input id="liq-mmr" type="number" value="{mmr_pct}" step="0.1" />
            </div>
            <div class="field">
              <label>Exchange Taker Fee (bps)</label>
              <select id="liq-fee">
                <option value="3.5">Hyperliquid (3.5 bps)</option>
                <option value="5.0" selected>OKX / Kraken / Gate.io / dYdX / Binance (5.0 bps)</option>
                <option value="5.5">Bybit (5.5 bps)</option>
                <option value="6.0">Bitget / KuCoin (6.0 bps)</option>
              </select>
            </div>
          </div>
        </div>
        <div class="result-box">
          <div>
            <div class="kpi-label">Estimated Liquidation Price</div>
            <div id="liq-out-price" class="result-main mono warn">$0.00</div>
            <div id="liq-out-dist" class="mono" style="font-size:13px;color:var(--muted);margin-top:4px;"></div>
            <div class="safety-track"><div id="liq-safety-bar" class="safety-fill" style="width:25%;"></div></div>
          </div>
          <div class="result-rows">
            <div class="result-row"><span>Initial Margin Required</span><strong id="liq-out-margin" class="mono"></strong></div>
            <div class="result-row"><span>Position Quantity ({esc(sym)})</span><strong id="liq-out-qty" class="mono"></strong></div>
            <div class="result-row"><span>Maintenance Margin</span><strong id="liq-out-mm" class="mono"></strong></div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <a href="{esc(exchanges['hyperliquid']['affiliate_url'])}" target="_blank" rel="nofollow sponsored noopener" class="btn btn-primary btn-sm" style="flex:1;">Trade {esc(sym)} on Hyperliquid</a>
            <a href="../../funding-rate/{slug}/" class="btn btn-secondary btn-sm" style="flex:1;">Check {esc(sym)} Funding Rate →</a>
          </div>
        </div>
      </div>
    </section>

    <section class="panel">
      <h2 class="panel-title" style="margin-bottom:10px;">How {esc(sym)} Liquidation Price Is Calculated</h2>
      <p style="color:var(--muted);font-size:14px;margin-bottom:14px;">For an isolated leveraged position, liquidation triggers when unrealized loss reduces your margin balance down to the exchange maintenance margin ({mmr_pct}% base tier for {esc(sym)}) plus estimated liquidation closing fee. Adding cross-margin wallet collateral widens your liquidation distance proportionally.</p>
      <div class="chip-list">
        <a class="chip" href="../../funding-rate/{slug}/">{esc(sym)} Live Funding Arbitrage</a>
        <a class="chip" href="../../position-size-calculator/{slug}/">{esc(sym)} Position Sizing &amp; Kelly</a>
        {peer_links}
      </div>
    </section>
    """

    return render_base_layout(
        title=f"{coin['name']} ({sym}) Liquidation Price Calculator — Long & Short Leverage | {site_cfg['brand_name']}",
        description=f"Free {sym} perpetual futures liquidation calculator. Compute exact Long/Short isolated & cross margin liquidation prices across Hyperliquid, OKX, Kraken, Gate.io, Bitget, KuCoin, dYdX, Binance & Bybit.",
        canonical_path=f"/liquidation-calculator/{slug}/",
        body_html=body,
        site_cfg=site_cfg,
        snapshot=snapshot,
        affiliates_cfg=affiliates_cfg,
        coins_cfg=coins_cfg,
        depth=2,
    )


def render_coin_position_page(
    coin: Dict[str, Any],
    mark_price: float,
    snapshot: Dict[str, Any],
    site_cfg: Dict[str, Any],
    affiliates_cfg: Dict[str, Any],
    coins_cfg: List[Dict[str, Any]],
) -> str:
    sym = coin["symbol"]
    slug = coin["slug"]
    sl_default = round(mark_price * 0.96, 6 if mark_price < 1 else 2)
    tp_default = round(mark_price * 1.12, 6 if mark_price < 1 else 2)
    peer_links = "".join(
        f'<a class="chip" href="../../position-size-calculator/{c["slug"]}/">{esc(c["symbol"])} Position Size</a>'
        for c in coins_cfg[:10] if c["slug"] != slug
    )

    body = f"""
    <div style="padding-top:26px;">
      <div class="breadcrumb">
        <a href="../../">Home</a> / <span>Calculators</span> / <strong>{esc(sym)} Position Size &amp; Kelly</strong>
      </div>
      <div class="eyebrow">Institutional Risk Sizing · Half-Kelly Optimizer</div>
      <h1>{esc(coin['name'])} ({esc(sym)}) <span class="gradient-text">Position Size &amp; Risk Calculator</span></h1>
      <p class="lead">Size every {esc(sym)} perpetual trade to a fixed percentage of equity, compute exact contract quantity and required margin, and verify your Half-Kelly optimal risk fraction.</p>
    </div>

    <section class="panel" id="pos-calc">
      <div class="calc-grid">
        <div class="form-grid">
          <div class="field">
            <label>Account Balance (USD)</label>
            <input id="pos-bal" type="number" value="10000" min="50" step="100" />
          </div>
          <div class="field">
            <label>Risk Per Trade (%)</label>
            <input id="pos-risk" type="number" value="1.5" min="0.1" max="20" step="0.1" />
          </div>
          <div class="field">
            <label>{esc(sym)} Entry Price (USD)</label>
            <input id="pos-entry" type="number" value="{mark_price}" step="any" />
          </div>
          <div class="field">
            <label>Stop-Loss Price (USD)</label>
            <input id="pos-sl" type="number" value="{sl_default}" step="any" />
          </div>
          <div class="field">
            <label>Take-Profit Target (USD)</label>
            <input id="pos-tp" type="number" value="{tp_default}" step="any" />
          </div>
          <div class="field">
            <label>Leverage / Est. Win Rate (%)</label>
            <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;">
              <input id="pos-lev" type="number" value="5" min="1" max="{coin['max_leverage']}" title="Leverage" />
              <input id="pos-wr" type="number" value="48" min="10" max="90" title="Win Rate %" />
            </div>
          </div>
        </div>
        <div class="result-box">
          <div>
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
              <span class="kpi-label">Recommended Position Notional</span>
              <span id="pos-out-dir" class="pill pill-long">LONG SETUP</span>
            </div>
            <div id="pos-out-notional" class="result-main mono pos">$0.00</div>
          </div>
          <div class="result-rows">
            <div class="result-row"><span>Order Size ({esc(sym)})</span><strong id="pos-out-qty" class="mono"></strong></div>
            <div class="result-row"><span>Max Risk if Stopped Out</span><strong id="pos-out-risk" class="mono neg"></strong></div>
            <div class="result-row"><span>Required Margin</span><strong id="pos-out-margin" class="mono"></strong></div>
            <div class="result-row"><span>Reward : Risk Ratio</span><strong id="pos-out-rr" class="mono pos"></strong></div>
            <div class="result-row"><span>Optimal Risk Fraction</span><strong id="pos-out-kelly" class="mono cyan"></strong></div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <a href="../../pro/#kit" class="btn btn-primary btn-sm" style="flex:1;">Download Python Risk &amp; Backtest Kit ($39)</a>
            <a href="../../liquidation-calculator/{slug}/" class="btn btn-secondary btn-sm">Check Liquidation →</a>
          </div>
        </div>
      </div>
    </section>

    <section class="panel">
      <h2 class="panel-title" style="margin-bottom:12px;">More Risk &amp; Funding Calculators</h2>
      <div class="chip-list">
        <a class="chip" href="../../funding-rate/{slug}/">{esc(sym)} Funding Rate Arb</a>
        <a class="chip" href="../../liquidation-calculator/{slug}/">{esc(sym)} Liquidation Calculator</a>
        {peer_links}
      </div>
    </section>
    """

    return render_base_layout(
        title=f"{coin['name']} ({sym}) Position Size & Kelly Risk Calculator | {site_cfg['brand_name']}",
        description=f"Calculate exact {sym} perpetual futures position size, margin required, R:R ratio, and Half-Kelly risk allocation for disciplined leverage trading.",
        canonical_path=f"/position-size-calculator/{slug}/",
        body_html=body,
        site_cfg=site_cfg,
        snapshot=snapshot,
        affiliates_cfg=affiliates_cfg,
        coins_cfg=coins_cfg,
        depth=2,
    )


def render_compare_page(
    ex_a_id: str,
    ex_b_id: str,
    all_pairs: List[tuple],
    snapshot: Dict[str, Any],
    site_cfg: Dict[str, Any],
    affiliates_cfg: Dict[str, Any],
    coins_cfg: List[Dict[str, Any]],
) -> str:
    exchanges = affiliates_cfg["exchanges"]
    ex_a = exchanges[ex_a_id]
    ex_b = exchanges[ex_b_id]

    rows = []
    for eid, ex in exchanges.items():
        highlight = ' style="background:rgba(16,185,129,0.06);"' if eid in (ex_a_id, ex_b_id) else ""
        rows.append(f"""
        <tr data-ex-row="{eid}" data-maker-bps="{ex['maker_fee_bps']}" data-taker-bps="{ex['taker_fee_bps']}"{highlight}>
          <td><strong>{esc(ex['name'])}</strong><div style="font-size:11.5px;color:var(--muted);">{esc(ex['type'])} · {ex['funding_interval_hours']}h funding</div></td>
          <td class="mono">{ex['maker_fee_bps']} / {ex['taker_fee_bps']} bps</td>
          <td class="mono js-blended"></td>
          <td class="mono js-monthly" style="font-weight:750;"></td>
          <td class="mono js-annual"></td>
          <td class="mono pos js-savings"></td>
          <td><a href="{esc(ex['affiliate_url'])}" target="_blank" rel="nofollow sponsored noopener" class="btn btn-primary btn-sm">Claim Rebate →</a></td>
        </tr>""")

    other_links = "".join(
        f'<a class="chip" href="../../compare/{a}-vs-{b}/">{esc(exchanges[a]["name"])} vs {esc(exchanges[b]["name"])}</a>'
        for a, b in all_pairs
    )

    body = f"""
    <div style="padding-top:26px;">
      <div class="breadcrumb">
        <a href="../../">Home</a> / <span>Exchange Comparisons</span> / <strong>{esc(ex_a['name'])} vs {esc(ex_b['name'])}</strong>
      </div>
      <div class="eyebrow">Perpetual Trading Fee &amp; Funding Audit</div>
      <h1>{esc(ex_a['name'])} vs {esc(ex_b['name'])}: <span class="gradient-text">Perpetual Fees &amp; Arbitrage Comparison</span></h1>
      <p class="lead">Calculate your exact monthly and annual trading fees across {esc(ex_a['name'])} ({ex_a['maker_fee_bps']}/{ex_a['taker_fee_bps']} bps) vs {esc(ex_b['name'])} ({ex_b['maker_fee_bps']}/{ex_b['taker_fee_bps']} bps) and pair them together for delta-neutral funding arbitrage.</p>
    </div>

    <div class="cards-2" style="margin-bottom:24px;">
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <h2 style="font-size:20px;">{esc(ex_a['name'])}</h2>
          <span class="pill pill-long">{esc(ex_a['badge'])}</span>
        </div>
        <div class="result-rows" style="margin:6px 0;">
          <div class="result-row"><span>Venue Type</span><strong>{esc(ex_a['type'])}</strong></div>
          <div class="result-row"><span>Maker / Taker Fee</span><strong class="mono">{ex_a['maker_fee_bps']} / {ex_a['taker_fee_bps']} bps</strong></div>
          <div class="result-row"><span>Funding Interval</span><strong class="mono">Every {ex_a['funding_interval_hours']}h</strong></div>
          <div class="result-row"><span>KYC Required</span><strong>{'Yes' if ex_a['kyc_required'] else 'No (Self-Custody Wallet)'}</strong></div>
        </div>
        <a href="{esc(ex_a['affiliate_url'])}" target="_blank" rel="nofollow sponsored noopener" class="btn btn-primary">{esc(ex_a['cta_label'])}</a>
      </div>
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <h2 style="font-size:20px;">{esc(ex_b['name'])}</h2>
          <span class="pill pill-neutral">{esc(ex_b['badge'])}</span>
        </div>
        <div class="result-rows" style="margin:6px 0;">
          <div class="result-row"><span>Venue Type</span><strong>{esc(ex_b['type'])}</strong></div>
          <div class="result-row"><span>Maker / Taker Fee</span><strong class="mono">{ex_b['maker_fee_bps']} / {ex_b['taker_fee_bps']} bps</strong></div>
          <div class="result-row"><span>Funding Interval</span><strong class="mono">Every {ex_b['funding_interval_hours']}h</strong></div>
          <div class="result-row"><span>KYC Required</span><strong>{'Yes' if ex_b['kyc_required'] else 'No (Self-Custody Wallet)'}</strong></div>
        </div>
        <a href="{esc(ex_b['affiliate_url'])}" target="_blank" rel="nofollow sponsored noopener" class="btn btn-secondary">{esc(ex_b['cta_label'])}</a>
      </div>
    </div>

    <section class="panel" id="fee-calc">
      <div class="panel-header">
        <h2 class="panel-title">Interactive Monthly &amp; Annual Fee Savings Calculator</h2>
        <div style="display:flex;gap:12px;flex-wrap:wrap;">
          <div class="field">
            <label>Monthly Trading Volume (USD)</label>
            <input id="fee-vol" type="number" value="500000" min="10000" step="50000" />
          </div>
          <div class="field">
            <label>Maker Limit Order Ratio (%)</label>
            <input id="fee-maker" type="number" value="40" min="0" max="100" step="5" />
          </div>
        </div>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr><th>Exchange</th><th>Maker / Taker</th><th>Blended Fee</th><th>Monthly Cost</th><th>Annual Cost</th><th>Savings vs Highest</th><th>Partner Discount</th></tr>
          </thead>
          <tbody>{''.join(rows)}</tbody>
        </table>
      </div>
    </section>

    <section class="panel">
      <h2 class="panel-title" style="margin-bottom:12px;">All Exchange Fee Comparisons</h2>
      <div class="chip-list">{other_links}</div>
    </section>
    """

    return render_base_layout(
        title=f"{ex_a['name']} vs {ex_b['name']} Perpetual Fees & Funding Comparison (2026) | {site_cfg['brand_name']}",
        description=f"Compare {ex_a['name']} vs {ex_b['name']} maker/taker fees, funding intervals, KYC requirements, and calculate exact annual trading fee savings.",
        canonical_path=f"/compare/{ex_a_id}-vs-{ex_b_id}/",
        body_html=body,
        site_cfg=site_cfg,
        snapshot=snapshot,
        affiliates_cfg=affiliates_cfg,
        coins_cfg=coins_cfg,
        depth=2,
    )


def render_pro_page(
    snapshot: Dict[str, Any],
    site_cfg: Dict[str, Any],
    affiliates_cfg: Dict[str, Any],
    coins_cfg: List[Dict[str, Any]],
) -> str:
    p = site_cfg["pricing"]
    partners = affiliates_cfg["partners"]
    usdc_url = (p.get("usdc_checkout_url") or "").strip()
    usdc_pro_btn = (
        f'<a href="{esc(usdc_url)}" target="_blank" rel="noopener" class="btn btn-ghost btn-sm">Pay with USDC / USDT</a>'
        if usdc_url and "REPLACE_WITH" not in usdc_url
        else f'<a href="{esc(p["polar_pro_annual_url"])}" target="_blank" rel="noopener" class="btn btn-ghost btn-sm">Or Pay Annual (${p["pro_annual_usd"]}/yr · Save 35%)</a>'
    )

    body = f"""
    <section class="hero" style="text-align:center;">
      <div class="eyebrow">Automated Edge · Zero Hype</div>
      <h1>Upgrade to <span class="gradient-text">PerpEdge Pro</span> or Own the Risk Toolkit</h1>
      <p class="lead" style="margin:0 auto 26px;">One captured 40% APR funding spread or one avoided liquidation pays for an entire year of Pro access. Instant delivery via Polar.sh (Card/Apple Pay) or USDC.</p>
    </section>

    <div class="cards-3" style="margin-bottom:32px;">
      <div class="card">
        <div class="kpi-label">Free Tier</div>
        <div class="kpi-val mono">$0</div>
        <p style="font-size:13.5px;color:var(--muted);">Great for manual checks &amp; single-trade risk math.</p>
        <ul style="list-style:none;display:grid;gap:8px;font-size:13.5px;margin:10px 0 18px;">
          <li>✓ Top 6 funding arbitrage spreads</li>
          <li>✓ All 25 coin liquidation calculators</li>
          <li>✓ Position sizing &amp; Half-Kelly tools</li>
          <li>✓ Public Telegram alerts (&ge;25% APR) &amp; 4H Squeeze radar</li>
        </ul>
        <a href="../" class="btn btn-secondary" style="margin-top:auto;">Use Free Screener</a>
      </div>

      <div class="card" style="border-color:var(--emerald);background:linear-gradient(170deg,#0c1a2a,#0b1322);">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <span class="kpi-label pos">Pro Subscription</span>
          <span class="pill pill-long">Most Popular</span>
        </div>
        <div class="kpi-val mono">${p['pro_monthly_usd']}<span style="font-size:14px;color:var(--muted)">/mo</span></div>
        <p style="font-size:13.5px;color:var(--muted);">Or <strong>${p['pro_annual_usd']}/yr</strong> (save 35%). Cancel anytime.</p>
        <ul style="list-style:none;display:grid;gap:8px;font-size:13.5px;margin:10px 0 18px;">
          <li>✓ <strong>All 25+ pairs across 9 live exchanges</strong> unlocked + CSV export</li>
          <li>✓ VIP Telegram Arb alerts (&ge;15% APR) with Entry Basis % &amp; auto <strong>EXIT WATCH</strong></li>
          <li>✓ VIP <strong>4H Quant Squeeze Watch</strong> (Ref Zone, Invalidation, 1.5R/2.5R &amp; outcome alerts)</li>
          <li>✓ Instant license key + private VIP Telegram invite via Polar.sh</li>
        </ul>
        <div style="display:grid;gap:8px;margin-top:auto;">
          <a href="{esc(p['polar_pro_monthly_url'])}" target="_blank" rel="noopener" class="btn btn-primary">Start Pro (${p['pro_monthly_usd']}/mo · Card)</a>
          {usdc_pro_btn}
        </div>
      </div>

      <div class="card" id="kit">
        <div class="kpi-label cyan">One-Time Digital Product</div>
        <div class="kpi-val mono">${p['digital_kit_usd']}<span style="font-size:14px;color:var(--muted)"> once</span></div>
        <p style="font-size:13.5px;color:var(--muted);">PerpEdge Quant Risk &amp; Funding Scanner Kit (Python + Sheets).</p>
        <ul style="list-style:none;display:grid;gap:8px;font-size:13.5px;margin:10px 0 18px;">
          <li>✓ Standalone zero-dependency Python scanner</li>
          <li>✓ Local Telegram funding-spread alert script</li>
          <li>✓ Liquidation &amp; Kelly Monte-Carlo risk simulator</li>
          <li>✓ Lifetime source code &amp; updates</li>
        </ul>
        <a href="{esc(p['polar_kit_url'])}" target="_blank" rel="noopener" class="btn btn-secondary" style="margin-top:auto;">Buy Digital Kit (${p['digital_kit_usd']})</a>
      </div>
    </div>

    <section class="panel">
      <h2 class="panel-title" style="margin-bottom:14px;">Recommended Trader Stack (Partner Perks)</h2>
      <div class="cards-3">
        <div class="card">
          <strong>{esc(partners['ledger']['name'])}</strong>
          <p style="font-size:13px;color:var(--muted);">Never leave idle yield on centralized exchanges. Sweep funding profits weekly to hardware cold storage.</p>
          <a href="{esc(partners['ledger']['affiliate_url'])}" target="_blank" rel="nofollow sponsored noopener" class="btn btn-secondary btn-sm" style="margin-top:auto;">{esc(partners['ledger']['cta_label'])}</a>
        </div>
        <div class="card">
          <strong>{esc(partners['koinly']['name'])}</strong>
          <p style="font-size:13px;color:var(--muted);">Reconcile thousands of perpetual funding payments and realized PnL automatically for tax season.</p>
          <a href="{esc(partners['koinly']['affiliate_url'])}" target="_blank" rel="nofollow sponsored noopener" class="btn btn-secondary btn-sm" style="margin-top:auto;">{esc(partners['koinly']['cta_label'])}</a>
        </div>
        <div class="card">
          <strong>{esc(partners['tradingview']['name'])}</strong>
          <p style="font-size:13px;color:var(--muted);">Combine PerpEdge funding signals with multi-timeframe perpetual basis charts.</p>
          <a href="{esc(partners['tradingview']['affiliate_url'])}" target="_blank" rel="nofollow sponsored noopener" class="btn btn-secondary btn-sm" style="margin-top:auto;">{esc(partners['tradingview']['cta_label'])}</a>
        </div>
      </div>
    </section>
    """

    return render_base_layout(
        title=f"PerpEdge Pro Alerts & Python Quant Risk Kit | {site_cfg['brand_name']}",
        description="Unlock full cross-exchange perpetual funding arbitrage alerts, CSV exports, and our standalone Python Risk & Scanner Kit.",
        canonical_path="/pro/",
        body_html=body,
        site_cfg=site_cfg,
        snapshot=snapshot,
        affiliates_cfg=affiliates_cfg,
        coins_cfg=coins_cfg,
        depth=1,
    )
