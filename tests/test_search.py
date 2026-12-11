import pytest
from unittest.mock import MagicMock, patch
from deep_dossier.search import SearchEngine, SearchResult


def test_search_html_fallback_parsing():
    html_sample = """
    <div class="result">
        <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Farxiv.org%2Fabs%2F2401.12345&rut=abc">ArXiv Quantum Paper</a>
        <a class="result__snippet">An extensive study on fault-tolerant quantum error correction.</a>
    </div>
    <div class="result">
        <a class="result__a" href="https://nature.com/articles/quantum-breakthrough">Nature Article</a>
        <a class="result__snippet">Experimental demonstration of topological qubits.</a>
    </div>
    """
    engine = SearchEngine()
    with patch("requests.post") as mock_post:
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = html_sample
        mock_post.return_value = mock_resp

        results = engine._search_html_fallback("quantum error correction", max_results=5)

    assert len(results) == 2
    assert results[0].url == "https://arxiv.org/abs/2401.12345"
    assert results[0].title == "ArXiv Quantum Paper"
    assert "fault-tolerant" in results[0].snippet
    assert results[1].url == "https://nature.com/articles/quantum-breakthrough"


@patch("deep_dossier.search.SearchEngine._search_duckduckgo")
def test_search_primary_success(mock_ddg):
    mock_ddg.return_value = [
        SearchResult(title="Result 1", url="https://example.com/1", snippet="Snippet 1")
    ]
    engine = SearchEngine(source_mode="web")
    results = engine.search("test query")
    assert len(results) == 1
    assert results[0].title == "Result 1"


@patch("deep_dossier.search.SearchEngine._search_duckduckgo")
@patch("deep_dossier.search.SearchEngine._search_html_fallback")
def test_search_fallback_on_error(mock_fallback, mock_ddg):
    mock_ddg.side_effect = Exception("Rate limit reached")
    mock_fallback.return_value = [
        SearchResult(title="Fallback Result", url="https://fallback.com", snippet="Snippet fallback")
    ]

    engine = SearchEngine(source_mode="web")
    results = engine.search("test query")
    assert len(results) == 1
    assert results[0].title == "Fallback Result"


@patch("requests.get")
def test_search_arxiv(mock_get):
    atom_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <id>http://arxiv.org/abs/2601.00001v1</id>
        <published>2026-01-15T00:00:00Z</published>
        <title>Scaling Test-Time Compute</title>
        <summary>We study optimal compute allocation during inference.</summary>
      </entry>
    </feed>"""
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.text = atom_xml
    mock_get.return_value = mock_resp

    engine = SearchEngine(source_mode="academic")
    results = engine._search_arxiv("test-time compute", max_results=2)
    assert len(results) == 1
    assert results[0].source == "arxiv"
    assert results[0].title == "Scaling Test-Time Compute"
    assert "2026-01-15" in results[0].snippet


@patch("requests.get")
def test_search_semantic_scholar(mock_get):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "data": [
            {
                "title": "Attention Is All You Need",
                "abstract": "We propose a new simple network architecture, the Transformer.",
                "url": "https://www.semanticscholar.org/paper/123",
                "year": 2017,
                "citationCount": 120000,
                "openAccessPdf": {"url": "https://arxiv.org/pdf/1706.03762.pdf"},
            }
        ]
    }
    mock_get.return_value = mock_resp

    engine = SearchEngine(source_mode="academic")
    results = engine._search_semantic_scholar("transformer", max_results=2)
    assert len(results) == 1
    assert results[0].source == "semantic_scholar"
    assert results[0].url == "https://arxiv.org/pdf/1706.03762.pdf"
    assert "120000 citations" in results[0].snippet
