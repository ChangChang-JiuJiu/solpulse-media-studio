"""
Server-Rendered 1200x630 Editorial Infographic Card Generator (SVG -> Downloadable SVG/PNG).

Produces clean, publication-ready social media cards directly from live CoinGecko Solana data.
"""
from __future__ import annotations

from html import escape

from .engine import fmt_usd
from .models import LongTailMover, ObservatoryReport

BAR_COLORS = ["#f59e0b", "#6366f1", "#10b981", "#ec4899", "#06b6d4"]


def render_daily_pulse_svg(report: ObservatoryReport) -> str:
    m = report.macro
    date_str = escape(report.generated_at_utc[:16].replace("T", " ") + " UTC")
    sol_price = escape(fmt_usd(m.sol_price_usd))
    sol_chg = f"{m.sol_change_24h_pct:+.2f}%" if m.sol_change_24h_pct is not None else "0.00%"
    sol_color = "#34d399" if (m.sol_change_24h_pct or 0) >= 0 else "#fb7185"

    # DEX Share horizontal bars (left column)
    dex_svg = []
    for idx, d in enumerate(report.dex_shares[:5]):
        y = 265 + idx * 56
        bar_w = max(8, int(d.volume_share_pct * 3.8))
        color = BAR_COLORS[idx % len(BAR_COLORS)]
        dex_label = d.dex_id.replace("-solana", "").upper()[:20]
        dex_svg.append(
            f'<text x="56" y="{y}" fill="#e2e8f0" font-size="16" font-weight="700" font-family="ui-monospace, monospace">{escape(dex_label)}</text>'
            f'<text x="540" y="{y}" fill="#94a3b8" font-size="15" text-anchor="end" font-family="ui-monospace, monospace">{d.volume_share_pct:.1f}% · {escape(fmt_usd(d.volume_24h_usd))}</text>'
            f'<rect x="56" y="{y + 10}" width="484" height="12" rx="6" fill="#1e293b"/>'
            f'<rect x="56" y="{y + 10}" width="{min(484, bar_w)}" height="12" rx="6" fill="{color}"/>'
        )

    # Top Solana Long-Tail Movers (right column)
    movers_svg = []
    for idx, mv in enumerate(report.top_movers[:5]):
        y = 272 + idx * 56
        chg_str = f"{mv.change_24h_pct:+.1f}%" if mv.change_24h_pct is not None else "N/A"
        c_col = "#34d399" if (mv.change_24h_pct or 0) >= 0 else "#fb7185"
        movers_svg.append(
            f'<rect x="612" y="{y - 26}" width="532" height="46" rx="10" fill="#0f172a" stroke="#1e293b" stroke-width="1"/>'
            f'<text x="630" y="{y}" fill="#f8fafc" font-size="16" font-weight="700" font-family="ui-sans-serif, system-ui">{escape(mv.name[:20])}</text>'
            f'<text x="845" y="{y}" fill="#94a3b8" font-size="14" font-family="ui-monospace, monospace">{escape(mv.dex[:10])}</text>'
            f'<text x="1015" y="{y}" fill="#e2e8f0" font-size="14" text-anchor="end" font-family="ui-monospace, monospace">{escape(fmt_usd(mv.volume_24h_usd))}</text>'
            f'<text x="1126" y="{y}" fill="{c_col}" font-size="16" font-weight="700" text-anchor="end" font-family="ui-monospace, monospace">{escape(chg_str)}</text>'
        )

    lead_narr = report.narratives_top_gainers[0] if report.narratives_top_gainers else None
    narr_txt = (
        f"Leading Narrative: {lead_narr.name} ({lead_narr.market_cap_change_24h_pct:+.1f}% 24h)"
        if lead_narr
        else "Live Solana Long-Tail Observatory"
    )

    hhi_short = {
        "HIGHLY CONCENTRATED": "CONCENTRATED",
        "MODERATELY CONCENTRATED": "MODERATE",
        "COMPETITIVE": "COMPETITIVE",
    }.get(report.dex_concentration_label, report.dex_concentration_label[:12])

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#090d1a"/>
      <stop offset="100%" stop-color="#131126"/>
    </linearGradient>
    <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#f59e0b"/>
      <stop offset="100%" stop-color="#6366f1"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="630" fill="url(#bg)"/>
  <rect x="0" y="0" width="1200" height="6" fill="url(#accent)"/>

  <!-- Header -->
  <text x="56" y="64" fill="#f59e0b" font-size="16" font-weight="700" letter-spacing="2" font-family="ui-monospace, monospace">SOLPULSE MEDIA STUDIO · POWERED BY COINGECKO API</text>
  <text x="56" y="106" fill="#ffffff" font-size="34" font-weight="900" font-family="ui-sans-serif, system-ui">Solana Long-Tail Market Structure Pulse</text>
  <text x="1144" y="64" fill="#94a3b8" font-size="14" text-anchor="end" font-family="ui-monospace, monospace">{date_str}</text>

  <!-- KPI Cards -->
  <rect x="56" y="132" width="255" height="78" rx="12" fill="#0f172a" stroke="#334155"/>
  <text x="74" y="158" fill="#94a3b8" font-size="13" font-family="ui-monospace, monospace">SOL SPOT · DOM {m.sol_dominance_pct:.2f}%</text>
  <text x="74" y="192" fill="#ffffff" font-size="24" font-weight="800" font-family="ui-monospace, monospace">{sol_price} <tspan fill="{sol_color}" font-size="15">{escape(sol_chg)}</tspan></text>

  <rect x="331" y="132" width="255" height="78" rx="12" fill="#0f172a" stroke="#334155"/>
  <text x="349" y="158" fill="#94a3b8" font-size="13" font-family="ui-monospace, monospace">SAMPLED SOL DEX 24H VOL</text>
  <text x="349" y="192" fill="#f59e0b" font-size="24" font-weight="800" font-family="ui-monospace, monospace">{escape(fmt_usd(report.sampled_solana_volume_24h_usd))}</text>

  <rect x="606" y="132" width="265" height="78" rx="12" fill="#0f172a" stroke="#334155"/>
  <text x="624" y="158" fill="#94a3b8" font-size="13" font-family="ui-monospace, monospace">DEX CONCENTRATION (HHI)</text>
  <text x="624" y="192" fill="#818cf8" font-size="24" font-weight="800" font-family="ui-monospace, monospace">{report.dex_hhi_score:.0f} <tspan fill="#cbd5e1" font-size="12">{escape(hhi_short)}</tspan></text>

  <rect x="891" y="132" width="253" height="78" rx="12" fill="#0f172a" stroke="#334155"/>
  <text x="909" y="158" fill="#94a3b8" font-size="13" font-family="ui-monospace, monospace">LONG-TAIL VELOCITY</text>
  <text x="909" y="192" fill="#34d399" font-size="24" font-weight="800" font-family="ui-monospace, monospace">{report.long_tail_velocity_index:.1f}x <tspan fill="#94a3b8" font-size="13">vol/liq</tspan></text>

  <!-- Column Headers -->
  <text x="56" y="238" fill="#f59e0b" font-size="14" font-weight="700" letter-spacing="1.5" font-family="ui-monospace, monospace">SOLANA DEX VENUE SHARE (24H VOLUME)</text>
  <text x="612" y="238" fill="#818cf8" font-size="14" font-weight="700" letter-spacing="1.5" font-family="ui-monospace, monospace">TOP LONG-TAIL MOVERS (VOL &amp; 24H CHG)</text>

  {"".join(dex_svg)}
  {"".join(movers_svg)}

  <!-- Footer -->
  <line x1="56" y1="562" x2="1144" y2="562" stroke="#1e293b" stroke-width="1"/>
  <text x="56" y="596" fill="#cbd5e1" font-size="15" font-weight="600" font-family="ui-sans-serif, system-ui">{escape(narr_txt)}</text>
  <text x="1144" y="596" fill="#64748b" font-size="14" text-anchor="end" font-family="ui-monospace, monospace">Data: CoinGecko API ({m.active_cryptocurrencies:,} coins) · SolPulse Observatory</text>
