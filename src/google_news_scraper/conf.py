"""
    Config module for google_news_scraper.
"""

from urllib.parse import urlencode, urljoin
from typing import Optional

from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict


class GoogleNewsScraperSettings(BaseSettings):
    """Settings class for Google News Scraper"""

    model_config = SettingsConfigDict(env_prefix="GOOGLE_NEWS_SCRAPER_", extra="ignore")

    url: str = "https://news.google.com/"
    hl: str = "en-US"
    gl: str = "US"
    ceid: str = "US:en"

    def get_url_for_topic(self, topic_id: str) -> str:
        params = urlencode({"hl": self.hl, "gl": self.gl, "ceid": self.ceid})
        return urljoin(self.url, f"topics/{topic_id}?{params}")

    def get_rss_url_for_search(
        self,
        query: str,
        *,
        when: Optional[str] = None,
        hl: Optional[str] = None,
        gl: Optional[str] = None,
        ceid: Optional[str] = None,
    ) -> str:
        q = query if not when else f"{query} when:{when}"
        params = urlencode(
            {
                "q": q,
                "hl": hl or self.hl,
                "gl": gl or self.gl,
                "ceid": ceid or self.ceid,
            }
        )
        return urljoin(self.url, f"rss/search?{params}")


google_news_scraper_settings = GoogleNewsScraperSettings()
