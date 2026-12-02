from __future__ import annotations

from pydantic import BaseModel, Field


class MacroSnapshot(BaseModel):
    active_cryptocurrencies: int
    total_market_cap_usd: float
    total_volume_24h_usd: float
    market_cap_change_24h_pct: float
    btc_dominance_pct: float
    eth_dominance_pct: float
    sol_dominance_pct: float
    sol_price_usd: float | None = None
    sol_change_24h_pct: float | None = None


class DexMarketShare(BaseModel):
    dex_id: str
    pool_count: int
    volume_24h_usd: float
    reserve_usd: float
    volume_share_pct: float
    reserve_share_pct: float


class NarrativeSector(BaseModel):
    id: str
    name: str
    market_cap_usd: float
    volume_24h_usd: float
    market_cap_change_24h_pct: float
    is_spotlight: bool = False


class LongTailMover(BaseModel):
    pool_address: str
    token_address: str
    name: str
    dex: str
    price_usd: float | None = None
    reserve_usd: float
    volume_24h_usd: float
    change_1h_pct: float | None = None
    change_24h_pct: float | None = None
    turnover_24h: float
    buys_24h: int
    sells_24h: int
    buy_share_pct: float
    feed_tag: str  # "trending" | "top_pool" | "new_launch"
    geckoterminal_url: str


class TweetDraft(BaseModel):
    index: int
    text: str
    char_count: int


class MediaPackage(BaseModel):
    headline: str
    subheadline: str
    x_thread: list[TweetDraft]
    newsletter_markdown: str
    daily_card_svg_url: str = "/api/card/daily.svg"
    rss_feed_url: str = "/feed.xml"


class ObservatoryReport(BaseModel):
    generated_at_utc: str
    data_tier: str
    macro: MacroSnapshot
    dex_hhi_score: float
    dex_concentration_label: str  # "COMPETITIVE" | "MODERATELY CONCENTRATED" | "HIGHLY CONCENTRATED"
    long_tail_velocity_index: float
    sampled_solana_volume_24h_usd: float
    sampled_solana_reserve_usd: float
    dex_shares: list[DexMarketShare]
    narratives_top_gainers: list[NarrativeSector]
    narratives_spotlight: list[NarrativeSector]
    top_movers: list[LongTailMover]
    fresh_launches: list[LongTailMover]
    media: MediaPackage
    sources: list[str] = Field(default_factory=list)
