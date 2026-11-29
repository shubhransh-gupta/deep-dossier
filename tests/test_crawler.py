import pytest
from unittest.mock import MagicMock, patch
from deep_dossier.crawler import WebCrawler, ScrapedDocument


def test_extract_html_semantic_article():
    html = """
    <!DOCTYPE html>
    <html>
    <head><title>Test Article Title</title></head>
    <body>
        <nav><a href="/">Home</a></nav>
        <article>
            <h1>Main Article Heading</h1>
            <p>This is a substantive paragraph discussing modern advances in quantum computing architectures and coherence times.</p>
            <p>Second paragraph providing extensive benchmarks and empirical measurements across various qubit modalities.</p>
        </article>
        <footer>Copyright 2026</footer>
    </body>
    </html>
    """
    crawler = WebCrawler(user_agent="TestAgent")
    doc = crawler._extract_html(html, "https://example.com/quantum")

    assert doc.success is True
    assert doc.title == "Test Article Title"
    assert "quantum computing architectures" in doc.text_content
    assert "Home" not in doc.text_content
    assert "Copyright" not in doc.text_content


def test_extract_html_avoids_small_metadata_div():
    # If a page contains a tiny metadata div matching class "post" before the real content body
    html = """
    <html>
    <body>
        <div class="post-date">Oct 12, 2026</div>
        <div class="article-tags">AI, ML</div>
        <div class="content-body">
            <h1>Deep Analysis of Neural Attention</h1>
            <p>This section contains detailed findings on sparse linear attention mechanisms, FLOP reduction, and latency profiling across H100 GPU clusters.</p>
            <p>Further analysis demonstrates a 3.4x speedup during autoregressive decoding while maintaining needle-in-a-haystack retrieval accuracy.</p>
        </div>
    </body>
    </html>
    """
    crawler = WebCrawler(user_agent="TestAgent")
    doc = crawler._extract_html(html, "https://example.com/attention")

    assert doc.success is True
    assert "Deep Analysis of Neural Attention" in doc.text_content
    assert "H100 GPU clusters" in doc.text_content
    assert len(doc.text_content) > 150


@patch("requests.Session.get")
def test_scrape_url_success(mock_get):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.encoding = "utf-8"
    mock_resp.headers = {"Content-Type": "text/html"}
    mock_resp.text = "<html><head><title>Mocked</title></head><body><p>" + ("Solid content. " * 30) + "</p></body></html>"
    mock_get.return_value = mock_resp

    crawler = WebCrawler(user_agent="TestAgent")
    doc = crawler.scrape_url("https://example.com/test")

    assert doc.success is True
    assert doc.title == "Mocked"
    assert "Solid content" in doc.text_content


@patch("requests.Session.get")
def test_scrape_url_failure(mock_get):
    mock_get.side_effect = Exception("Connection timeout")

    crawler = WebCrawler(user_agent="TestAgent")
    doc = crawler.scrape_url("https://example.com/timeout")

    assert doc.success is False
    assert "Connection timeout" in doc.error
    assert doc.char_count == 0
