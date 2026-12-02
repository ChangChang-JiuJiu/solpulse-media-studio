from __future__ import annotations

import xml.etree.ElementTree as ET
from fastapi.testclient import TestClient

from solpulse.app import app
from solpulse.engine import compute_hhi


def test_hhi_concentration_math():
    hhi, label = compute_hhi([25.0, 25.0, 25.0, 25.0])
    assert hhi == 2500.0
    assert label == "HIGHLY CONCENTRATED"

    hhi2, label2 = compute_hhi([20.0, 20.0, 20.0, 20.0, 20.0])
    assert hhi2 == 2000.0
    assert label2 == "MODERATELY CONCENTRATED"

    hhi3, label3 = compute_hhi([10.0] * 10)
    assert hhi3 == 1000.0
    assert label3 == "COMPETITIVE"


def test_live_observatory_infographics_and_rss():
    client = TestClient(app)

    r_h = client.get("/api/health")
    assert r_h.status_code == 200
    assert r_h.json()["status"] == "ok"

    r_obs = client.get("/api/observatory")
    assert r_obs.status_code == 200
    d = r_obs.json()
    assert d["macro"]["active_cryptocurrencies"] > 1000
    assert len(d["dex_shares"]) >= 2
    assert len(d["top_movers"]) >= 5
    assert len(d["media"]["x_thread"]) == 5
    assert all(t["char_count"] <= 280 for t in d["media"]["x_thread"])

    # Verify live 1200x630 daily SVG infographic parses as valid XML
    r_svg = client.get("/api/card/daily.svg")
    assert r_svg.status_code == 200
    assert "image/svg+xml" in r_svg.headers["content-type"]
    root_svg = ET.fromstring(r_svg.text)
    assert root_svg.attrib.get("width") == "1200"

    # Verify pool spotlight SVG card
    first_pool = d["top_movers"][0]["pool_address"]
    r_psvg = client.get(f"/api/card/pool/{first_pool}.svg")
    assert r_psvg.status_code == 200
    ET.fromstring(r_psvg.text)

    # Verify live RSS 2.0 media feed parses cleanly
    r_rss = client.get("/feed.xml")
    assert r_rss.status_code == 200
    rss_root = ET.fromstring(r_rss.text)
    assert rss_root.tag == "rss"
    assert len(rss_root.findall("./channel/item")) >= 5

    # Verify newsletter export
    r_nl = client.get("/api/export/newsletter.md")
    assert r_nl.status_code == 200
    assert "Solana Long-Tail Pulse" in r_nl.text
