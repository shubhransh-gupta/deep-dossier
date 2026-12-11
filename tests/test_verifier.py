import pytest
from deep_dossier.verifier import ClaimVerifier


def test_claim_verifier_parses_audit():
    verifier = ClaimVerifier()
    evidence = [
        {
            "index": 1,
            "title": "Paper A",
            "url": "https://arxiv.org/abs/2601.1",
            "text": "Efficiency improved by 24% across 5 benchmarks.",
        },
        {
            "index": 2,
            "title": "Paper B",
            "url": "https://nature.com/articles/b",
            "text": "Confirmed 24% efficiency gain under standard load.",
        },
    ]

    def mock_llm(prompt, system_instruction=None):
        return """{
          "overall_score": 91,
          "summary": "Claims are well-corroborated across Tier 1 sources.",
          "discrepancies": [],
          "checks": [
            {
              "claim": "Efficiency improved by 24% across 5 benchmarks.",
              "verdict": "verified",
              "supporting_sources": [1, 2],
              "notes": "Confirmed by both arXiv and Nature."
            },
            {
              "claim": "Cost dropped by 90% overnight.",
              "verdict": "unverified",
              "supporting_sources": [],
              "notes": "No primary source supports this claim."
            }
          ]
        }"""

    report = verifier.verify("# Report\nEfficiency improved by 24%.", evidence, mock_llm)
    assert report.overall_score == 91
    assert report.verified_count == 1
    assert report.unverified_count == 1
    assert report.disputed_count == 0
    assert len(report.checks) == 2


def test_claim_verifier_skips_empty_inputs():
    verifier = ClaimVerifier()
    report = verifier.verify("", [], lambda p, s=None: "{}")
    assert report.overall_score == 0
    assert "skipped" in report.summary.lower()
