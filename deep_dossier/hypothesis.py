"""
Hypothesis generation engine grounded in credible primary sources.
Formulates testable, falsifiable research hypotheses with confidence scores,
supporting citations, and falsification criteria.
"""

import json
import logging
import re
from dataclasses import dataclass, field, asdict
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class Hypothesis:
    """A testable research hypothesis grounded in scraped evidence."""
    id: str
    statement: str
    confidence: float
    status: str  # "supported", "contested", "inconclusive"
    supporting_sources: List[int] = field(default_factory=list)
    evidence_summary: str = ""
    falsification_criteria: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _extract_json_array(text: str) -> Optional[List[Any]]:
    """Robustly extract a JSON array of objects from LLM output."""
    if not text:
        return None

    candidates: List[str] = []
    fenced = re.search(r"```(?:json)?\s*(\[.*\])\s*```", text, re.DOTALL)
    if fenced:
        candidates.append(fenced.group(1).strip())

    raw_match = re.search(r"\[.*\]", text, re.DOTALL)
    if raw_match:
        candidates.append(raw_match.group(0).strip())

    for cand in candidates:
        try:
            cleaned = re.sub(r",\s*([\]}])", r"\1", cand)
            parsed = json.loads(cleaned)
            if isinstance(parsed, list):
                return parsed
        except Exception:
            continue
    return None


class HypothesisEngine:
    """Generates structured, falsifiable hypotheses from credible source evidence."""

    def generate(
        self,
        topic: str,
        evidence_blocks: List[Dict[str, Any]],
        llm_call: Callable[[str, Optional[str]], str],
        max_hypotheses: int = 4,
    ) -> List[Hypothesis]:
        """
        Synthesize testable hypotheses from credible evidence blocks.
        Each evidence_block should have: index (1-based), title, url, credibility_score, tier, text.
        """
        if not evidence_blocks:
            return []

        # Prioritize highest-credibility sources in the prompt context
        sorted_blocks = sorted(
            evidence_blocks,
            key=lambda b: b.get("credibility_score", 0),
            reverse=True,
        )[:10]

        context_lines = []
        for b in sorted_blocks:
            idx = b.get("index", 1)
            score = b.get("credibility_score", 50)
            tier = b.get("tier", "General")
            title = b.get("title", b.get("url", "Source"))
            snippet = (b.get("text") or "")[:2500]
            context_lines.append(
                f"[{idx}] {title} (Credibility: {score}/100, {tier})\n"
                f"URL: {b.get('url', '')}\n"
                f"Excerpt: {snippet}"
            )

        context_str = "\n\n".join(context_lines)

        system_instruction = (
            "You are a principal research scientist. Formulate falsifiable, "
            "empirically grounded hypotheses strictly based on the provided credible sources."
        )
        prompt = f"""
RESEARCH TOPIC: "{topic}"

CREDIBLE SOURCE EVIDENCE:
{context_str}

TASK:
Formulate {max_hypotheses} testable, falsifiable research hypotheses regarding "{topic}".
Prioritize claims backed by Tier 1 / Tier 2 high-credibility sources.

Return ONLY a JSON array of objects with the following exact keys:
- "id": string ("H1", "H2", ...)
- "statement": clear, falsifiable hypothesis statement
- "confidence": float between 0.0 and 1.0
- "status": one of "supported", "contested", or "inconclusive"
- "supporting_sources": list of integer source numbers (e.g. [1, 3])
- "evidence_summary": concise summary of empirical evidence from the sources
- "falsification_criteria": what specific data or observation would disprove this hypothesis

Example:
[
  {{
    "id": "H1",
    "statement": "...",
    "confidence": 0.82,
    "status": "supported",
    "supporting_sources": [1, 2],
    "evidence_summary": "...",
    "falsification_criteria": "..."
  }}
]
"""
        try:
            response = llm_call(prompt, system_instruction)
            parsed = _extract_json_array(response)
            if not parsed:
                return []

            hypotheses: List[Hypothesis] = []
            for i, item in enumerate(parsed[:max_hypotheses], 1):
                if not isinstance(item, dict):
                    continue
                statement = str(item.get("statement", "")).strip()
                if not statement:
                    continue

                try:
                    conf = float(item.get("confidence", 0.5))
                    conf = max(0.0, min(1.0, conf))
                except (TypeError, ValueError):
                    conf = 0.5

                status = str(item.get("status", "inconclusive")).lower().strip()
                if status not in ("supported", "contested", "inconclusive"):
                    status = "inconclusive"

                raw_srcs = item.get("supporting_sources", [])
                srcs: List[int] = []
                if isinstance(raw_srcs, list):
                    for s in raw_srcs:
                        try:
                            srcs.append(int(s))
                        except (TypeError, ValueError):
                            continue

                hypotheses.append(
                    Hypothesis(
                        id=str(item.get("id") or f"H{i}"),
                        statement=statement,
                        confidence=round(conf, 2),
                        status=status,
                        supporting_sources=srcs,
                        evidence_summary=str(item.get("evidence_summary", "")).strip(),
                        falsification_criteria=str(item.get("falsification_criteria", "")).strip(),
                    )
                )
            return hypotheses
        except Exception as e:
            logger.debug(f"Hypothesis generation failed: {e}")
            return []