</svg>"""


def render_pool_card_svg(mover: LongTailMover, generated_at: str) -> str:
    chg24 = f"{mover.change_24h_pct:+.2f}%" if mover.change_24h_pct is not None else "N/A"
    chg_col = "#34d399" if (mover.change_24h_pct or 0) >= 0 else "#fb7185"
    buy_w = max(10, int(mover.buy_share_pct * 9.8))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
  <rect width="1200" height="630" fill="#090d1a"/>
  <rect x="0" y="0" width="1200" height="8" fill="{chg_col}"/>
  <text x="64" y="76" fill="#f59e0b" font-size="16" font-weight="700" letter-spacing="2" font-family="ui-monospace, monospace">SOLPULSE SPOTLIGHT CARD · SOLANA LONG-TAIL ({escape(mover.dex.upper())})</text>
  <text x="64" y="142" fill="#ffffff" font-size="48" font-weight="900" font-family="ui-sans-serif, system-ui">{escape(mover.name)}</text>
  <text x="64" y="182" fill="#94a3b8" font-size="18" font-family="ui-monospace, monospace">Mint: {escape(mover.token_address)}</text>

  <text x="1136" y="138" fill="{chg_col}" font-size="46" font-weight="900" text-anchor="end" font-family="ui-monospace, monospace">{escape(chg24)}</text>
  <text x="1136" y="176" fill="#e2e8f0" font-size="22" text-anchor="end" font-family="ui-monospace, monospace">Price {escape(fmt_usd(mover.price_usd))}</text>

  <rect x="64" y="232" width="335" height="128" rx="14" fill="#0f172a" stroke="#334155"/>
  <text x="88" y="272" fill="#94a3b8" font-size="16" font-family="ui-monospace, monospace">24H DEX VOLUME</text>
  <text x="88" y="328" fill="#ffffff" font-size="36" font-weight="800" font-family="ui-monospace, monospace">{escape(fmt_usd(mover.volume_24h_usd))}</text>

  <rect x="432" y="232" width="335" height="128" rx="14" fill="#0f172a" stroke="#334155"/>
  <text x="456" y="272" fill="#94a3b8" font-size="16" font-family="ui-monospace, monospace">LIQUIDITY RESERVE</text>
  <text x="456" y="328" fill="#f59e0b" font-size="36" font-weight="800" font-family="ui-monospace, monospace">{escape(fmt_usd(mover.reserve_usd))}</text>

  <rect x="800" y="232" width="336" height="128" rx="14" fill="#0f172a" stroke="#334155"/>
  <text x="824" y="272" fill="#94a3b8" font-size="16" font-family="ui-monospace, monospace">24H TURNOVER RATIO</text>
  <text x="824" y="328" fill="#818cf8" font-size="36" font-weight="800" font-family="ui-monospace, monospace">{mover.turnover_24h:.1f}x</text>

  <text x="64" y="424" fill="#cbd5e1" font-size="18" font-weight="700" font-family="ui-monospace, monospace">ORDER FLOW BALANCE: {mover.buys_24h:,} BUYS ({mover.buy_share_pct:.1f}%) vs {mover.sells_24h:,} SELLS</text>
  <rect x="64" y="446" width="1072" height="24" rx="12" fill="#fb7185"/>
  <rect x="64" y="446" width="{min(1072, buy_w)}" height="24" rx="12" fill="#34d399"/>

  <text x="64" y="576" fill="#64748b" font-size="16" font-family="ui-monospace, monospace">Live CoinGecko Onchain Solana Data · {escape(generated_at)}</text>
</svg>"""
