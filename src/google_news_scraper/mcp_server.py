"""
MCP server for Google News Scraper.

Exposes tools that can be called by MCP-compatible clients (e.g., OpenClaw).
"""

from __future__ import annotations

import argparse
import asyncio
from typing import Optional

from mcp.server.fastmcp import Context, FastMCP

from google_news_scraper.conf import google_news_scraper_settings
from google_news_scraper.exception import ScraperException
from google_news_scraper.scraper import (
    GoogleNewsConnectionError,
    GoogleNewsGetHTMLError,
    GoogleNewsScraper,
)


mcp = FastMCP(
    "google-news-scraper",
    instructions=(
        "Scrape Google News topic pages or RSS search results and return article data."
    ),
    json_response=True,
)


@mcp.tool()
def google_news_topic_url(topic_id: str) -> str:
    """Build the Google News URL for a given `topic_id`."""
    return google_news_scraper_settings.get_url_for_topic(topic_id)


@mcp.tool()
async def google_news_scrape_topic(
    topic_id: str,
    limit: int = 50,
    resolve_final_url: bool = True,
    ctx: Context = None,  # injected by MCP runtime; not exposed to clients
) -> dict:
    """
    Scrape a Google News topic page.

    Args:
        topic_id: Google News topic id (string after `/topics/`).
        limit: Max number of articles to return (default: 50). Use 0 for no limit.
    """
    if not topic_id:
        raise ValueError("topic_id is required")
    if limit < 0:
        raise ValueError("limit must be >= 0")

    # `ctx` is injected by the MCP runtime. Keep null-checks to allow calling
    # the function directly in Python without MCP plumbing.
    if ctx is not None:
        await ctx.report_progress(progress=0, total=3, message="Starting scrape")

    scraper = GoogleNewsScraper()

    try:
        articles = await asyncio.to_thread(scraper.scrape_to_articles, topic_id)
    except (GoogleNewsConnectionError, GoogleNewsGetHTMLError, ScraperException) as e:
        raise RuntimeError(str(e)) from e

    if ctx is not None:
        await ctx.report_progress(progress=2, total=3, message="Parsed articles")

    total_articles = len(articles)
    if limit:
        articles = articles[:limit]

    if resolve_final_url:
        await asyncio.to_thread(scraper._resolve_final_urls, articles)

    result = {
        "topic_id": topic_id,
        "topic_url": google_news_scraper_settings.get_url_for_topic(topic_id),
        "total_articles": total_articles,
        "returned_articles": len(articles),
        "articles": [article.model_dump(mode="json") for article in articles],
    }

    if ctx is not None:
        await ctx.report_progress(progress=3, total=3, message="Done")

    return result


@mcp.tool()
async def google_news_search(
    query: str,
    since_hours: int = 24,
    when: Optional[str] = None,
    limit: int = 50,
    resolve_final_url: bool = True,
    hl: Optional[str] = None,
    gl: Optional[str] = None,
    ceid: Optional[str] = None,
    ctx: Context = None,  # injected by MCP runtime; not exposed to clients
) -> dict:
    """
    Search Google News via RSS.

    Args:
        query: Search keywords (e.g. 長照).
        since_hours: Filter by `pubDate` within the last N hours (default: 24).
        when: Optional server-side window (appends `when:<value>` to query), e.g. 1d.
        limit: Max number of articles to return (default: 50). Use 0 for no limit.
        resolve_final_url: Best-effort resolve to publisher URL (slower).
        hl/gl/ceid: Optional locale overrides (e.g. zh-TW / TW / TW:zh-Hant).
    """
    if not query:
        raise ValueError("query is required")
    if since_hours < 0:
        raise ValueError("since_hours must be >= 0")
    if limit < 0:
        raise ValueError("limit must be >= 0")

    if ctx is not None:
        await ctx.report_progress(progress=0, total=3, message="Starting RSS search")

    scraper = GoogleNewsScraper()
    try:
        articles = await asyncio.to_thread(
            scraper.search,
            query,
            when=when,
            since_hours=since_hours if since_hours else None,
            resolve_final_url=resolve_final_url,
            limit=None if limit == 0 else limit,
            hl=hl,
            gl=gl,
            ceid=ceid,
        )
    except (GoogleNewsConnectionError, GoogleNewsGetHTMLError, ScraperException) as e:
        raise RuntimeError(str(e)) from e

    if ctx is not None:
        await ctx.report_progress(progress=2, total=3, message="Parsed articles")

    result = {
        "query": query,
        "rss_url": google_news_scraper_settings.get_rss_url_for_search(
            query, when=when, hl=hl, gl=gl, ceid=ceid
        ),
        "since_hours": since_hours,
        "when": when,
        "returned_articles": len(articles),
        "articles": [article.model_dump(mode="json") for article in articles],
    }

    if ctx is not None:
        await ctx.report_progress(progress=3, total=3, message="Done")

    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the google-news-scraper MCP server")
    parser.add_argument(
        "--transport",
        default="stdio",
        choices=["stdio", "streamable-http"],
        help="MCP transport (default: stdio).",
    )
    args = parser.parse_args()
    mcp.run(transport=args.transport)


if __name__ == "__main__":
    main()
