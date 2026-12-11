"""
Source credibility scoring and filtering for Deep Dossier.
Evaluates discovered URLs and scraped documents based on domain authority,
transport security, content depth, and empirical/citation signals.
"""

import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple
from urllib.parse import urlparse


TIER_1_DOMAINS = {
    "arxiv.org",
    "semanticscholar.org",
    "ncbi.nlm.nih.gov",
    "pubmed.ncbi.nlm.nih.gov",
    "nature.com",
    "science.org",
    "ieee.org",
    "ieeexplore.ieee.org",
    "acm.org",
    "dl.acm.org",
    "springer.com",
    "link.springer.com",
    "sciencedirect.com",
    "wiley.com",
    "onlinelibrary.wiley.com",
    "jmlr.org",
    "neurips.cc",
    "proceedings.neurips.cc",
    "icml.cc",
    "openreview.net",
    "aclanthology.org",
    "plos.org",
    "cell.com",
    "thelancet.com",
    "nejm.org",
    "nber.org",
}

TIER_2_DOMAINS = {
    "github.com",
    "huggingface.co",
    "pytorch.org",
    "tensorflow.org",
    "python.org",
    "anthropic.com",
    "openai.com",
    "deepmind.google",
    "ai.google.dev",
    "research.google",
    "blog.google",
    "microsoft.com",
    "learn.microsoft.com",
    "developer.apple.com",
    "aws.amazon.com",
    "cloud.google.com",
    "wikipedia.org",
    "en.wikipedia.org",
    "reuters.com",
    "apnews.com",
    "bloomberg.com",
    "ft.com",
    "economist.com",
    "nist.gov",
    "w3.org",
    "ietf.org",
}

LOW_SIGNAL_DOMAINS = {
    "quora.com",
    "pinterest.com",
    "tumblr.com",
    "blogspot.com",
    "wordpress.com",
    "reddit.com",
}


@dataclass
class CredibilityAssessment:
    """Structured credibility evaluation for a single source."""
    url: str
    domain: str
    score: int
    tier: str
    reasons: List[str] = field(default_factory=list)


class CredibilityScorer:
    """Scores web and academic sources on a 0-100 credibility scale."""

    def assess(
        self,
        url: str,
        text_content: str = "",
        char_count: Optional[int] = None,
    ) -> CredibilityAssessment:
        """Compute credibility score, tier, and explanatory signals for a source."""
        parsed = urlparse(url)
        domain = (parsed.netloc or "").lower().split(":")[0]
        if domain.startswith("www."):
            domain = domain[4:]

        score = 0
        reasons: List[str] = []

        # 1. Domain Authority
        domain_pts, domain_reason = self._score_domain(domain)
        score += domain_pts
        reasons.append(domain_reason)

        # 2. Transport Security
        if parsed.scheme == "https":
            score += 10
            reasons.append("HTTPS verified")

        # 3. Content Depth
        length = char_count if char_count is not None else len(text_content)
        if length >= 5000:
            score += 20
            reasons.append("In-depth primary content (>=5k chars)")
        elif length >= 1500:
            score += 12
            reasons.append("Substantive content (>=1.5k chars)")
        elif length >= 300:
            score += 5
            reasons.append("Moderate content length")

        # 4. Empirical / Citation Signals
        if text_content:
            signal_pts, signal_reasons = self._score_content_signals(text_content)
            score += signal_pts
            reasons.extend(signal_reasons)

        score = max(0, min(100, score))
        tier = self._tier_from_score(score)
        return CredibilityAssessment(
            url=url,
            domain=domain,
            score=score,
            tier=tier,
            reasons=reasons,
        )

    def _score_domain(self, domain: str) -> Tuple[int, str]:
        if not domain:
            return 5, "Unknown domain"

        if (
            domain in TIER_1_DOMAINS
            or any(domain.endswith("." + d) for d in TIER_1_DOMAINS)
            or domain.endswith(".edu")
            or domain.endswith(".gov")
            or domain.endswith(".ac.uk")
        ):
            return 50, "Tier 1 academic/institutional domain"

        if (
            domain in TIER_2_DOMAINS
            or any(domain.endswith("." + d) for d in TIER_2_DOMAINS)
            or domain.startswith("docs.")
        ):
            return 36, "Tier 2 authoritative technical/news domain"

        if domain in LOW_SIGNAL_DOMAINS or any(domain.endswith("." + d) for d in LOW_SIGNAL_DOMAINS):
            return 10, "User-generated/forum domain"

        return 22, "General web domain"

    def _score_content_signals(self, text: str) -> Tuple[int, List[str]]:
        pts = 0
        reasons: List[str] = []
        sample = text[:20000]

        if re.search(r"\b(doi:|10\.\d{4,9}/[-._;()/:A-Z0-9]+|arXiv:\d{4}\.\d{4,5})\b", sample, re.I):
            pts += 10
            reasons.append("Contains DOI or arXiv identifier")

        if re.search(r"\b(et al\.|references|bibliography|abstract|methodology)\b", sample, re.I):
            pts += 5
            reasons.append("Academic/structured methodology markers")

        if re.search(r"\d+(\.\d+)?%", sample):
            pts += 5
            reasons.append("Contains quantitative metrics")

        return min(20, pts), reasons

    @staticmethod
    def _tier_from_score(score: int) -> str:
        if score >= 75:
            return "Tier 1: Primary / Academic"
        if score >= 55:
            return "Tier 2: Authoritative / Technical"
        if score >= 35:
            return "Tier 3: General / Secondary"
        return "Tier 4: Unverified / Low"
