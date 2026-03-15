"""
    Pydantic models for Google News scraper.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class Article(BaseModel):
    title: Optional[str] = None
    url: Optional[str] = None

    # Optional metadata (available when scraping via RSS; may be null for HTML parsing).
    google_news_url: Optional[str] = None
    source: Optional[str] = None
    source_url: Optional[str] = None
    published_at: Optional[datetime] = None
