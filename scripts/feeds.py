"""
Shared feed fetching.

Google News rate-limits aggressively and returns 503 with no body when it does.
feedparser reports that as a parse error, which looks identical to a dead feed.
Without a user-agent, retries and throttling, roughly half the allowlist appears
dead when it is fine. Every feed read goes through here.
"""

import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

import feedparser

USER_AGENT = "Mozilla/5.0 (compatible; LatamBrief/1.0; +https://github.com/lujandf/latam-news-bot)"
THROTTLE_SECONDS = 2.5
MAX_ATTEMPTS = 4


def fetch_feed(url, throttle=True):
    """
    Return (parsed_feed, error_string). error_string is None on success.

    Retries on 429 and 5xx with exponential backoff. Anything else fails fast,
    because retrying a 404 just wastes the workflow's time budget.
    """
    if throttle:
        time.sleep(THROTTLE_SECONDS)

    last_error = None

    for attempt in range(MAX_ATTEMPTS):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            raw = urllib.request.urlopen(request, timeout=30).read()
            parsed = feedparser.parse(raw)
            if parsed.entries:
                return parsed, None
            last_error = "parsed but returned no entries"
        except urllib.error.HTTPError as exc:
            last_error = f"HTTP {exc.code}"
            if exc.code not in (429, 500, 502, 503, 504):
                break
        except Exception as exc:  # network, timeout, malformed response
            last_error = str(exc)

        if attempt < MAX_ATTEMPTS - 1:
            time.sleep(2 ** attempt * 3)

    return feedparser.parse(""), last_error


def newest_entry_age_days(parsed):
    """Days since the most recent entry, or None if no dates are present."""
    newest = None
    for entry in parsed.entries:
        for key in ("published_parsed", "updated_parsed"):
            value = entry.get(key)
            if value:
                dt = datetime(*value[:6], tzinfo=timezone.utc)
                if newest is None or dt > newest:
                    newest = dt
                break
    if newest is None:
        return None
    return (datetime.now(timezone.utc) - newest).days
