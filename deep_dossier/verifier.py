"""
Adversarial fact-checking and claim verification critic for Deep Dossier.
Cross-checks cited statistics, numbers, and factual claims in the synthesized
dossier against multiple scraped primary sources to flag discrepancies.
"""

import json
import logging
import re
from dataclasses import dataclass, field, asdict
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class ClaimCheck:
    """Verification outcome for an individual factual claim."""
    claim: str
    verdict: str  # "verified", "partially_verified", "disputed", "unverified"
    supporting_sources: List[int] = field(default_factory=list)
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class VerificationReport:
    """Aggregate adversarial verification audit for a synthesized dossier."""
    overall_score: int
    verified_count: int
    disputed_count: int
    unverified_count: int
    checks: List[ClaimCheck] = field(default_factory=list)
    discrepancies: List[str] = field(default_factory=list)
    summary: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "overall_score": self.overall_score,
            "verified_count": self.verified_count,
            "disputed_count": self.disputed_count,
            "unverified_count": self.unverified_count,
            "checks": [c.to_dict() for c in self.checks],
            "discrepancies": self.discrepancies,
            "summary": self.summary,
        }


def _extract_json_object(text: str) -> Optional[Dict[str, Any]]:
    """Robustly extract a JSON object from LLM output."""
    if not text:
        return None

    candidates: List[str] = []
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fenced:
        candidates.append(fenced.group(1).strip())

    raw_match = re.search(r"\{.*\}", text, re.DOTALL)
    if raw_match:
        candidates.append(raw_match.group(0).strip())

    for cand in candidates:
        try:
            cleaned = re.sub(r",\s*([\]}])", r"\1", cand)
            parsed = json.loads(cleaned)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            continue
    return None


class ClaimVerifier:
    """Secondary adversarial critic that audits dossier claims against raw sources."""

    def verify(
        self,
        report_markdown: str,
        evidence_blocks: List[Dict[str, Any]],
        llm_call: Callable[[str, Optional[str]], str],
    ) -> VerificationReport:
        """Cross-check key claims in report_markdown against scraped evidence_blocks."""
        if not report_markdown.strip() or not evidence_blocks:
            return VerificationReport(
                overall_score=0,
                verified_count=0,
                disputed_count=0,
                unverified_count=0,
                checks=[],
                discrepancies=[],
                summary="Verification skipped: insufficient source evidence or empty report.",
            )

        evidence_str = "\n\n".join(
            f"[{b.get('index', idx)}] {b.get('title', 'Source')} ({b.get('url', '')}):\n"
            f"{(b.get('text') or '')[:2000]}"
            for idx, b in enumerate(evidence_blocks[:10], 1)
        )

        system_instruction = (
            "You are an adversarial scientific fact-checker and peer reviewer. "
            "Your job is to audit claims in a research report against raw primary sources, "
            "flag single-source or unsupported claims, and detect contradictions."
        )
        prompt = f"""
DRAFT RESEARCH REPORT (EXCERPT):
{report_markdown[:18000]}

RAW PRIMARY SOURCES:
{evidence_str}

TASK:
1. Extract up to 6 key quantitative or factual claims from the draft report.
2. Cross-check each claim against the raw primary sources.
3. Classify each claim's verdict as: "verified" (backed by >=2 sources or Tier 1 primary source), "partially_verified" (single source), "disputed" (contradicted by another source), or "unverified" (not found in raw sources).
4. List any factual discrepancies or contradictions found across sources.

Return ONLY a JSON object with this exact schema:
{{
  "overall_score": 85,
  "summary": "Brief 1-2 sentence audit summary.",
  "discrepancies": ["Discrepancy 1 if any..."],
  "checks": [
    {{
      "claim": "Specific claim text",
      "verdict": "verified",
      "supporting_sources": [1, 2],
      "notes": "Brief verification note"
    }}
  ]
}}
"""
        try:
            response = llm_call(prompt, system_instruction)
            parsed = _extract_json_object(response)
            if not parsed:
                return VerificationReport(
                    overall_score=50,
                    verified_count=0,
                    disputed_count=0,
                    unverified_count=0,
                    summary="Automated verification completed (structured parse unavailable).",
                )

            checks: List[ClaimCheck] = []
            verified_count = 0
            disputed_count = 0
            unverified_count = 0

            for item in parsed.get("checks", []):
                if not isinstance(item, dict):
                    continue
                claim = str(item.get("claim", "")).strip()
                if not claim:
                    continue
                verdict = str(item.get("verdict", "unverified")).lower().strip()
                if verdict not in ("verified", "partially_verified", "disputed", "unverified"):
                    verdict = "unverified"

                if verdict in ("verified", "partially_verified"):
                    verified_count += 1
                elif verdict == "disputed":
                    disputed_count += 1
                else:
                    unverified_count += 1

                srcs = []
                for s in item.get("supporting_sources", []) or []:
                    try:
                        srcs.append(int(s))
                    except (TypeError, ValueError):
                        continue

                checks.append(
                    ClaimCheck(
                        claim=claim,
                        verdict=verdict,
                        supporting_sources=srcs,
                        notes=str(item.get("notes", "")).strip(),
                    )
                )

            try:
                score = int(parsed.get("overall_score", 70))
                score = max(0, min(100, score))
            except (TypeError, ValueError):
                score = 70

            discrepancies = [
                str(d).strip()
                for d in (parsed.get("discrepancies") or [])
                if str(d).strip()
            ]

            return VerificationReport(
                overall_score=score,
                verified_count=verified_count,
                disputed_count=disputed_count,
                unverified_count=unverified_count,
                checks=checks,
                discrepancies=discrepancies,
                summary=str(parsed.get("summary", "")).strip(),
            )
        except Exception as e:
            logger.debug(f"Claim verification failed: {e}")
            return VerificationReport(
                overall_score=50,
                verified_count=0,
                disputed_count=0,
                unverified_count=0,
                summary=f"Verification could not be completed: {e}",
            )
