"""
CLI entrypoint for google_news_scraper.
"""

from __future__ import annotations

import json
import logging
import sys

from typing import Any, Optional

import click
import pandas as pd

from google_news_scraper.scraper import GoogleNewsScraper


logging.basicConfig(level=logging.INFO)


def _write_csv(articles: list[dict[str, Any]], output_path: str) -> None:
    df = pd.DataFrame(articles)
    if output_path == "-":
        df.to_csv(sys.stdout, index=False)
        return
    df.to_csv(output_path, index=False)


def _write_json(payload: dict[str, Any], output_path: str) -> None:
    out = json.dumps(payload, ensure_ascii=False)
    if output_path == "-":
        sys.stdout.write(out + "\n")
        return
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(out + "\n")


def _write_jsonl(items: list[dict[str, Any]], output_path: str) -> None:
    if output_path == "-":
        for item in items:
            sys.stdout.write(json.dumps(item, ensure_ascii=False) + "\n")
        return
    with open(output_path, "w", encoding="utf-8") as f:
        for item in items:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")


@click.command()
@click.option("--topic", default=None, help="Google News topic ID (from /topics/<id>).")
@click.option("--query", default=None, help="Google News search query (RSS).")
@click.option(
    "--when",
    default=None,
    help="Optional time filter passed as `when:<value>` (e.g. 1d, 7d).",
)
@click.option(
    "--since-hours",
    type=int,
    default=None,
    help="Filter by `pubDate` within the last N hours (applied after RSS parsing).",
)
@click.option(
    "--limit",
    type=int,
    default=50,
    show_default=True,
    help="Max number of articles to return.",
)
@click.option(
    "--resolve-final-url/--no-resolve-final-url",
    default=False,
    show_default=True,
    help="Resolve Google News RSS URLs to final publisher URLs (slower; best-effort).",
)
@click.option(
    "--hl",
    default=None,
    help="Locale language (e.g. zh-TW). Defaults to env/config.",
)
@click.option(
    "--gl",
    default=None,
    help="Locale country (e.g. TW). Defaults to env/config.",
)
@click.option(
    "--ceid",
    default=None,
    help="Locale CEID (e.g. TW:zh-Hant). Defaults to env/config.",
)
@click.option(
    "--format",
    "output_format",
    type=click.Choice(["csv", "json", "jsonl"], case_sensitive=False),
    default="csv",
    show_default=True,
    help="Output format.",
)
@click.option(
    "--output",
    "output_path",
    default=None,
    help="Output path. Use '-' for stdout. Defaults: csv->articles.csv, json/jsonl->stdout.",
)
def main(
    topic: Optional[str],
    query: Optional[str],
    when: Optional[str],
    since_hours: Optional[int],
    limit: int,
    resolve_final_url: bool,
    hl: Optional[str],
    gl: Optional[str],
    ceid: Optional[str],
    output_format: str,
    output_path: Optional[str],
) -> None:
    if bool(topic) == bool(query):
        raise click.ClickException("Provide exactly one of --topic or --query.")

    output_format = output_format.lower()
    if output_path in (None, ""):
        output_path = "articles.csv" if output_format == "csv" else "-"

    scraper = GoogleNewsScraper(output_file=output_path if output_format == "csv" else None)

    if topic:
        if output_format == "csv" and output_path != "-":
            scraper.scrape(topic)
            return
        articles = scraper.scrape_to_articles(topic)
        items = [a.model_dump(mode="json") for a in articles]
        meta: dict[str, Any] = {
            "mode": "topic",
            "topic_id": topic,
            "article_count": len(items),
        }
    else:
        articles = scraper.search(
            query or "",
            when=when,
            since_hours=since_hours,
            resolve_final_url=resolve_final_url,
            limit=limit,
            hl=hl,
            gl=gl,
            ceid=ceid,
        )
        items = [a.model_dump(mode="json") for a in articles]
        meta = {
            "mode": "query",
            "query": query,
            "when": when,
            "since_hours": since_hours,
            "article_count": len(items),
        }

    if output_format == "csv":
        _write_csv(items, output_path)
        return

    if output_format == "json":
        _write_json({**meta, "articles": items}, output_path)
        return

    if output_format == "jsonl":
        _write_jsonl(items, output_path)
        return

    raise click.ClickException(f"Unsupported format: {output_format}")


if __name__ == "__main__":
    main()
