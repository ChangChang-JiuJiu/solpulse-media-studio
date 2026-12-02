"""FastAPI application for SolPulse Media Studio (Superteam CoinGecko Track 2: Analytics, Data & Media)."""
from __future__ import annotations

from html import escape
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse, Response

from .engine import SolPulseEngine, fmt_usd
from .infographic import render_daily_pulse_svg, render_pool_card_svg

load_dotenv()

STATIC_DIR = Path(__file__).resolve().parent.parent.parent / "static"

app = FastAPI(
    title="SolPulse Media Studio",
    description="Solana Long-Tail Market-Structure Observatory, Infographic Card Renderer & Automated Media Feed powered by CoinGecko API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "OPTIONS"],
    allow_headers=["*"],
)

engine = SolPulseEngine()


@app.get("/", include_in_schema=False)
async def serve_ui() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
async def health() -> dict:
    return {
        "status": "ok",
        "service": "solpulse-media-studio",
        "data_tier": "coingecko_pro" if engine.pro_key else "coingecko_live_free",
    }


@app.get("/api/observatory")
async def get_observatory(refresh: bool = False):
    try:
        return await engine.build_report(force_refresh=refresh)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"CoinGecko Observatory error: {exc}") from exc


@app.get("/api/card/daily.svg")
async def daily_infographic_card():
    try:
        report = await engine.build_report()
        svg = render_daily_pulse_svg(report)
        return Response(content=svg, media_type="image/svg+xml")
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.get("/api/card/pool/{pool_address}.svg")
async def pool_infographic_card(pool_address: str):
    report = await engine.build_report()
    all_items = report.top_movers + report.fresh_launches
    match = next((m for m in all_items if m.pool_address == pool_address), None)
    if not match:
        raise HTTPException(status_code=404, detail="Pool not in current live snapshot")
    svg = render_pool_card_svg(match, report.generated_at_utc)
    return Response(content=svg, media_type="image/svg+xml")


@app.get("/api/export/newsletter.md")
async def export_newsletter():
    report = await engine.build_report()
    return PlainTextResponse(content=report.media.newsletter_markdown, media_type="text/markdown; charset=utf-8")


@app.get("/feed.xml")
async def rss_media_feed():
    """Live RSS 2.0 media feed for newsrooms, Discord/Telegram bots, and aggregators."""
    report = await engine.build_report()
    items_xml = []
    for mv in report.top_movers[:10]:
        chg = f"{mv.change_24h_pct:+.1f}%" if mv.change_24h_pct is not None else "N/A"
        title = escape(f"[Solana {mv.dex.upper()}] {mv.name}: {chg} 24h | Vol {fmt_usd(mv.volume_24h_usd)}")
        desc = escape(
            f"Live CoinGecko Solana onchain alert: {mv.name} on {mv.dex} trades at {fmt_usd(mv.price_usd)} "
            f"with {fmt_usd(mv.volume_24h_usd)} 24h volume, {fmt_usd(mv.reserve_usd)} liquidity reserve "
            f"({mv.turnover_24h:.1f}x daily turnover), and {mv.buy_share_pct:.1f}% buy order share."
        )
        link = escape(mv.geckoterminal_url)
        guid = escape(f"solpulse-{mv.pool_address}-{report.generated_at_utc[:13]}")
        items_xml.append(
            f"    <item>\n"
            f"      <title>{title}</title>\n"
            f"      <link>{link}</link>\n"
            f"      <guid isPermaLink=\"false\">{guid}</guid>\n"
            f"      <description>{desc}</description>\n"
            f"    </item>"
        )

    rss = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n'
        "  <channel>\n"
        f"    <title>{escape(report.media.headline)}</title>\n"
        "    <link>https://www.geckoterminal.com/solana/pools</link>\n"
        f"    <description>{escape(report.media.subheadline)}</description>\n"
        f"    <lastBuildDate>{escape(report.generated_at_utc)}</lastBuildDate>\n"
        + "\n".join(items_xml)
        + "\n  </channel>\n</rss>\n"
    )
    return Response(content=rss, media_type="application/rss+xml; charset=utf-8")
