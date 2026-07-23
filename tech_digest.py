#!/usr/bin/env python3
"""
Daily Tech News Digest
Pulls latest stories from major tech RSS feeds and emails a digest.

Setup:
    pip install feedparser python-dateutil

Usage:
    python tech_digest.py            # send today's digest now
    (schedule with cron / Task Scheduler for a daily run - see bottom of file)
"""

import os
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime, timedelta, timezone

import feedparser
from dateutil import parser as dateparser

# --------------------------------------------------------------------------
# CONFIG - edit these values
# --------------------------------------------------------------------------

# Email settings
# These are read from environment variables so credentials never get
# committed to the repo. Set them locally in your shell, or as GitHub
# Actions repository secrets (see the workflow file / README notes).
SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "")          # sender account
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")  # use an app password, not your real password
EMAIL_FROM = SMTP_USER
EMAIL_TO = os.environ.get("EMAIL_TO", "").split(",") if os.environ.get("EMAIL_TO") else []

# How far back to look for "new" news (in hours).
# Set to 12 since this now runs twice a day (7am/7pm) - each run only
# needs to cover the gap since the last one, so mornings and evenings
# don't repeat the same stories.
LOOKBACK_HOURS = 12

# Max articles to include per source
MAX_PER_SOURCE = 5

# RSS feeds - add or remove sources freely
FEEDS = {
    "TechCrunch": "https://techcrunch.com/feed/",
    "The Verge": "https://www.theverge.com/rss/index.xml",
    "Ars Technica": "https://feeds.arstechnica.com/arstechnica/index",
    "Wired": "https://www.wired.com/feed/rss",
    "Hacker News (Front Page)": "https://hnrss.org/frontpage",
    "Engadget": "https://www.engadget.com/rss.xml",
    "MIT Technology Review": "https://www.technologyreview.com/feed/",
    "ZDNet": "https://www.zdnet.com/news/rss.xml",
}

# --------------------------------------------------------------------------
# CORE LOGIC
# --------------------------------------------------------------------------


def parse_entry_date(entry):
    """Return a timezone-aware datetime for an RSS entry, or None if unknown."""
    date_str = entry.get("published") or entry.get("updated")
    if not date_str:
        return None
    try:
        dt = dateparser.parse(date_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, TypeError):
        return None


def fetch_recent_articles(feed_url, cutoff, max_items):
    """Fetch entries newer than `cutoff` from a single feed."""
    parsed = feedparser.parse(feed_url)
    recent = []

    for entry in parsed.entries:
        entry_date = parse_entry_date(entry)
        # If we can't determine the date, include it anyway rather than
        # silently dropping potentially relevant news.
        if entry_date is not None and entry_date < cutoff:
            continue

        recent.append(
            {
                "title": entry.get("title", "Untitled"),
                "link": entry.get("link", ""),
                "summary": clean_summary(entry.get("summary", "")),
                "published": entry_date,
            }
        )

        if len(recent) >= max_items:
            break

    return recent


def clean_summary(raw_html, max_chars=220):
    """Strip HTML tags and trim summary text down to a snippet."""
    import re

    text = re.sub("<[^<]+?>", "", raw_html or "")
    text = " ".join(text.split())
    if len(text) > max_chars:
        text = text[:max_chars].rsplit(" ", 1)[0] + "..."
    return text


def build_digest():
    """Fetch all feeds and return a dict of {source_name: [articles]}."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=LOOKBACK_HOURS)
    digest = {}

    for source_name, url in FEEDS.items():
        try:
            articles = fetch_recent_articles(url, cutoff, MAX_PER_SOURCE)
            if articles:
                digest[source_name] = articles
        except Exception as exc:
            print(f"[warn] failed to fetch {source_name}: {exc}")

    return digest


def render_html(digest):
    """Turn the digest dict into a simple HTML email body."""
    today = datetime.now().strftime("%A, %B %d, %Y")
    parts = [
        f"<h1 style='font-family:sans-serif;color:#222;'>Tech Digest — {today}</h1>"
    ]

    if not digest:
        parts.append(
            "<p style='font-family:sans-serif;'>No new articles found in the "
            "last lookback window. Feeds may be quiet or unreachable.</p>"
        )

    for source, articles in digest.items():
        parts.append(
            f"<h2 style='font-family:sans-serif;color:#0b5cab;"
            f"border-bottom:1px solid #ddd;padding-bottom:4px;'>{source}</h2>"
        )
        parts.append("<ul style='font-family:sans-serif;line-height:1.5;'>")
        for art in articles:
            parts.append(
                "<li style='margin-bottom:10px;'>"
                f"<a href='{art['link']}' style='color:#0b5cab;text-decoration:none;"
                f"font-weight:bold;'>{art['title']}</a><br>"
                f"<span style='color:#555;font-size:0.9em;'>{art['summary']}</span>"
                "</li>"
            )
        parts.append("</ul>")

    return "\n".join(parts)


def render_plaintext(digest):
    """Plaintext fallback version of the digest."""
    today = datetime.now().strftime("%A, %B %d, %Y")
    lines = [f"TECH DIGEST — {today}", "=" * 40, ""]

    if not digest:
        lines.append("No new articles found in the last lookback window.")

    for source, articles in digest.items():
        lines.append(f"\n{source}")
        lines.append("-" * len(source))
        for art in articles:
            lines.append(f"* {art['title']}")
            lines.append(f"  {art['link']}")
            if art["summary"]:
                lines.append(f"  {art['summary']}")
            lines.append("")

    return "\n".join(lines)


def send_email(html_body, text_body):
    """Send the digest via SMTP (defaults to Gmail's SMTP server)."""
    today = datetime.now().strftime("%Y-%m-%d")
    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"Tech Digest — {today}"
    msg["From"] = EMAIL_FROM
    msg["To"] = ", ".join(EMAIL_TO)

    msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    context = ssl.create_default_context()
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls(context=context)
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.sendmail(EMAIL_FROM, EMAIL_TO, msg.as_string())

    print(f"Digest sent to {', '.join(EMAIL_TO)}")


def validate_config():
    """Fail fast with a clear message if required env vars are missing."""
    missing = []
    if not SMTP_USER:
        missing.append("SMTP_USER")
    if not SMTP_PASSWORD:
        missing.append("SMTP_PASSWORD")
    if not EMAIL_TO:
        missing.append("EMAIL_TO")

    if missing:
        raise SystemExit(
            "Missing required environment variable(s): "
            + ", ".join(missing)
            + ". Set them as GitHub Actions secrets or in your local shell."
        )


def main():
    validate_config()

    print("Fetching latest tech news...")
    digest = build_digest()

    total_articles = sum(len(v) for v in digest.values())
    print(f"Found {total_articles} articles across {len(digest)} sources.")

    html_body = render_html(digest)
    text_body = render_plaintext(digest)

    send_email(html_body, text_body)


if __name__ == "__main__":
    main()
