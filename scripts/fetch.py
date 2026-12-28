"""
Stage 1: collect candidate stories from the allowlisted feeds.

No web search, no crawling. Only sources.yml. Output is a JSON file of
deduplicated, date-windowed, theme-tagged candidates for the synthesis stage.
"""

import hashlib
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

import yaml

from feeds import fetch_feed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WINDOW_DAYS = int(os.environ.get("WINDOW_DAYS", "7"))
MAX_PER_SOURCE = int(os.environ.get("MAX_PER_SOURCE", "12"))


def load_config():
    with open(os.path.join(ROOT, "sources.yml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


def clean(text):
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def entry_date(entry):
    for key in ("published_parsed", "updated_parsed"):
        parsed = entry.get(key)
        if parsed:
            return datetime(*parsed[:6], tzinfo=timezone.utc)
    return None


def mentions(text, term):
    """Whole-word match, allowing a plural. Stops "fund" matching "fundamental"."""
    return re.search(rf"(?<!\w){re.escape(term)}s?(?!\w)", text, re.IGNORECASE) is not None


def score_themes(text, themes):
    """Return the themes this item touches, by signal-term match."""
    hits = {}
    for key, theme in themes.items():
        matched = [s for s in theme["signals"] if mentions(text, s)]
        if matched:
            hits[key] = matched
    return hits


def is_in_region(text, countries):
    return [c for c in countries if mentions(text, c)]


def fingerprint(title):
    """Dedupe on normalised title, since wires get syndicated widely."""
    norm = re.sub(r"[^a-z0-9 ]", "", title.lower())
    norm = " ".join(sorted(norm.split()))
    return hashlib.sha1(norm.encode("utf-8")).hexdigest()[:16]


def resolve_publisher(link, source_name):
    """Google News links wrap the real publisher. Keep the attribution honest."""
    host = urlparse(link).netloc.replace("www.", "")
    return source_name if "news.google.com" in host else host


def main():
    config = load_config()
    themes = config["themes"]
    countries = config["countries"]
    cutoff = datetime.now(timezone.utc) - timedelta(days=WINDOW_DAYS)

    seen = set()
    candidates = []
    problems = []

    for source in config["sources"]:
        name, tier, feed_url = source["name"], source["tier"], source["feed"]
        topic_scoped = source.get("topic_scoped", False)
        parsed, error = fetch_feed(feed_url)

        if error:
            problems.append(f"{name}: {error}")
            continue

        kept = 0
        for entry in parsed.entries:
            if kept >= MAX_PER_SOURCE:
                break

            published = entry_date(entry)
            if published is None or published < cutoff:
                continue

            title = clean(entry.get("title", ""))
            summary = clean(entry.get("summary", ""))[:600]
            link = entry.get("link", "")
            if not title or not link:
                continue

            blob = f"{title} {summary}"
            theme_hits = score_themes(blob, themes)
            geo_hits = is_in_region(blob, countries)

            # Geography is always required. A theme signal is required too,
            # unless the feed query already pins the topic.
            if not geo_hits:
                continue
            if not theme_hits and not topic_scoped:
                continue

            fp = fingerprint(title)
            if fp in seen:
                continue
            seen.add(fp)

            candidates.append({
                "id": fp,
                "title": title,
                "summary": summary,
                "url": link,
                "source": name,
                "publisher": resolve_publisher(link, name),
                "tier": tier,
                "published": published.isoformat(),
                "themes": list(theme_hits.keys()) or ["unclassified"],
                "matched_signals": theme_hits,
                "countries": geo_hits,
            })
            kept += 1

    candidates.sort(key=lambda c: (c["tier"], c["published"]))

    out = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "window_days": WINDOW_DAYS,
        "candidate_count": len(candidates),
        "source_problems": problems,
        "candidates": candidates,
    }

    with open(os.path.join(ROOT, "candidates.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    print(f"Collected {len(candidates)} candidates from {len(config['sources'])} sources.")
    for p in problems:
        print(f"  WARNING  {p}", file=sys.stderr)

    if len(candidates) < 6:
        print(
            "Fewer than 6 candidates. Check for dead feeds before trusting this recap.",
            file=sys.stderr,
        )


if __name__ == "__main__":
    main()
