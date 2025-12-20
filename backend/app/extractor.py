"""HTML fetching and article extraction utilities.

The `extract_article` function fetches HTML from a URL and extracts the
article's title, main content, and domain. It prefers newspaper3k but
falls back to a simple BeautifulSoup-based heuristic.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Dict

from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

try:  # newspaper3k is optional but recommended
    from newspaper import Article  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    Article = None  # type: ignore


logger = logging.getLogger(__name__)


class ExtractionError(RuntimeError):
    """Raised when HTML extraction fails."""


@dataclass
class ExtractedArticle:
    title: str
    content: str
    domain: str


def _domain_from_url(url: str) -> str:
    parsed = urlparse(url)
    return parsed.netloc.lower() or "unknown.local"


def _extract_with_newspaper(url: str, html: str | None = None) -> ExtractedArticle:
    if Article is None:
        raise ExtractionError("newspaper3k is not available")

    article = Article(url=url)
    if html is not None:
        article.download(input_html=html)
    else:
        article.download()
    article.parse()

    return ExtractedArticle(
        title=article.title or "",
        content=article.text or "",
        domain=_domain_from_url(url),
    )


def _extract_with_bs4(url: str, html: str) -> ExtractedArticle:
    soup = BeautifulSoup(html, "html.parser")

    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else ""

    # Very simple heuristic: concatenate all paragraph text.
    paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all("p")]
    content = "\n".join(paragraphs)

    return ExtractedArticle(title=title, content=content, domain=_domain_from_url(url))


def extract_article(url: str) -> Dict[str, str]:
    """Fetch and extract an article from a URL.

    The returned dictionary conforms to the contract expected by
    /fetch-url and /analyze:

    {"title": ..., "content": ..., "domain": ...}
    """

    try:
        resp = requests.get(url, timeout=10)
    except Exception as exc:  # pragma: no cover - network failure path
        raise ExtractionError(f"Failed to fetch URL: {exc}") from exc

    if resp.status_code >= 400:
        raise ExtractionError(f"Failed to fetch URL: HTTP {resp.status_code}")

    html = resp.text

    # Try newspaper3k first
    try:
        extracted = _extract_with_newspaper(url, html=html)
    except Exception:
        logger.info("Falling back to BeautifulSoup extractor", exc_info=True)
        extracted = _extract_with_bs4(url, html)

    return {"title": extracted.title, "content": extracted.content, "domain": extracted.domain}
