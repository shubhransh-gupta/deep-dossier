import pytest
from deep_dossier.hypothesis import HypothesisEngine


def test_hypothesis_generation_from_credible_sources():
    engine = HypothesisEngine()
    evidence = [
        {
            "index": 1,
            "title": "Solid-State Electrolyte Paper",
            "url": "https://arxiv.org/abs/2601.11111",
            "credibility_score": 92,
            "tier": "Tier 1: Primary / Academic",
            "text": "Sulfide electrolytes achieve 12 mS/cm ionic conductivity at 25C.",
        }
    ]

    def mock_llm(prompt, system_instruction=None):
        return """```json
        [
          {
            "id": "H1",
            "statement": "Sulfide-based solid electrolytes sustain >10 mS/cm conductivity at room temperature.",
            "confidence": 0.88,
            "status": "supported",
            "supporting_sources": [1],
            "evidence_summary": "Measured at 12 mS/cm in arXiv study [1].",
            "falsification_criteria": "Independent replication showing <5 mS/cm at 25C."
          }
        ]
        ```"""

    hyps = engine.generate("Solid-state batteries", evidence, mock_llm)
    assert len(hyps) == 1
    assert hyps[0].id == "H1"
    assert hyps[0].confidence == 0.88
    assert hyps[0].status == "supported"
    assert hyps[0].supporting_sources == [1]


def test_hypothesis_generation_empty_evidence():
    engine = HypothesisEngine()
    assert engine.generate("Topic", [], lambda p, s=None: "[]") == []


def test_hypothesis_generation_handles_bad_json():
    engine = HypothesisEngine()
    evidence = [{"index": 1, "title": "Doc", "url": "https://example.com", "credibility_score": 60, "text": "Data"}]
    hyps = engine.generate("Topic", evidence, lambda p, s=None: "Not valid json at all")
    assert hyps == []
