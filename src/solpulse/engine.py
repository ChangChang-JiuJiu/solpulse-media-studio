"""
Live CoinGecko Market-Structure Observatory & Automated Media Compiler.

Aggregates live CoinGecko macro data (/global, /coins/categories, /simple/price)
with CoinGecko Solana Onchain DEX datasets (/networks/solana/pools, trending_pools, new_pools)
to compute DEX HHI concentration, Long-Tail Velocity, Narrative Sector rotation,
and publication-ready media kits (5-post X thread, newsletter markdown, RSS feed).
"""
from __future__ import annotations

import asyncio
import os
import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

import httpx

from .models import (
    DexMarketShare,
    LongTailMover,
    MacroSnapshot,
    MediaPackage,
    NarrativeSector,
    ObservatoryReport,
    TweetDraft,
)

USER_AGENT = "SolPulse-Media-Studio/1.0 (Superteam CoinGecko Analytics & Media)"

SPOTLIGHT_KEYWORDS = (
    "solana",
    "tokenized",
    "real world assets",
    "rwa",
    "artificial intelligence",
    "ai agent",
    "depin",
    "meme",
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _safe_float(v: Any, default: float = 0.0) -> float:
    if v is None or v == "":
        return default
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _safe_int(v: Any, default: int = 0) -> int:
    if v is None or v == "":
        return default
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def fmt_usd(val: float | None) -> str:
    if val is None:
        return "N/A"
    if val == 0:
        return "$0.00"
    if abs(val) >= 1e12:
        return f"${val / 1e12:.2f}T"
    if abs(val) >= 1e9:
        return f"${val / 1e9:.2f}B"
    if abs(val) >= 1e6:
        return f"${val / 1e6:.2f}M"
    if abs(val) >= 1e3:
        return f"${val / 1e3:.1f}K"
    if abs(val) >= 1.0:
        return f"${val:.2f}"
    if abs(val) >= 0.0001:
        return f"${val:.5f}"
    return f"${val:.7f}"


def compute_hhi(shares_pct: list[float]) -> tuple[float, str]:
    """Compute Herfindahl-Hirschman Index (0 to 10,000) from market share percentages."""
    hhi = round(sum(s * s for s in shares_pct), 1)
    if hhi >= 2500:
        return hhi, "HIGHLY CONCENTRATED"
    if hhi >= 1500:
        return hhi, "MODERATELY CONCENTRATED"
    return hhi, "COMPETITIVE"


class SolPulseEngine:
    def __init__(self) -> None:
        self.pro_key = os.getenv("COINGECKO_PRO_API_KEY", "").strip()
        self.demo_key = os.getenv("COINGECKO_DEMO_API_KEY", "").strip()
        self.cg_base = "https://pro-api.coingecko.com/api/v3" if self.pro_key else "https://api.coingecko.com/api/v3"
        self.onchain_base = (
            "https://pro-api.coingecko.com/api/v3/onchain"
            if self.pro_key
            else "https://api.geckoterminal.com/api/v2"
        )
        self._cache: dict[str, tuple[float, Any]] = {}
        self._report_cache: tuple[float, ObservatoryReport] | None = None
        self._ttl = 180.0
        self._sem = asyncio.Semaphore(3 if self.pro_key else 1)
        self._min_gap = 0.05 if self.pro_key else 0.70
        self._last_ts = 0.0

    def _headers(self, for_cg: bool = False) -> dict[str, str]:
        h = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        if self.pro_key:
            h["x-cg-pro-api-key"] = self.pro_key
        elif for_cg and self.demo_key:
            h["x-cg-demo-api-key"] = self.demo_key
        return h

    async def _fetch_json(self, url: str, *, for_cg: bool = False) -> Any:
        now = time.monotonic()
        hit = self._cache.get(url)
        if hit and (now - hit[0]) < self._ttl:
            return hit[1]

        async with self._sem:
            now = time.monotonic()
            hit = self._cache.get(url)
            if hit and (now - hit[0]) < self._ttl:
                return hit[1]

            gap = self._min_gap - (now - self._last_ts)
            if gap > 0:
                await asyncio.sleep(gap)

            last_exc: Exception | None = None
            async with httpx.AsyncClient(timeout=20.0) as client:
                for attempt in range(4):
                    try:
                        self._last_ts = time.monotonic()
                        r = await client.get(url, headers=self._headers(for_cg=for_cg))
                        if r.status_code == 429 and attempt < 3:
                            await asyncio.sleep(min(6.0, float(r.headers.get("Retry-After", 2.0 * (attempt + 1)))))
                            continue
                        r.raise_for_status()
                        data = r.json()
                        self._cache[url] = (time.monotonic(), data)
                        return data
                    except Exception as exc:
                        last_exc = exc
                        if attempt < 3:
                            await asyncio.sleep(1.0 * (attempt + 1))
            raise last_exc or RuntimeError(f"Failed fetching {url}")

    @staticmethod
    def _parse_pool(p: dict[str, Any], feed_tag: str) -> LongTailMover | None:
        attrs = p.get("attributes") or {}
        rels = p.get("relationships") or {}
        pool_addr = attrs.get("address", "")
        base_id = ((rels.get("base_token") or {}).get("data") or {}).get("id", "")
        token_addr = base_id.split("solana_")[-1] if "solana_" in base_id else ""
        dex = ((rels.get("dex") or {}).get("data") or {}).get("id", "solana-dex")
        if not pool_addr or not token_addr:
            return None

        reserve = _safe_float(attrs.get("reserve_in_usd"), 0.0)
        vol24 = _safe_float((attrs.get("volume_usd") or {}).get("h24"), 0.0)
        p_chg = attrs.get("price_change_percentage") or {}
        chg1 = float(p_chg["h1"]) if p_chg.get("h1") not in (None, "") else None
        chg24 = float(p_chg["h24"]) if p_chg.get("h24") not in (None, "") else None
        tx24 = (attrs.get("transactions") or {}).get("h24") or {}
        buys = _safe_int(tx24.get("buys"), 0)
        sells = _safe_int(tx24.get("sells"), 0)
        tot_tx = buys + sells
        buy_share = round((buys / tot_tx) * 100.0, 1) if tot_tx > 0 else 50.0
        turnover = round(vol24 / reserve, 2) if reserve > 0 else 0.0
        price = float(attrs["base_token_price_usd"]) if attrs.get("base_token_price_usd") not in (None, "") else None

        return LongTailMover(
            pool_address=pool_addr,
            token_address=token_addr,
            name=attrs.get("name", token_addr[:8]),
            dex=dex,
            price_usd=price,
            reserve_usd=round(reserve, 2),
            volume_24h_usd=round(vol24, 2),
            change_1h_pct=round(chg1, 2) if chg1 is not None else None,
            change_24h_pct=round(chg24, 2) if chg24 is not None else None,
            turnover_24h=turnover,
            buys_24h=buys,
            sells_24h=sells,
            buy_share_pct=buy_share,
            feed_tag=feed_tag,
            geckoterminal_url=f"https://www.geckoterminal.com/solana/pools/{pool_addr}",
        )

    @staticmethod
    def _build_media_package(
        generated_at: str,
        macro: MacroSnapshot,
        dex_shares: list[DexMarketShare],
        hhi: float,
        hhi_label: str,
        velocity: float,
        total_sol_vol: float,
        top_movers: list[LongTailMover],
        fresh_launches: list[LongTailMover],
        top_narratives: list[NarrativeSector],
        spotlights: list[NarrativeSector],
    ) -> MediaPackage:
        date_str = generated_at[:10]
        lead_dex = dex_shares[0] if dex_shares else None
        lead_mover = top_movers[0] if top_movers else None
        lead_narr = top_narratives[0] if top_narratives else None

        headline = (
            f"Solana Long-Tail Pulse ({date_str}): "
            + (f"{lead_dex.dex_id.upper()} leads {lead_dex.volume_share_pct:.1f}% DEX flow" if lead_dex else "DEX flow rotation")
            + (f" as {lead_mover.name} surges {lead_mover.change_24h_pct:+.1f}%" if lead_mover and lead_mover.change_24h_pct is not None else "")
        )
        subheadline = (
            f"Tracking {macro.active_cryptocurrencies:,} CoinGecko coins, Solana DEX concentration (HHI {hhi:.0f} — {hhi_label}), "
            f"and {fmt_usd(total_sol_vol)} in sampled 24h long-tail pool volume."
        )

        # Build strict <= 280-char 5-post X (Twitter) Thread
        t1 = (
            f"1/5 Solana Long-Tail Pulse ({date_str}) — powered by @coingecko data:\n"
            f"• Global crypto: {fmt_usd(macro.total_market_cap_usd)} ({macro.market_cap_change_24h_pct:+.2f}% 24h)\n"
            f"• SOL: {fmt_usd(macro.sol_price_usd)} ({macro.sol_change_24h_pct or 0:+.2f}%) | Dominance: {macro.sol_dominance_pct:.2f}%\n"
            f"• Sampled Solana DEX 24h Vol: {fmt_usd(total_sol_vol)}"
        )[:278]

        dex_lines = "\n".join(
            f"• {d.dex_id}: {d.volume_share_pct:.1f}% vol ({fmt_usd(d.volume_24h_usd)})"
            for d in dex_shares[:4]
        )
        t2 = (
            f"2/5 Solana DEX Market Structure (HHI: {hhi:.0f} — {hhi_label}):\n"
            f"{dex_lines}\n"
            f"Long-Tail Velocity Index: {velocity:.1f}x daily liquidity turnover."
        )[:278]

        mover_lines = "\n".join(
            f"• {m.name} ({m.dex}): {m.change_24h_pct or 0:+.1f}% | Vol {fmt_usd(m.volume_24h_usd)} | Liq {fmt_usd(m.reserve_usd)}"
            for m in top_movers[:3]
        )
        t3 = f"3/5 Top Solana Long-Tail Movers (24h):\n{mover_lines}"[:278]

        narr_lines = "\n".join(
            f"• {n.name}: {n.market_cap_change_24h_pct:+.1f}% (MCap {fmt_usd(n.market_cap_usd)})"
            for n in (top_narratives[:3] if top_narratives else spotlights[:3])
        )
        t4 = f"4/5 Fastest-Rotating CoinGecko Narratives (24h):\n{narr_lines}"[:278]

        fresh_str = (
            f"Fresh launch watch: {fresh_launches[0].name} on {fresh_launches[0].dex} "
            f"({fmt_usd(fresh_launches[0].volume_24h_usd)} vol vs {fmt_usd(fresh_launches[0].reserve_usd)} reserve)."
            if fresh_launches
            else "Monitoring newly deployed Solana pools in real time."
        )
        t5 = (
            f"5/5 {fresh_str}\n"
            f"Explore live charts, download 1200x630 PNG infographics, or subscribe via RSS (/feed.xml) on SolPulse Media Studio."
        )[:278]

        tweets = [TweetDraft(index=i, text=t, char_count=len(t)) for i, t in enumerate([t1, t2, t3, t4, t5], 1)]

        # Editorial Daily Newsletter (Markdown)
        nl = [
            f"# {headline}",
            f"*{subheadline}*",
            f"*Generated UTC: {generated_at} | Data Source: CoinGecko API & Solana Onchain Pools*",
            "",
            "## 1. Macro Context",
            f"- **Active CoinGecko Assets:** {macro.active_cryptocurrencies:,}",
            f"- **Global Crypto Market Cap:** {fmt_usd(macro.total_market_cap_usd)} ({macro.market_cap_change_24h_pct:+.2f}% 24h)",
            f"- **Market Dominance:** BTC {macro.btc_dominance_pct:.2f}% | ETH {macro.eth_dominance_pct:.2f}% | **SOL {macro.sol_dominance_pct:.2f}%**",
            f"- **SOL Spot Price:** {fmt_usd(macro.sol_price_usd)} ({macro.sol_change_24h_pct or 0:+.2f}% 24h)",
            "",
            f"## 2. Solana DEX Venue Share (HHI = {hhi:.1f} · {hhi_label})",
            "| DEX Venue | Pools Sampled | 24h Volume | Vol Share | Liquidity Reserve |",
            "| :--- | :---: | :---: | :---: | :---: |",
        ]
        for d in dex_shares[:6]:
            nl.append(
                f"| `{d.dex_id}` | {d.pool_count} | {fmt_usd(d.volume_24h_usd)} | {d.volume_share_pct:.1f}% | {fmt_usd(d.reserve_usd)} |"
            )
        nl.extend([
            "",
            "## 3. Top Solana Long-Tail Movers",
            "| Pool | DEX | Price | 24h Chg | 24h Volume | Reserve | Turnover | Buy Ratio |",
            "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
        ])
        for m in top_movers[:8]:
            nl.append(
                f"| [{m.name}]({m.geckoterminal_url}) | {m.dex} | {fmt_usd(m.price_usd)} | "
                f"{(f'{m.change_24h_pct:+.1f}%' if m.change_24h_pct is not None else 'N/A')} | "
                f"{fmt_usd(m.volume_24h_usd)} | {fmt_usd(m.reserve_usd)} | {m.turnover_24h:.1f}x | {m.buy_share_pct:.0f}% |"
            )
        nl.extend([
            "",
            "## 4. Narrative & Sector Rotation (CoinGecko Categories)",
        ])
        for n in top_narratives[:5]:
            nl.append(f"- **{n.name}**: `{n.market_cap_change_24h_pct:+.2f}%` 24h | MCap {fmt_usd(n.market_cap_usd)} | 24h Vol {fmt_usd(n.volume_24h_usd)}")

        return MediaPackage(
            headline=headline,
            subheadline=subheadline,
            x_thread=tweets,
            newsletter_markdown="\n".join(nl),
        )

    async def build_report(self, force_refresh: bool = False) -> ObservatoryReport:
        now = time.monotonic()
        if not force_refresh and self._report_cache and (now - self._report_cache[0]) < self._ttl:
            return self._report_cache[1]

        urls = {
            "global": f"{self.cg_base}/global",
            "sol": f"{self.cg_base}/simple/price?ids=solana&vs_currencies=usd&include_24hr_change=true",
            "categories": f"{self.cg_base}/coins/categories?order=market_cap_change_24h_desc",
            "top_pools": f"{self.onchain_base}/networks/solana/pools?page=1",
            "trending": f"{self.onchain_base}/networks/solana/trending_pools?page=1",
            "new_pools": f"{self.onchain_base}/networks/solana/new_pools?page=1",
        }

        g_raw = await self._fetch_json(urls["global"], for_cg=True)
        sol_raw = await self._fetch_json(urls["sol"], for_cg=True)
        cat_raw = await self._fetch_json(urls["categories"], for_cg=True)
        top_raw = await self._fetch_json(urls["top_pools"])
        trend_raw = await self._fetch_json(urls["trending"])
        new_raw = await self._fetch_json(urls["new_pools"])

        g = g_raw.get("data") or {}
        dom = g.get("market_cap_percentage") or {}
        sol_d = sol_raw.get("solana") or {}
        macro = MacroSnapshot(
            active_cryptocurrencies=_safe_int(g.get("active_cryptocurrencies"), 0),
            total_market_cap_usd=_safe_float((g.get("total_market_cap") or {}).get("usd"), 0.0),
            total_volume_24h_usd=_safe_float((g.get("total_volume") or {}).get("usd"), 0.0),
            market_cap_change_24h_pct=round(_safe_float(g.get("market_cap_change_percentage_24h_usd"), 0.0), 2),
            btc_dominance_pct=round(_safe_float(dom.get("btc"), 0.0), 2),
            eth_dominance_pct=round(_safe_float(dom.get("eth"), 0.0), 2),
            sol_dominance_pct=round(_safe_float(dom.get("sol"), 0.0), 2),
            sol_price_usd=_safe_float(sol_d.get("usd"), 0.0) or None,
            sol_change_24h_pct=round(_safe_float(sol_d.get("usd_24h_change"), 0.0), 2),
        )

        # Deduplicate Solana pools across top, trending, and new launches
        pool_map: dict[str, LongTailMover] = {}
        fresh_list: list[LongTailMover] = []
        for raw, tag in [(top_raw, "top_pool"), (trend_raw, "trending"), (new_raw, "new_launch")]:
            for item in raw.get("data") or []:
                parsed = self._parse_pool(item, tag)
                if not parsed:
                    continue
                if tag == "new_launch":
                    fresh_list.append(parsed)
                if parsed.pool_address not in pool_map:
                    pool_map[parsed.pool_address] = parsed

        all_pools = list(pool_map.values())
        dex_vol: dict[str, float] = defaultdict(float)
        dex_res: dict[str, float] = defaultdict(float)
        dex_cnt: dict[str, int] = defaultdict(int)
        for p in all_pools:
            dex_vol[p.dex] += p.volume_24h_usd
            dex_res[p.dex] += p.reserve_usd
            dex_cnt[p.dex] += 1

        total_vol = sum(dex_vol.values())
        total_res = sum(dex_res.values())
        dex_shares: list[DexMarketShare] = []
        for dex_id in sorted(dex_vol.keys(), key=lambda k: dex_vol[k], reverse=True):
            v = dex_vol[dex_id]
            r = dex_res[dex_id]
            dex_shares.append(
                DexMarketShare(
                    dex_id=dex_id,
                    pool_count=dex_cnt[dex_id],
                    volume_24h_usd=round(v, 2),
                    reserve_usd=round(r, 2),
                    volume_share_pct=round((v / total_vol) * 100.0, 1) if total_vol > 0 else 0.0,
                    reserve_share_pct=round((r / total_res) * 100.0, 1) if total_res > 0 else 0.0,
                )
            )

        hhi, hhi_label = compute_hhi([d.volume_share_pct for d in dex_shares])

        # Long-Tail Velocity Index = median-capped average turnover across active trending/top pools
        turnovers = [min(100.0, p.turnover_24h) for p in all_pools if p.reserve_usd >= 10_000 and p.volume_24h_usd > 0]
        velocity = round(sum(turnovers) / len(turnovers), 2) if turnovers else 0.0

        # Narrative sectors (filter liquid categories >= $50M MCap to remove micro-dust noise)
        gainers: list[NarrativeSector] = []
        spotlights: list[NarrativeSector] = []
        for c in cat_raw if isinstance(cat_raw, list) else []:
            mcap = _safe_float(c.get("market_cap"), 0.0)
            vol = _safe_float(c.get("volume_24h"), 0.0)
            chg = _safe_float(c.get("market_cap_change_24h"), 0.0)
            name = c.get("name") or ""
            cid = c.get("id") or name.lower()
            is_spot = any(kw in name.lower() for kw in SPOTLIGHT_KEYWORDS)
            sec = NarrativeSector(
                id=cid,
                name=name,
                market_cap_usd=round(mcap, 2),
                volume_24h_usd=round(vol, 2),
                market_cap_change_24h_pct=round(chg, 2),
                is_spotlight=is_spot,
            )
            if mcap >= 50_000_000 and abs(chg) < 500:
                gainers.append(sec)
            if is_spot and mcap >= 50_000_000:
                spotlights.append(sec)

        gainers.sort(key=lambda s: s.market_cap_change_24h_pct, reverse=True)
        spotlights.sort(key=lambda s: s.market_cap_usd, reverse=True)

        top_movers = sorted(
            [p for p in all_pools if p.volume_24h_usd > 50_000],
            key=lambda p: (abs(p.change_24h_pct or 0.0) * 0.4 + min(50.0, p.turnover_24h)),
            reverse=True,
        )[:15]
        fresh_launches = sorted(fresh_list, key=lambda p: p.volume_24h_usd, reverse=True)[:10]

        gen_ts = _utc_now()
        media = self._build_media_package(
            gen_ts, macro, dex_shares, hhi, hhi_label, velocity, total_vol, top_movers, fresh_launches, gainers[:8], spotlights[:8]
        )

        report = ObservatoryReport(
            generated_at_utc=gen_ts,
            data_tier="coingecko_pro" if self.pro_key else "coingecko_live_free",
            macro=macro,
            dex_hhi_score=hhi,
            dex_concentration_label=hhi_label,
            long_tail_velocity_index=velocity,
            sampled_solana_volume_24h_usd=round(total_vol, 2),
            sampled_solana_reserve_usd=round(total_res, 2),
            dex_shares=dex_shares[:8],
            narratives_top_gainers=gainers[:10],
            narratives_spotlight=spotlights[:8],
            top_movers=top_movers,
            fresh_launches=fresh_launches,
            media=media,
            sources=list(urls.values()),
        )
        self._report_cache = (time.monotonic(), report)
        return report
