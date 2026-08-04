import os
import sys
import smtplib
import time
from datetime import datetime, timedelta, timezone
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from collections import defaultdict

import feedparser
import schedule
from dotenv import load_dotenv

load_dotenv()


class LatamNewsBot:
    def __init__(self, lookback_days=7):
        self.lookback_days = lookback_days

        self.sources = {
            'bbc_latam': 'https://feeds.bbc.co.uk/mundo/index.xml',
            'reuters': 'https://feeds.reuters.com/reuters/businessNews',
            'apnews': 'https://apnews.com/hub/latin-america/feed',
            'economist': 'https://www.economist.com/feed.rss',
            'ft': 'https://feeds.ft.com/ft/news',
            'bloomberg': 'https://feeds.bloomberg.com/markets/news.rss',
        }

        self.keywords = {
            'trade': ['trade', 'tariff', 'commerce', 'export', 'import', 'nafta', 'mercosur', 'customs', 'bilateral'],
            'ai': ['artificial intelligence', 'ai', 'machine learning', 'neural', 'automation', 'tech', 'software', 'chatgpt', 'algorithm'],
            'investment': ['investment', 'fund', 'venture capital', 'startup', 'ipo', 'fintech', 'banking', 'capital', 'acquisition', 'merger'],
            'creative': ['creative', 'film', 'music', 'art', 'media', 'entertainment', 'streaming', 'production', 'gaming', 'design', 'cultural', 'content'],
        }

        self.articles = []

    def fetch_articles(self):
        """Fetch articles from all news sources"""
        print(f"[{datetime.now()}] Fetching articles from {len(self.sources)} sources...")
        cutoff = datetime.now(timezone.utc) - timedelta(days=self.lookback_days)

        for source_name, feed_url in self.sources.items():
            try:
                feed = feedparser.parse(feed_url)
                if feed.bozo and not feed.entries:
                    print(f"Error fetching from {source_name}: {feed.bozo_exception}")
                    continue

                for entry in feed.entries[:20]:
                    article = {
                        'source': source_name,
                        'title': entry.get('title', ''),
                        'link': entry.get('link', ''),
                        'published': entry.get('published', ''),
                        'summary': entry.get('summary', ''),
                    }

                    if not self._within_lookback(entry, cutoff):
                        continue

                    if self.is_latam_related(article):
                        self.articles.append(article)
            except Exception as e:
                print(f"Error fetching from {source_name}: {e}")

        print(f"Found {len(self.articles)} relevant articles.")

    def _within_lookback(self, entry, cutoff):
        """Keep articles with an unparseable date rather than silently dropping them"""
        parsed = entry.get('published_parsed') or entry.get('updated_parsed')
        if not parsed:
            return True
        published = datetime(*parsed[:6], tzinfo=timezone.utc)
        return published >= cutoff

    def is_latam_related(self, article):
        """Check if article is related to Latin America"""
        latam_countries = [
            'argentina', 'brazil', 'chile', 'colombia', 'mexico', 'peru', 'venezuela',
            'ecuador', 'bolivia', 'paraguay', 'uruguay', 'costa rica', 'panama',
            'guatemala', 'honduras', 'el salvador', 'nicaragua', 'dominican republic',
            'cuba', 'haiti', 'jamaica', 'latam', 'latin america',
        ]

        content = (article['title'] + ' ' + article['summary']).lower()
        return any(country in content for country in latam_countries)

    def categorize_articles(self):
        """Categorize articles by topic"""
        categorized = defaultdict(list)
        categorized['all'] = self.articles

        for article in self.articles:
            content = (article['title'] + ' ' + article['summary']).lower()

            for category, keywords in self.keywords.items():
                if any(keyword in content for keyword in keywords):
                    categorized[category].append(article)

        return categorized

    def generate_summary(self, categorized_articles):
        """Generate a weekly summary report"""
        summary = (
            "======================================================================\n"
            f"  LATIN AMERICA WEEKLY NEWS RECAP - {datetime.now().strftime('%B %d, %Y')}\n"
            "======================================================================\n"
        )

        for category in ['trade', 'ai', 'investment', 'creative']:
            articles = categorized_articles.get(category, [])

            summary += f"\n{'='*70}\n"
            summary += f"{category.upper()}\n"
            summary += f"{'='*70}\n"
            summary += f"Total articles: {len(articles)}\n\n"

            for i, article in enumerate(articles[:3], 1):
                summary += f"{i}. {article['title']}\n"
                summary += f"   Source: {article['source']} | {article['published']}\n"
                summary += f"   Read more: {article['link']}\n"
                summary += f"   Summary: {article['summary'][:150]}...\n\n"

        summary += f"\n{'='*70}\n"
        summary += "KEY STATISTICS\n"
        summary += f"{'='*70}\n"
        summary += f"Total articles analyzed: {len(categorized_articles.get('all', []))}\n"
        summary += f"Data collection period: Last {self.lookback_days} days\n"
        summary += f"Report generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"

        return summary

    def save_summary(self, summary):
        """Save summary to file"""
        filename = f"latam_recap_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(summary)
        print(f"Summary saved to {filename}")
        return filename

    def send_email(self, summary, recipient_email):
        """Email the summary via SMTP using SENDER_EMAIL/SENDER_PASSWORD from the environment"""
        sender_email = os.environ.get('SENDER_EMAIL')
        sender_password = os.environ.get('SENDER_PASSWORD')

        if not sender_email or not sender_password:
            print("SENDER_EMAIL/SENDER_PASSWORD not configured; skipping email delivery.")
            return False

        message = MIMEMultipart()
        message['From'] = sender_email
        message['To'] = recipient_email
        message['Subject'] = f"Latin America Weekly News Recap - {datetime.now().strftime('%B %d, %Y')}"
        message.attach(MIMEText(summary, 'plain'))

        try:
            with smtplib.SMTP('smtp.gmail.com', 587) as server:
                server.starttls()
                server.login(sender_email, sender_password)
                server.sendmail(sender_email, recipient_email, message.as_string())
            print(f"Summary emailed to {recipient_email}")
            return True
        except Exception as e:
            print(f"Error sending email: {e}")
            return False

    def run_weekly(self, recipient_email=None):
        """Run the bot and generate weekly recap"""
        print(f"\n{'='*70}")
        print(f"STARTING WEEKLY NEWS RECAP - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*70}\n")

        self.articles = []
        self.fetch_articles()
        categorized = self.categorize_articles()
        summary = self.generate_summary(categorized)

        print(summary)
        filename = self.save_summary(summary)

        recipient_email = recipient_email or os.environ.get('RECIPIENT_EMAIL')
        if recipient_email:
            self.send_email(summary, recipient_email)

        return filename


def run_scheduler():
    """Run continuously, firing run_weekly() at SCHEDULE_DAY/SCHEDULE_TIME each week"""
    schedule_day = os.environ.get('SCHEDULE_DAY', 'monday').lower()
    schedule_time = os.environ.get('SCHEDULE_TIME', '09:00')

    bot = LatamNewsBot()
    day_method = getattr(schedule.every(), schedule_day, None)
    if day_method is None:
        print(f"Invalid SCHEDULE_DAY '{schedule_day}', defaulting to monday")
        day_method = schedule.every().monday
    day_method.at(schedule_time).do(bot.run_weekly)

    print(f"Scheduler started. Will run every {schedule_day} at {schedule_time}.")
    while True:
        schedule.run_pending()
        time.sleep(60)


if __name__ == "__main__":
    if '--schedule' in sys.argv:
        run_scheduler()
    else:
        bot = LatamNewsBot()
        bot.run_weekly()
