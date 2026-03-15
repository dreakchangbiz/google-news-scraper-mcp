"""
    Main module for scraping and storing Google News data.
"""

from __future__ import annotations

import logging
import sys

from datetime import datetime, timedelta, timezone
from typing import List, Optional

import httpx
import pandas as pd

from google_news_scraper.conf import google_news_scraper_settings
from google_news_scraper.cookies import GoogleNewsCookieRetriever
from google_news_scraper.exception import BaseException
from google_news_scraper.models import Article
from google_news_scraper.parser import GoogleNewsHTMLParser
from google_news_scraper.rss_parser import GoogleNewsRSSParser


DEFAULT_OUTPUT_FILE = "articles.csv"


class GoogleNewsConnectionError(BaseException):
    message = "Unable to access Google News for getting HTML content."


class GoogleNewsGetHTMLError(BaseException):
    message = "Unable to get HTML content from Google News."


class GoogleNewsScraper:
    """Class for scraping Google News data"""

    def __init__(
        self,
        output_file: Optional[str] = None,
        logger: Optional[logging.Logger] = None,
    ) -> None:
        self._cookie_retriever = GoogleNewsCookieRetriever()
        self._output_file = output_file if output_file else DEFAULT_OUTPUT_FILE
        self._headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8",
            "Connection": "keep-alive",
        }
        self._logger = logger if logger else logging.getLogger(__name__)
        self._parser = GoogleNewsHTMLParser()
        self._rss_parser = GoogleNewsRSSParser()

    def _save_to_csv(self, articles: List[Article]) -> None:
        """Saves given list of articles to a CSV file."""
        self._logger.info(f"Writing {len(articles)} articles to {self._output_file}..")
        article_objects = [article.model_dump() for article in articles]
        df = pd.DataFrame(article_objects)
        df.to_csv(self._output_file, index=False)

    def _get_articles(self, topic_id: str) -> List[Article]:
        """
        Scrapes data from a Google News topic and returns parsed articles.

        Args:
            topic_id (str): The ID of a Google News topic to scrape.
        Raises:
            GoogleNewsConnectionError: Unable to establish connection with Google News.
            GoogleNewsGetHTMLError: Unable to retrieve HTML content due to bad status code.
        """
        self._logger.info(f"Scraping topic {topic_id}..")
        cookies = self._cookie_retriever.get_consent_cookies()
        if not cookies:
            self._logger.warning("Got empty consent cookies. Scraping might fail.")

        try:
            response = httpx.get(
                google_news_scraper_settings.get_url_for_topic(topic_id),
                headers=self._headers,
                cookies=cookies,
            )
            response.raise_for_status()
        except httpx.RequestError as e:
            raise GoogleNewsConnectionError from e
        except httpx.HTTPStatusError as e:
            raise GoogleNewsGetHTMLError from e

        html_content = response.text
        return self._parser.parse(html_content)

    def scrape(self, topic_id: str) -> None:
        """
        Scrapes data from a Google News topic and stores it to a CSV file.

        Args:
            topic_id (str): The ID of a Google News topic to scrape.
        Raises:
            GoogleNewsConnectionError: Unable to establish connection with Google News.
            GoogleNewsGetHTMLError: Unable to retrieve HTML content due to bad status code.
        """
        articles = self._get_articles(topic_id)
        self._save_to_csv(articles)

    def scrape_to_stdout_csv(self, topic_id: str) -> None:
        """Scrapes and prints articles as CSV to stdout."""
        articles = self._get_articles(topic_id)
        df = pd.DataFrame([article.model_dump() for article in articles])
        df.to_csv(sys.stdout, index=False)

    def scrape_to_articles(self, topic_id: str) -> List[Article]:
        """Scrapes and returns articles without writing output."""
        return self._get_articles(topic_id)

    def search(
        self,
        query: str,
        *,
        when: Optional[str] = None,
        since_hours: Optional[int] = None,
        resolve_final_url: bool = False,
        limit: Optional[int] = 50,
        hl: Optional[str] = None,
        gl: Optional[str] = None,
        ceid: Optional[str] = None,
    ) -> List[Article]:
        """
        Scrape Google News by search query using RSS (recommended for automation).

        Notes:
        - `when` is appended as `when:<value>` to the query (e.g. `1d`, `7d`).
        - `since_hours` filters by RSS `pubDate` after parsing.
        """
        self._logger.info(f"Scraping query {query!r} (RSS)..")

        try:
            response = httpx.get(
                google_news_scraper_settings.get_rss_url_for_search(
                    query, when=when, hl=hl, gl=gl, ceid=ceid
                ),
                headers={"User-Agent": self._headers["User-Agent"]},
            )
            response.raise_for_status()
        except httpx.RequestError as e:
            raise GoogleNewsConnectionError from e
        except httpx.HTTPStatusError as e:
            raise GoogleNewsGetHTMLError from e

        articles = self._rss_parser.parse(response.text)

        if since_hours is not None:
            threshold = datetime.now(timezone.utc) - timedelta(hours=since_hours)
            articles = [
                article
                for article in articles
                if article.published_at is None or article.published_at >= threshold
            ]

        if limit is not None:
            articles = articles[:limit]

        if resolve_final_url:
            self._resolve_final_urls(articles)

        return articles

    def _resolve_final_urls(self, articles: List[Article]) -> None:
        """Resolve Google News RSS redirect URLs to final publisher URLs (best-effort)."""
        self._logger.info("Resolving final publisher URLs..")
        with httpx.Client(
            headers={"User-Agent": self._headers["User-Agent"]},
            follow_redirects=True,
        ) as client:
            for article in articles:
                if not article.google_news_url:
                    continue
                try:
                    resp = client.get(article.google_news_url, timeout=20.0)
                    article.url = str(resp.url)
                except Exception:
                    continue
