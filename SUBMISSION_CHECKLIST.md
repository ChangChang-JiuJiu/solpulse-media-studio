# Superteam Earn Submission Checklist — Track 2: Analytics, Data & Media

- **Track:** CoinGecko Long Tail Hackathon — **Track 2: Analytics, Data & Media** (`$6,250 USDC` pool: 1st `$3,000`, 2nd `$2,000`, 3rd `$1,250`)
- **Project Name:** SolPulse Media Studio
- **Distinctness vs Track 1 (`SolTail Sentinel`):** Completely independent repository, UI aesthetic (editorial amber/indigo newsroom vs dark risk terminal), analytics engine (cross-DEX HHI concentration, global macro, narrative sector rotation, 1200×630 SVG infographic engine, 5-tweet thread generator, Markdown brief & RSS 2.0 feed).
- **Deadline:** `2026-12-15 23:59 UTC` (Winners announced `2026-12-22`)

## Pre-Submission Checklist

- [x] 100% live CoinGecko API + Solana Onchain data (zero mock/hardcoded data)
- [x] Zero secrets / `.env` files committed to Git
- [x] Public GitHub repository (`https://github.com/ChangChang-JiuJiu/solpulse-media-studio`)
- [x] MIT License + `Dockerfile` + `render.yaml` 1-click cloud deploy
- [ ] Click Render 1-Click Deploy (`https://render.com/deploy?repo=https://github.com/ChangChang-JiuJiu/solpulse-media-studio`) to get a live public URL (optional: set `COINGECKO_PRO_API_KEY` in Render env vars after claiming free Analyst API before Dec 12)
- [ ] Record 60–90s demo video (storyboard below) and upload to YouTube / Loom / X
- [ ] Submit on Superteam Earn Track 2 page before `2026-12-15 23:59 UTC`

## 90-Second Demo Video Storyboard

1. **0:00 – 0:15 (Hook & Live Macro):** Open live SolPulse UI. Point to live BTC/SOL dominance, active coins count, Solana DEX HHI concentration score, and Long-Tail Velocity Index powered by CoinGecko.
2. **0:15 – 0:40 (Infographic Engine):** Show the live 1200×630 SVG Daily Pulse Card rendered server-side (`/api/card/daily.svg`), click **Download PNG**, and open `/api/card/pool/{pool_address}.svg` for a top mover.
3. **0:40 – 1:05 (Narratives & Long-Tail Movers):** Switch to **Narratives & Movers** tab showing rotating CoinGecko categories, Solana ecosystem spotlight, and fresh launches with turnover & buy-pressure ratios.
4. **1:05 – 1:30 (Automated Newsroom & RSS):** Switch to **Media Studio** tab, show the auto-generated 5-tweet X Thread (`<=280` chars each), click **Copy Thread**, preview the Markdown Newsletter, and briefly show live `/feed.xml` RSS 2.0 XML.
