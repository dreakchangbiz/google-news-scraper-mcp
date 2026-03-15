"""
Module for parsing Google News RSS feeds.
"""

from __future__ import annotations

from email.utils import parsedate_to_datetime
from xml.etree import ElementTree as ET

from google_news_scraper.models import Article


class GoogleNewsRSSParser:
    """Parses Google News RSS XML into Article objects."""

    def parse(self, xml: str) -> list[Article]:
        root = ET.fromstring(xml)

        channel = root.find("channel")
        if channel is None:
            return []

        articles: list[Article] = []
        for item in channel.findall("item"):
            title = item.findtext("title")
            link = item.findtext("link")

            pub_date_raw = item.findtext("pubDate")
            published_at = None
            if pub_date_raw:
                try:
                    published_at = parsedate_to_datetime(pub_date_raw)
                except Exception:
                    published_at = None

            source_el = item.find("source")
            source = source_el.text if source_el is not None else None
            source_url = source_el.get("url") if source_el is not None else None

            articles.append(
                Article(
                    title=title,
                    url=link,
                    google_news_url=link,
                    source=source,
                    source_url=source_url,
                    published_at=published_at,
                )
            )

        return articles

