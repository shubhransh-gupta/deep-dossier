"""
Deep Dossier - Autonomous multi-step research agent using Google Gemini.
"""

__version__ = "1.2.0"
__author__ = "Shubhransh Gupta"

from .agent import DeepResearchAgent
from .config import ResearchConfig
from .credibility import CredibilityScorer, CredibilityAssessment
from .hypothesis import HypothesisEngine, Hypothesis
from .verifier import ClaimVerifier, VerificationReport
from .cache import ResearchCache

__all__ = [
    "DeepResearchAgent",
    "ResearchConfig",
    "CredibilityScorer",
    "CredibilityAssessment",
    "HypothesisEngine",
    "Hypothesis",
    "ClaimVerifier",
    "VerificationReport",
    "ResearchCache",
    "__version__",
]
