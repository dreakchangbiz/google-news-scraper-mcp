"""
    Module for base exception class.
"""

from typing import Optional


class ScraperException(Exception):
    """Base exception class for scraper errors."""

    message: str = ""

    def __init__(self, message: Optional[str] = None) -> None:
        super().__init__(message or self.message)


# Backwards-compatible alias (avoid confusion with Python's built-in BaseException).
BaseException = ScraperException
