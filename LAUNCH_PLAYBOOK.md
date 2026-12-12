# Checklist de Lanzamiento en Producción — PerpEdge (45 Minutos, `< $15 USD`)

Todo el motor técnico ya está programado y probado en esta carpeta. Sigue estos **6 pasos en orden** para conectar tus cuentas reales, activar el piloto automático 24/7 y empezar a monetizar en dólares/USDC.

---

## Paso 1: Comprar Dominio y Subir el Código a GitHub (10 min · `~$11 USD`)
1. Registra un dominio `.com` o `.io` en **Cloudflare Registrar** o **Porkbun** (ej. `perpedge.io`, `fundingradar.io`, `perpsignal.com`).
2. Actualiza `"domain"`, `"brand_name"` y `"contact_email"` en `config/site.json`.
3. Crea un repositorio privado o público en **GitHub** y sube la carpeta `perpedge/`:
   ```bash
   git init
   git add .
   git commit -m "Launch PerpEdge automated pSEO & alerts engine"
   git remote add origin https://github.com/TU_USUARIO/perpedge.git
   git push -u origin main
   ```

---

## Paso 2: Activar tus Enlaces de Afiliado — Monetización Día 1 (10 min · `$0`)
Regístrate gratis como partner/referido y pega tus enlaces reales en `config/affiliates.json`:
1. **Hyperliquid:** Conecta tu wallet en `app.hyperliquid.xyz` → sección *Referrals* → crea tu código.
2. **Bybit Partner / Affiliates:** `affiliates.bybit.com` (30%–50% recurrente de comisiones de trading).
3. **OKX Affiliates:** `okx.com/affiliates` (30%–50% recurrente).
4. **Binance Affiliates / Referral:** `binance.com/en/activity/referral`.
5. **Koinly & Ledger Partners:** para monetizar seguridad e impuestos cripto.

> Al guardar `config/affiliates.json` y hacer push, **las 83 páginas web y los bots actualizan automáticamente tus enlaces**.

---

## Paso 3: Configurar Cobros Internacionales sin LLC (10 min · `$0` fijo)
1. **Cobro con Tarjeta / Apple Pay (Merchant of Record — maneja impuestos mundiales por ti):**
   - Crea cuenta gratis en **[Polar.sh](https://polar.sh)** (o Lemon Squeezy / Paddle).
   - Crea 3 productos:
     - `PerpEdge Pro Monthly` (`$19/mes`)
     - `PerpEdge Pro Annual` (`$149/año`)
     - `PerpEdge Quant Risk & Scanner Kit` (`$39` pago único — sube el archivo `digital_kit/perp_risk_toolkit.py` empaquetado en ZIP!).
   - Pega las 3 URLs de checkout en `config/site.json`.
2. **Cobro en Cripto (USDC/USDT — 0% contracargos):**
   - Crea cuenta gratis en **NOWPayments** (o Helio) → crea link de pago de `$19` / `$149` → pégalo en `"usdc_checkout_url"` dentro de `config/site.json`.
3. **Retiro a tu banco:** Conecta **Payoneer** o **Wise** (o tu wallet USDC para pagos cripto).

---

## Paso 4: Desplegar Web Gratis + API Serverless en Cloudflare (8 min · `$0/mes`)
1. Entra a **Cloudflare Dashboard → Workers & Pages → Create → Pages → Connect to Git**.
   - Selecciona tu repo de GitHub.
   - **Build command:** `python3 run_autopilot.py --all --live`
   - **Build output directory:** `dist`
2. Conecta tu dominio personalizado a Cloudflare Pages (SSL automático gratis).
3. Despliega `api/cloudflare_worker.js` como Worker mapeado a `tudominio.com/api/*` con un KV Namespace `PERPEDGE_KV` y tus secrets (`RESEND_API_KEY`, `POLAR_WEBHOOK_SECRET`, `PRO_TELEGRAM_INVITE_URL`) para que:
   - Cada pago genere y envíe automáticamente la clave `PE-PRO-...` por email.
   - Cada lead del formulario se guarde y reciba el email de bienvenida.

---

## Paso 5: Encender el Piloto Automático 24/7 en GitHub Actions (5 min · `$0/mes`)
1. Crea un bot gratis en Telegram hablando con `@BotFather` → copia `TELEGRAM_BOT_TOKEN`.
2. Crea dos canales en Telegram:
   - **Canal Público Gratis** (`@PerpEdgeAlerts`) → agrega el bot como admin → obtén el chat ID (`TELEGRAM_FREE_CHAT_ID`).
   - **Canal Privado VIP Pro** → agrega el bot como admin → obtén el chat ID (`TELEGRAM_PRO_CHAT_ID`) y el link de invitación.
3. En tu repo de GitHub ve a **Settings → Secrets and variables → Actions** y agrega:
   - `TELEGRAM_BOT_TOKEN`, `TELEGRAM_FREE_CHAT_ID`, `TELEGRAM_PRO_CHAT_ID`
   - `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_PAGES_PROJECT`
   - `RESEND_API_KEY` (opcional para newsletter diario)
4. Desde ese instante, `.github/workflows/autopilot.yml` correrá **cada 4 horas automáticamente**: descarga tasas en vivo, reconstruye las 83 páginas SEO, envía alertas a Telegram/Discord, genera tus hilos de X + guiones de Shorts + tarjetas SVG y actualiza el sitio en Cloudflare.

---

## Paso 6: Despegue de Tráfico (Semanas 1 a 4 — 30 min/semana)
1. **Google Search Console & Bing Webmaster Tools:** Verifica tu dominio y envía `https://tudominio.com/sitemap.xml` el Día 1.
2. **Distribución Diaria Automática:** Cada mañana abre `output/social/YYYY-MM-DD/` (o el Artifact de GitHub Actions):
   - Publica `x_thread.txt` junto con `dist/cards/daily_arb_landscape.svg` en X/Twitter (puedes programarlo en Buffer/Typefully/Postiz).
   - Sube `dist/cards/daily_arb_vertical.svg` + narración de `shorts_script.md` en YouTube Shorts, TikTok y Pinterest.
3. **Lanzamiento Inicial en Directorios (Backlinks gratuitos de alta autoridad):**
   - Publica PerpEdge en Product Hunt, AlternativeTo, SaaSHub, BetaList y comunidades cuantitativas de trading compartiendo la herramienta gratuita de Funding Arbitrage (sin spam).

---

## Comandos Locales Útiles
```bash
# Ejecutar toda la máquina en modo prueba offline
python3 run_autopilot.py --all --offline

# Ejecutar con datos EN VIVO de Hyperliquid, Bybit, Binance y OKX
python3 run_autopilot.py --all --live

# Abrir vista previa local del sitio en tu navegador
python3 run_autopilot.py --serve --port 8080

# Correr toda la suite de pruebas automáticas
python3 tests/test_suite.py
```
