import json
import pytest
from pathlib import Path
from deep_dossier.report import save_reports, generate_html_report, _render_fallback_markdown
from deep_dossier.config import ResearchConfig


def test_save_reports_all_formats(tmp_path):
    data = {
        "topic": "Quantum Computing",
        "timestamp": "2026-11-29 12:00:00 UTC",
        "markdown_report": "# Quantum Computing\n\nQuantum supremacy overview.",
        "sources": [{"title": "Nature Quantum", "url": "https://nature.com/quantum", "snippet": "Breakthrough."}],
        "document_count": 1,
        "total_chars_analyzed": 1000,
    }
    paths = save_reports(data, tmp_path, "quantum_computing")

    assert "markdown" in paths
    assert "html" in paths
    assert "json" in paths

    assert paths["markdown"].is_file()
    assert paths["html"].is_file()
    assert paths["json"].is_file()

    # Verify JSON content
    with open(paths["json"], "r", encoding="utf-8") as f:
        loaded = json.load(f)
        assert loaded["topic"] == "Quantum Computing"


def test_save_reports_respects_no_html_flag(tmp_path):
    data = {
        "topic": "No HTML Test",
        "markdown_report": "Content",
        "sources": [],
    }
    config = ResearchConfig(generate_html=False)
    paths = save_reports(data, tmp_path, "no_html", config=config)

    assert "markdown" in paths
    assert "json" in paths
    assert "html" not in paths
    assert not (tmp_path / "no_html.html").exists()


def test_generate_html_report_branding_and_sources():
    data = {
        "topic": "Autonomous Agents",
        "timestamp": "2026-11-29 10:00:00 UTC",
        "markdown_report": "## Executive Summary\n\nAgents are evolving rapidly.",
        "sources": [
            {"title": "Agent Benchmark Paper", "url": "https://arxiv.org/agent-paper", "snippet": "SWE-bench metrics."}
        ],
        "provider": "anthropic",
    }
    html = generate_html_report(data)

    assert "Deep Dossier" in html
    assert "https://github.com/shubhransh-gupta/deep-dossier" in html
    assert "Agent Benchmark Paper" in html
    assert "https://arxiv.org/agent-paper" in html
    assert "Synthesized via: Anthropic" in html


def test_generate_html_report_hypotheses_and_verification():
    data = {
        "topic": "Hypothesis & Audit Test",
        "markdown_report": "# Report\n\nContent.",
        "sources": [
            {
                "title": "Primary Paper",
                "url": "https://arxiv.org/abs/2601.1",
                "credibility_score": 92,
                "credibility_tier": "Tier 1: Primary / Academic",
            }
        ],
        "hypotheses": [
            {
                "id": "H1",
                "statement": "Test hypothesis statement.",
                "confidence": 0.85,
                "status": "supported",
                "supporting_sources": [1],
                "evidence_summary": "Backed by paper [1].",
                "falsification_criteria": "Disproven if metric < 10.",
            }
        ],
        "verification": {
            "overall_score": 88,
            "verified_count": 3,
            "disputed_count": 0,
            "unverified_count": 1,
            "summary": "High factual alignment.",
            "checks": [
                {
                    "claim": "Metric is 42%.",
                    "verdict": "verified",
                    "supporting_sources": [1],
                    "notes": "Confirmed in source [1].",
                }
            ],
        },
    }
    html = generate_html_report(data)
    assert "Credibility: 92/100" in html
    assert "Testable Hypotheses" in html
    assert "Test hypothesis statement." in html
    assert "Adversarial Verification Audit (Score: 88/100)" in html
    assert "Metric is 42%." in html
    assert "flowchart LR" in html
    assert "filterSources" in html
    assert "@media print" in html


def test_fallback_markdown_renderer():
    md = """
# Heading 1
## Heading 2
### Heading 3
- Bullet item 1
- Bullet item 2
```python
def foo():
    return 42
```
A regular paragraph.
"""
    rendered = _render_fallback_markdown(md)
    assert "<h1>Heading 1</h1>" in rendered
    assert "<h2>Heading 2</h2>" in rendered
    assert "<h3>Heading 3</h3>" in rendered
    assert "<li>Bullet item 1</li>" in rendered
    assert "<pre><code>" in rendered
    assert "def foo():" in rendered
    assert "<p>A regular paragraph.</p>" in rendered
