import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import feedparser

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import fetch
import synthesise


def rss(items):
    body = "".join(
        f"<item><title>{t}</title><link>https://example.com/{i}</link>"
        f"<pubDate>{d.strftime('%a, %d %b %Y %H:%M:%S GMT')}</pubDate></item>"
        for i, (t, d) in enumerate(items)
    )
    return feedparser.parse(f'<rss version="2.0"><channel>{body}</channel></rss>')


def test_whole_word_matching():
    assert fetch.mentions("New venture fund for Brazil", "fund")
    assert fetch.mentions("Brazil tariffs rise", "tariff")
    assert not fetch.mentions("A fundamental shift", "fund")


def test_collects_only_recent_relevant_unique_stories(tmp_path, monkeypatch):
    now = datetime.now(timezone.utc)
    feed = rss([
        ("Brazil raises tariff on steel", now - timedelta(days=1)),
        ("Brazil raises tariff on steel", now - timedelta(days=1)),
        ("Brazil raises tariff on copper", now - timedelta(days=30)),
        ("France raises tariff on steel", now - timedelta(days=1)),
    ])
    config = {
        "sources": [{"name": "Test", "tier": 1, "feed": "x"}],
        "themes": {"trade": {"label": "Trade", "signals": ["tariff"]}},
        "countries": ["Brazil"],
    }
    monkeypatch.setattr(fetch, "ROOT", str(tmp_path))
    monkeypatch.setattr(fetch, "load_config", lambda: config)
    monkeypatch.setattr(fetch, "fetch_feed", lambda url: (feed, None))
    fetch.main()
    found = json.loads((tmp_path / "candidates.json").read_text())["candidates"]
    assert [c["title"] for c in found] == ["Brazil raises tariff on steel"]


def test_reading_list_without_api_key():
    text = synthesise.plain_digest([{
        "title": "Chile [exclusive]", "url": "https://example.com", "source": "Test",
        "published": "2026-12-20T00:00:00+00:00", "themes": ["trade"],
    }])
    assert "## Trade and market access" in text
    assert "[Chile (exclusive)](https://example.com)" in text
