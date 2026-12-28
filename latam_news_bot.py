"""
Run the whole weekly brief on your own computer:

    python latam_news_bot.py

It collects stories from the sources in sources.yml, then writes a recap into
recaps/. With ANTHROPIC_API_KEY set you get a drafted article. Without it you
get a linked reading list.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

if __name__ == "__main__":
    for script in ("fetch.py", "synthesise.py"):
        result = subprocess.run([sys.executable, str(ROOT / "scripts" / script)])
        if result.returncode:
            sys.exit(result.returncode)
