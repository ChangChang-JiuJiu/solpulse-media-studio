# SolPulse Media Studio

> **Solana Long-Tail Market-Structure Observatory, Live SVG Infographic Engine & Automated Crypto Newsroom — Powered by CoinGecko API.**
> Built for the **Superteam Earn × CoinGecko Long Tail Hackathon — Track 2: Analytics, Data & Media**.

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/ChangChang-JiuJiu/solpulse-media-studio)

---

## Why SolPulse?

Crypto analysts, newsletters, and media desks spend hours stitching together global macro stats, narrative sector rotation, and Solana DEX long-tail volume before they can publish a single morning brief or shareable chart.

**SolPulse Media Studio** turns live CoinGecko Market + Solana Onchain data into **instant, publication-ready analytics and media assets** with zero mock data:

1. **Solana DEX Market-Structure Observatory**
   - Live cross-DEX volume share across Raydium, PumpSwap, Meteora, Orca, and emerging venues.
   - Real-time **Herfindahl-Hirschman Index (HHI)** venue concentration gauge (`Competitive` / `Moderately Concentrated` / `Concentrated`).
   - **Long-Tail Velocity Index** measuring average 24h capital turnover (`24h Volume / Reserve`) across Solana's trending and newly launched pools.
2. **Global Macro & Narrative Sector Rotation**
   - Live global crypto market cap, 24h volume, BTC/SOL dominance, and active coin count (`/api/v3/global`).
   - Top rotating narratives + Solana ecosystem sector spotlight from `/api/v3/coins/categories`.
3. **Server-Rendered 1200×630 Publication Infographic Cards**
   - Dynamic SVG daily pulse card (`/api/card/daily.svg`) and per-pool alpha cards (`/api/card/pool/{pool_address}.svg`).
   - Built-in client-side Canvas PNG export for 1-click posting to X, Substack, or Discord.
4. **Automated Newsroom & Syndication Engine**
   - Ready-to-post **5-tweet X Thread** (strict `<= 280` character enforcement per tweet with copy buttons).
   - Ready-to-publish **Markdown Daily Brief** (`/api/export/newsletter.md`).
   - Live **RSS 2.0 Syndication Feed** (`/feed.xml`) for newsrooms, Discord/Telegram bots, and aggregators.

---

## Architecture

```mermaid
flowchart LR
    CG1["CoinGecko Market API<br/>(/global, /simple/price, /coins/categories)"] --> Engine["SolPulseEngine<br/>180s Cache + Rate Pacer"]
    CG2["CoinGecko Solana Onchain API<br/>(/pools, /trending_pools, /new_pools)"] --> Engine
    Engine --> Metrics["Market Structure Math<br/>DEX Share · HHI · Velocity Index"]
    Engine --> Media["Media Generator<br/>5-Tweet Thread · MD Brief"]
    Metrics --> UI["Editorial Newsroom UI<br/>(static/index.html)"]
    Metrics --> SVG["SVG Renderer<br/>1200x630 Cards + PNG Export"]
    Media --> UI
    Media --> RSS["RSS 2.0 Feed<br/>(/feed.xml)"]
```

---

## Live API Endpoints

| Endpoint | Media Type | Purpose |
| :--- | :--- | :--- |
| `GET /` | `text/html` | Editorial Newsroom Web App |
| `GET /api/health` | `application/json` | Health check + active CoinGecko tier (`coingecko_pro` or `coingecko_live_free`) |
| `GET /api/observatory` | `application/json` | Full live market-structure report, narratives, movers, fresh launches & media package |
| `GET /api/card/daily.svg` | `image/svg+xml` | Live 1200×630 Daily Solana Pulse infographic card |
| `GET /api/card/pool/{pool_address}.svg` | `image/svg+xml` | Live 1200×630 single-pool alpha infographic card |
| `GET /api/export/newsletter.md` | `text/markdown` | Publication-ready daily Solana long-tail Markdown brief |
| `GET /feed.xml` | `application/rss+xml` | Live RSS 2.0 feed of top Solana long-tail pool alerts |

---

## Quickstart (Local)

Requires Python 3.11+ and [`uv`](https://docs.astral.sh/uv/). Works out of the box on CoinGecko's live public endpoints and automatically upgrades to CoinGecko Pro / Analyst tier if `COINGECKO_PRO_API_KEY` is set in `.env`.

```bash
cp .env.example .env
uv sync --extra dev
uv run pytest -v
uv run uvicorn solpulse.app:app --host 127.0.0.1 --port 8081
```

Open `http://127.0.0.1:8081`.

---

## Data Attribution & Integrity

- **100% Live Data**: Every metric, DEX share bar, SVG card, RSS item, and tweet draft is computed directly from live CoinGecko responses at request time (cached 180s to respect free-tier rate limits). Zero hardcoded or mock numbers.
- **Data provided by [CoinGecko](https://www.coingecko.com/en/api)**.

## License

MIT
