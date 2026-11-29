"""
Web crawler and content extractor for deep document analysis.
"""

import io
import re
import logging
from typing import Optional, List, Dict
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


@dataclass
class ScrapedDocument:
    url: str
    title: str
    text_content: str
    char_count: int
    success: bool
    error: Optional[str] = None


class WebCrawler:
    """Extracts clean article content from URLs in parallel."""

    def __init__(self, user_agent: str, timeout: int = 15, max_workers: int = 5):
        self.user_agent = user_agent
        self.timeout = timeout
        self.max_workers = max_workers
        self.session = requests.Session()
        
        # Configure robust connection pooling for thread safety and high concurrency
        adapter = HTTPAdapter(
            pool_connections=max(20, max_workers * 2),
            pool_maxsize=max(20, max_workers * 2),
            max_retries=Retry(total=2, backoff_factor=0.3, status_forcelist=[500, 502, 503, 504])
        )
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

        self.session.headers.update({
            "User-Agent": self.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        })

    def scrape_url(self, url: str) -> ScrapedDocument:
        """Fetch and extract readable text from a single webpage."""
        try:
            resp = self.session.get(url, timeout=self.timeout, allow_redirects=True)
            resp.raise_for_status()

            # Fix encoding if headers don't specify charset
            if resp.encoding is None or resp.encoding.lower() == "iso-8859-1":
                resp.encoding = resp.apparent_encoding or "utf-8"

            # Check content type
            content_type = resp.headers.get("Content-Type", "").lower()
            if "pdf" in content_type or url.lower().endswith(".pdf"):
                return self._extract_pdf(resp.content, url)

            return self._extract_html(resp.text, url)
        except Exception as e:
            logger.debug(f"Failed to crawl {url}: {e}")
            return ScrapedDocument(
                url=url,
                title="",
                text_content="",
                char_count=0,
                success=False,
                error=str(e),
            )

    def scrape_urls(self, urls: List[str]) -> List[ScrapedDocument]:
        """Crawl multiple URLs concurrently."""
        results: List[ScrapedDocument] = []
        unique_urls = list(dict.fromkeys(urls))  # Preserve order, deduplicate

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_url = {executor.submit(self.scrape_url, u): u for u in unique_urls}
            for future in as_completed(future_to_url):
                res = future.result()
                if res.success and res.char_count > 100:
                    results.append(res)
        return results

    def _extract_html(self, html: str, url: str) -> ScrapedDocument:
        """Parse HTML, eliminate clutter, and extract dense readable text."""
        soup = BeautifulSoup(html, "html.parser")

        # Extract title
        title = ""
        if soup.title and soup.title.string:
            title = soup.title.string.strip()
        elif soup.find("h1"):
            title = soup.find("h1").get_text(strip=True)

        # Remove clutter
        for unwanted in soup(["script", "style", "nav", "footer", "header", "noscript", "svg", "aside", "iframe"]):
            unwanted.decompose()

        # Target candidate main content containers
        # Prioritize explicit semantic tags <article> or <main>
        semantic_candidate = soup.find("article") or soup.find("main")
        
        # Also find any candidate content/article/post containers
        content_candidates = soup.find_all(
            ["div", "section", "article", "main"],
            {"class": re.compile(r"(content|main|article|post|body|entry)", re.I)}
        )
        id_candidates = soup.find_all(
            ["div", "section"],
            {"id": re.compile(r"(content|main|article|post|body)", re.I)}
        )

        all_candidates = []
        if semantic_candidate:
            all_candidates.append(semantic_candidate)
        all_candidates.extend(content_candidates)
        all_candidates.extend(id_candidates)

        # Select the candidate with highest substantive text length to avoid small metadata divs
        best_container = None
        max_text_len = 0
        for cand in all_candidates:
            t = cand.get_text(strip=True)
            if len(t) > max_text_len:
                max_text_len = len(t)
                best_container = cand

        # Fallback to body or entire soup if container is too small or missing
        if best_container is not None and max_text_len >= 250:
            text = best_container.get_text(separator="\n", strip=True)
        elif soup.body:
            text = soup.body.get_text(separator="\n", strip=True)
        else:
            text = soup.get_text(separator="\n", strip=True)

        # Normalize extra blank lines
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        cleaned_text = "\n\n".join(lines)

        # Cap text length to avoid token explosion (e.g. 60,000 characters per document)
        if len(cleaned_text) > 60000:
            cleaned_text = cleaned_text[:60000] + "\n...[truncated for length]..."

        return ScrapedDocument(
            url=url,
            title=title or url,
            text_content=cleaned_text,
            char_count=len(cleaned_text),
            success=True,
        )

    def _extract_pdf(self, content: bytes, url: str) -> ScrapedDocument:
        """Extract text from PDF if pypdf or PyPDF2 is available, otherwise basic raw fallback."""
        try:
            import pypdf
            reader = pypdf.PdfReader(io.BytesIO(content))
            text = ""
            for page in reader.pages[:25]:  # First 25 pages max
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
            cleaned_text = text.strip()
            return ScrapedDocument(
                url=url,
                title=f"PDF Document: {url.split('/')[-1]}",
                text_content=cleaned_text,
                char_count=len(cleaned_text),
                success=bool(cleaned_text),
                error=None if cleaned_text else "Empty PDF content",
            )
        except Exception as e:
            return ScrapedDocument(
                url=url,
                title=f"PDF: {url.split('/')[-1]}",
                text_content="",
                char_count=0,
                success=False,
                error=f"PDF extraction error: {e}",
            )
