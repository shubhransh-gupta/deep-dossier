"""
Search module providing search capabilities via DuckDuckGo and custom search backends.
"""

import time
import logging
import urllib.parse
from typing import List, Dict, Optional
from dataclasses import dataclass
import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str
    source: str = "duckduckgo"


class SearchEngine:
    """Multi-backend search engine supporting DuckDuckGo and fallback methods."""

    def __init__(self, timeout: int = 15):
        self.timeout = timeout

    def search(self, query: str, max_results: int = 5) -> List[SearchResult]:
        """Perform search with retries and fallback."""
        results: List[SearchResult] = []
        try:
            results = self._search_duckduckgo(query, max_results)
            if results:
                return results
        except Exception as e:
            logger.warning(f"DuckDuckGo search failed for '{query}': {e}")

        # Fallback search if DDG failed or returned empty
        try:
            results = self._search_html_fallback(query, max_results)
        except Exception as e:
            logger.error(f"Fallback search also failed for '{query}': {e}")

        return results

    def _search_duckduckgo(self, query: str, max_results: int) -> List[SearchResult]:
        """Search using duckduckgo_search library."""
        try:
            from duckduckgo_search import DDGS
            with DDGS(timeout=self.timeout) as ddgs:
                raw_results = list(ddgs.text(query, max_results=max_results))
                results = []
                for r in raw_results:
                    title = r.get("title", "").strip()
                    url = r.get("href", "").strip()
                    body = r.get("body", "").strip()
                    if url and (title or body):
                        results.append(SearchResult(title=title, url=url, snippet=body, source="duckduckgo"))
                return results
        except Exception as e:
            logger.debug(f"DDGS error for query '{query}': {e}")
            raise

    def _search_html_fallback(self, query: str, max_results: int) -> List[SearchResult]:
        """Direct lightweight HTTP fallback for DuckDuckGo HTML endpoint."""
        url = "https://html.duckduckgo.com/html/"
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }
        resp = requests.post(
            url,
            data={"q": query},
            headers=headers,
            timeout=self.timeout
        )
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "html.parser")
        results = []
        for result in soup.find_all("div", class_="result", limit=max_results * 2):
            title_tag = result.find("a", class_="result__a")
            snippet_tag = result.find("a", class_="result__snippet")
            if title_tag:
                raw_link = title_tag.get("href", "")
                clean_url = raw_link
                # Unpack DuckDuckGo redirect uddg parameter if present
                if "uddg=" in raw_link:
                    parsed_qs = urllib.parse.parse_qs(urllib.parse.urlparse(raw_link).query)
                    if "uddg" in parsed_qs:
                        clean_url = urllib.parse.unquote(parsed_qs["uddg"][0])

                if clean_url.startswith("//"):
                    clean_url = "https:" + clean_url

                title = title_tag.get_text(strip=True)
                snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""
                if clean_url.startswith("http") and not any(r.url == clean_url for r in results):
                    results.append(SearchResult(title=title, url=clean_url, snippet=snippet, source="ddg-html"))
                    if len(results) >= max_results:
                        break

        return results
