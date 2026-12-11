import pytest
from deep_dossier.credibility import CredibilityScorer


def test_tier1_academic_domain_scoring():
    scorer = CredibilityScorer()
    text = (
        "Abstract: We evaluate scaling laws (arXiv:2601.01234). "
        "Results show a 42.5% reduction in latency. " * 200
    )
    res = scorer.assess("https://arxiv.org/abs/2601.01234", text_content=text)

    assert res.score >= 85
    assert "Tier 1" in res.tier
    assert res.domain == "arxiv.org"
    assert "HTTPS verified" in res.reasons


def test_tier2_technical_domain_scoring():
    scorer = CredibilityScorer()
    res = scorer.assess(
        "https://docs.python.org/3/library/asyncio.html",
        text_content="Official documentation for asyncio." * 80,
    )
    assert 55 <= res.score < 85
    assert "Tier 2" in res.tier


def test_low_signal_forum_domain():
    scorer = CredibilityScorer()
    res = scorer.assess("http://quora.com/random-thread", text_content="Short opinion.")
    assert res.score < 35
    assert "Tier 4" in res.tier
