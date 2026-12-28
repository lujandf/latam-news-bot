"""
Run this before the first live run and after editing sources.yml.

Feeds break silently. A dead feed does not raise an error, it just contributes
nothing, and the recap gets thinner without telling you. This makes it visible.

It also flags stale feeds. A feed that parses fine but whose newest item is two
years old is worse than a dead one, because nothing warns you.
"""

import os
import sys

import yaml

from feeds import fetch_feed, newest_entry_age_days

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STALE_AFTER_DAYS = 30

with open(os.path.join(ROOT, "sources.yml"), encoding="utf-8") as f:
    config = yaml.safe_load(f)

live, stale, dead = [], [], []

for source in config["sources"]:
    name = source["name"]
    parsed, error = fetch_feed(source["feed"])

    if error:
        dead.append((name, error))
        print(f"  DEAD   {name}  ({error})")
        continue

    age = newest_entry_age_days(parsed)
    count = len(parsed.entries)

    if age is None:
        live.append(name)
        print(f"  OK     {name}  ({count} entries, no dates)")
    elif age > STALE_AFTER_DAYS:
        stale.append((name, age))
        print(f"  STALE  {name}  ({count} entries, newest is {age} days old)")
    else:
        live.append(name)
        print(f"  OK     {name}  ({count} entries, newest {age}d old)")

print(f"\n{len(live)} live, {len(stale)} stale, {len(dead)} dead.")

if stale:
    print("\nStale. These parse but publish nothing current. Consider removing:")
    for name, age in stale:
        print(f"  - {name}: newest item {age} days old")

if dead:
    print("\nDead. Fix or remove before relying on the agent:")
    for name, reason in dead:
        print(f"  - {name}: {reason}")
    sys.exit(1)
