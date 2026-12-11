"""
Deep Dossier - Autonomous multi-step research agent using Google Gemini.
"""

__version__ = "1.1.0"
__author__ = "Shubhransh Gupta"

from .agent import DeepResearchAgent
from .config import ResearchConfig
from .credibility import CredibilityScorer, CredibilityAssessment
from .hypothesis import HypothesisEngine, Hypothesis
from .verifier import ClaimVerifier, VerificationReport

__all__ = [
    "DeepResearchAgent",
    "ResearchConfig",
    "CredibilityScorer",
    "CredibilityAssessment",
    "HypothesisEngine",
    "Hypothesis",
    "ClaimVerifier",
    "VerificationReport",
    "__version__",
]
