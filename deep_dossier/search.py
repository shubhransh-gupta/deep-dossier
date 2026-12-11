"""
Search module providing search capabilities via DuckDuckGo, arXiv, and Semantic Scholar.
"""

import logging
import urllib.parse
import xml.etree.ElementTree as ET
from typing import List, Optional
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
    """Multi-backend search engine supporting DuckDuckGo, arXiv, and Semantic Scholar."""

    ARXIV_API_URL = "https://export.arxiv.org/api/query"
    SEMANTIC_SCHOLAR_API_URL = "https://api.semanticscholar.org/graph/v1/paper/search"

    def __init__(self, timeout: int = 15, source_mode: str = "all"):
        self.timeout = timeout
        self.source_mode = source_mode  # "web", "academic", or "all"

    def search(
        self,
        query: str,
        max_results: int = 5,
        source_mode: Optional[str] = None,
    ) -> List[SearchResult]:
        """Perform search across configured backends with deduplication and fallback."""
        mode = (source_mode or self.source_mode or "all").lower()
        results: List[SearchResult] = []
        seen_urls = set()

        def _add_unique(items: List[SearchResult]):
            for item in items:
                if item.url and item.url not in seen_urls:
                    seen_urls.add(item.url)
                    results.append(item)

        if mode in ("academic", "all"):
            acad_limit = max_results if mode == "academic" else max(1, max_results // 2)
            try:
                _add_unique(self._search_arxiv(query, max_results=acad_limit))
            except Exception as e:
                logger.debug(f"arXiv search failed for '{query}': {e}")

            try:
                _add_unique(self._search_semantic_scholar(query, max_results=acad_limit))
            except Exception as e:
                logger.debug(f"Semantic Scholar search failed for '{query}': {e}")

        if mode in ("web", "all"):
            web_results: List[SearchResult] = []
            try:
                web_results = self._search_duckduckgo(query, max_results)
            except Exception as e:
                logger.warning(f"DuckDuckGo search failed for '{query}': {e}")

            if not web_results:
                try:
                    web_results = self._search_html_fallback(query, max_results)
                except Exception as e:
                    logger.error(f"Fallback search also failed for '{query}': {e}")

            _add_unique(web_results)

        return results[: max_results * 2] if mode == "all" else results[:max_results]

    def _search_arxiv(self, query: str, max_results: int = 3) -> List[SearchResult]:
        """Query arXiv Atom API for peer-reviewed preprints and papers."""
        params = {
            "search_query": f"all:{query}",
            "start": 0,
            "max_results": max_results,
            "sortBy": "relevance",
            "sortOrder": "descending",
        }
        resp = requests.get(self.ARXIV_API_URL, params=params, timeout=self.timeout)
        resp.raise_for_status()

        root = ET.fromstring(resp.text)
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        results: List[SearchResult] = []

        for entry in root.findall("atom:entry", ns):
            title_el = entry.find("atom:title", ns)
            summary_el = entry.find("atom:summary", ns)
            id_el = entry.find("atom:id", ns)
            published_el = entry.find("atom:published", ns)

            title = " ".join((title_el.text or "").split()) if title_el is not None else ""
            summary = " ".join((summary_el.text or "").split()) if summary_el is not None else ""
            url = (id_el.text or "").strip() if id_el is not None else ""
            published = (published_el.text or "")[:10] if published_el is not None else ""

            if url and title:
                prefix = f"[arXiv {published}] " if published else "[arXiv] "
                results.append(
                    SearchResult(
                        title=title,
                        url=url,
                        snippet=f"{prefix}{summary[:450]}",
                        source="arxiv",
                    )
                )

        return results

    def _search_semantic_scholar(self, query: str, max_results: int = 3) -> List[SearchResult]:
        """Query Semantic Scholar Graph API for academic papers and citation counts."""
        params = {
            "query": query,
            "limit": max_results,
            "fields": "title,abstract,url,year,citationCount,openAccessPdf",
        }
        resp = requests.get(self.SEMANTIC_SCHOLAR_API_URL, params=params, timeout=self.timeout)
        resp.raise_for_status()

        data = resp.json()
        results: List[SearchResult] = []
        for paper in data.get("data", []):
            title = (paper.get("title") or "").strip()
            open_pdf = paper.get("openAccessPdf") or {}
            url = (open_pdf.get("url") or paper.get("url") or "").strip()
            abstract = (paper.get("abstract") or "").strip()
            year = paper.get("year")
            citations = paper.get("citationCount")

            meta_parts = []
            if year:
                meta_parts.append(str(year))
            if citations is not None:
                meta_parts.append(f"{citations} citations")
            meta_tag = f"[Semantic Scholar: {', '.join(meta_parts)}] " if meta_parts else "[Semantic Scholar] "

            if url and title:
                results.append(
                    SearchResult(
                        title=title,
                        url=url,
                        snippet=f"{meta_tag}{abstract[:450]}",
                        source="semantic_scholar",
                    )
                )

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
