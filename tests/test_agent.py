import pytest
from unittest.mock import MagicMock, patch
from deep_dossier.agent import DeepResearchAgent, parse_json_list
from deep_dossier.config import ResearchConfig
from deep_dossier.crawler import ScrapedDocument
from deep_dossier.search import SearchResult


def test_parse_json_list_standard():
    raw = '["query 1", "query 2", "query 3"]'
    assert parse_json_list(raw) == ["query 1", "query 2", "query 3"]


def test_parse_json_list_markdown_code_block():
    raw = """
    Here are the requested search queries:
    ```json
    [
      "state of the art in solid state batteries",
      "commercial density benchmarks 2026",
      "electrolyte stability challenges"
    ]
    ```
    I hope this helps!
    """
    assert parse_json_list(raw) == [
        "state of the art in solid state batteries",
        "commercial density benchmarks 2026",
        "electrolyte stability challenges"
    ]


def test_parse_json_list_trailing_comma():
    raw = '["angle 1", "angle 2", ]'
    assert parse_json_list(raw) == ["angle 1", "angle 2"]


def test_parse_json_list_with_surrounding_brackets():
    raw = '[1] Note on findings: ["actual query 1", "actual query 2"] [2] additional details'
    assert parse_json_list(raw) == ["actual query 1", "actual query 2"]


def test_parse_json_list_bullet_fallback():
    raw = """
    1. First query regarding architecture
    2. Second query regarding benchmarks
    3. Third query regarding limitations
    """
    parsed = parse_json_list(raw)
    assert len(parsed) == 3
    assert "First query regarding architecture" in parsed[0]


def test_synthesize_report_with_snippets_fallback():
    config = ResearchConfig(provider="gemini", api_key="test-key")
    with patch("deep_dossier.llm.UnifiedLLM.generate") as mock_generate:
        mock_generate.return_value = "# Comprehensive Report\n\nDetailed findings."
        agent = DeepResearchAgent(config=config)

        # When docs are empty, it should use sources snippets
        sources = [{"title": "Source 1", "url": "https://s1.org", "snippet": "Snippet data."}]
        report = agent._synthesize_report("AI Reasoning", docs=[], sources=sources)

        assert "# Comprehensive Report" in report
        call_prompt = mock_generate.call_args[0][0]
        assert "Source 1" in call_prompt
        assert "https://s1.org" in call_prompt


def test_end_to_end_research_mocked():
    config = ResearchConfig(provider="gemini", api_key="test-key", max_depth=1, breadth=2)
    with patch("deep_dossier.llm.UnifiedLLM.generate") as mock_generate, \
         patch("deep_dossier.search.SearchEngine.search") as mock_search, \
         patch("deep_dossier.crawler.WebCrawler.scrape_urls") as mock_scrape:

        # Mock LLM generation for query planning and report synthesis
        def mock_llm_gen(prompt, system_instruction=None):
            if "high-precision, diverse search engine queries" in prompt:
                return '["deep learning scaling", "compute optimal frontiers"]'
            return "# Deep Dossier Report\n\nExecutive Summary of scaling laws."

        mock_generate.side_effect = mock_llm_gen

        # Mock search
        mock_search.return_value = [
            SearchResult(title="Paper 1", url="https://arxiv.org/1", snippet="Scaling laws snippet")
        ]

        # Mock crawler
        mock_scrape.return_value = [
            ScrapedDocument(
                url="https://arxiv.org/1",
                title="Paper 1",
                text_content="Full detailed technical content explaining empirical scaling constants.",
                char_count=500,
                success=True,
            )
        ]

        agent = DeepResearchAgent(config=config)
        progress_steps = []
        result = agent.research("LLM Scaling Laws", on_progress=progress_steps.append)

        assert result["topic"] == "LLM Scaling Laws"
        assert result["slug"] == "llm_scaling_laws"
        assert "# Deep Dossier Report" in result["markdown_report"]
        assert result["document_count"] == 1
        assert len(result["sources"]) == 1
        assert len(progress_steps) > 3
