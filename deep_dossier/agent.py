"""
Core DeepResearchAgent orchestrator leveraging Gemini for autonomous multi-step research.
"""

import os
import re
import json
import time
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone

from .config import ResearchConfig
from .search import SearchEngine, SearchResult
from .crawler import WebCrawler, ScrapedDocument
from .llm import UnifiedLLM
from .credibility import CredibilityScorer
from .hypothesis import HypothesisEngine, Hypothesis
from .verifier import ClaimVerifier, VerificationReport
from .cache import ResearchCache
from .local_ingest import ingest_local_directory

logger = logging.getLogger(__name__)


def parse_json_list(text: str) -> List[str]:
    """
    Robustly parse a JSON array of strings from LLM output.
    Handles Markdown code blocks, multiple bracketed expressions,
    trailing commas, citation numbers like [1], and plain text bullet/numbered lines.
    """
    if not text:
        return []

    candidates = []

    # 1. Attempt extracting from markdown code block ```json [ ... ] ```
    code_block = re.search(r"```(?:json)?\s*(\[.*?\])\s*```", text, re.DOTALL)
    if code_block:
        candidates.append(code_block.group(1).strip())

    # 2. Search for any valid JSON array [ ... ]
    for match in re.finditer(r"\[(.*?)\]", text, re.DOTALL):
        candidates.append("[" + match.group(1).strip() + "]")

    for cand in candidates:
        try:
            cleaned = re.sub(r",\s*(\])", r"\1", cand)
            parsed = json.loads(cleaned)
            if isinstance(parsed, list):
                str_items = [str(q).strip() for q in parsed if str(q).strip()]
                # Skip citation numbers or empty list (e.g. [1] or [42])
                if str_items and not all(q.isdigit() for q in str_items):
                    return str_items
        except Exception:
            continue

    # 3. Fallback: Parse line-by-line bullet or numbered list
    lines = []
    for line in text.splitlines():
        line = line.strip()
        cleaned = re.sub(r"^[\d\.\-\*\•\)]+\s*", "", line).strip(' "[],\'')
        if cleaned and len(cleaned) > 3 and not cleaned.startswith("{") and not cleaned.startswith("```"):
            lines.append(cleaned)

    return lines


class DeepResearchAgent:
    """
    Autonomous research agent that decomposes questions, searches the web recursively,
    crawls deep documentation/papers, and synthesizes publication-grade reports.
    Supports Gemini, OpenAI, Claude, DeepSeek, Nemotron, and Ollama.
    """

    def __init__(self, config: Optional[ResearchConfig] = None):
        self.config = config or ResearchConfig()
        self.config.validate()

        self.search_engine = SearchEngine(
            timeout=self.config.timeout_seconds,
            source_mode=self.config.source_mode,
        )
        self.crawler = WebCrawler(
            user_agent=self.config.user_agent,
            timeout=self.config.timeout_seconds,
        )
        self.llm = UnifiedLLM(
            provider=self.config.provider,
            model=self.config.model,
            api_key=self.config.api_key,
            base_url=self.config.base_url,
            timeout=self.config.timeout_seconds * 3,
        )
        self.credibility_scorer = CredibilityScorer()
        self.hypothesis_engine = HypothesisEngine()
        self.claim_verifier = ClaimVerifier()
        self.cache = (
            ResearchCache(
                db_path=self.config.cache_dir,
                ttl_seconds=self.config.cache_ttl_seconds,
            )
            if self.config.use_cache
            else None
        )

    def _call_llm(self, prompt: str, system_instruction: Optional[str] = None) -> str:
        """Invokes the unified multi-provider LLM."""
        return self.llm.generate(prompt, system_instruction=system_instruction)

    def research(self, topic: str, on_progress=None) -> Dict[str, Any]:
        """
        Executes an end-to-end autonomous deep research workflow.
        """
        def report_step(step_msg: str):
            if on_progress:
                on_progress(step_msg)
            elif self.config.verbose:
                print(f"[*] {step_msg}")

        start_time = time.time()
        cache_hits = 0
        topic = topic.strip()
        report_step(f"Starting deep research on: '{topic}'")

        # Phase 1: Planning and Query Decomposition
        report_step("Phase 1: Generating research plan and query decomposition...")
        initial_queries = self._generate_search_queries(topic)
        report_step(f"Generated {len(initial_queries)} research angles: {', '.join(initial_queries)}")

        all_scraped_docs: Dict[str, ScrapedDocument] = {}
        all_sources: List[Dict[str, Any]] = []
        visited_urls = set()

        # Optional Hybrid Local Document Ingestion
        if self.config.local_dir:
            report_step(f"Ingesting local documents from: {self.config.local_dir}")
            local_docs = ingest_local_directory(self.config.local_dir)
            for ldoc in local_docs:
                visited_urls.add(ldoc.url)
                all_scraped_docs[ldoc.url] = ldoc
                all_sources.append({
                    "title": ldoc.title,
                    "url": ldoc.url,
                    "snippet": ldoc.text_content[:300],
                })
            report_step(f"Loaded {len(local_docs)} local primary documents.")

        current_queries = initial_queries

        # Phase 2: Recursive Deep Web Crawling Loop
        for depth in range(1, self.config.max_depth + 1):
            report_step(f"Phase 2 (Depth {depth}/{self.config.max_depth}): Searching and extracting evidence...")

            new_urls = []
            for q in current_queries:
                cached_search = (
                    self.cache.get_search(q, self.config.source_mode, self.config.breadth)
                    if self.cache
                    else None
                )
                if cached_search is not None:
                    cache_hits += 1
                    search_results = [SearchResult(**r) for r in cached_search]
                else:
                    search_results = self.search_engine.search(q, max_results=self.config.breadth)
                    if self.cache and search_results:
                        self.cache.set_search(
                            q,
                            self.config.source_mode,
                            self.config.breadth,
                            [
                                {"title": r.title, "url": r.url, "snippet": r.snippet, "source": r.source}
                                for r in search_results
                            ],
                        )

                for res in search_results:
                    if res.url not in visited_urls and len(visited_urls) < self.config.max_sources_to_scrape:
                        visited_urls.add(res.url)
                        new_urls.append(res.url)
                        all_sources.append({"title": res.title, "url": res.url, "snippet": res.snippet})

            if not new_urls:
                report_step("No new URLs found in this pass. Proceeding to synthesis...")
                break

            urls_to_crawl = []
            for u in new_urls:
                cached_doc = self.cache.get_document(u) if self.cache else None
                if cached_doc is not None:
                    cache_hits += 1
                    doc_obj = ScrapedDocument(**cached_doc)
                    if doc_obj.success and doc_obj.char_count > 100:
                        all_scraped_docs[u] = doc_obj
                else:
                    urls_to_crawl.append(u)

            if urls_to_crawl:
                report_step(f"Crawling {len(urls_to_crawl)} primary sources in parallel...")
                scraped = self.crawler.scrape_urls(urls_to_crawl)
                for doc in scraped:
                    all_scraped_docs[doc.url] = doc
                    if self.cache:
                        self.cache.set_document(
                            doc.url,
                            {
                                "url": doc.url,
                                "title": doc.title,
                                "text_content": doc.text_content,
                                "char_count": doc.char_count,
                                "success": doc.success,
                                "error": doc.error,
                            },
                        )

            total_chars = sum(d.char_count for d in all_scraped_docs.values())
            report_step(f"Aggregated {len(all_scraped_docs)} documents ({total_chars:,} characters of raw knowledge).")

            # If more depth remaining, hypothesize next missing gaps
            if depth < self.config.max_depth and len(visited_urls) < self.config.max_sources_to_scrape:
                report_step("Analyzing knowledge gaps to formulate next follow-up queries...")
                current_queries = self._generate_followup_queries(topic, list(all_scraped_docs.values()))
                report_step(f"Follow-up queries: {', '.join(current_queries)}")

        # Score all collected sources and documents by credibility
        for s in all_sources:
            doc = all_scraped_docs.get(s["url"])
            assessment = self.credibility_scorer.assess(
                url=s["url"],
                text_content=doc.text_content if doc else s.get("snippet", ""),
                char_count=doc.char_count if doc else len(s.get("snippet", "")),
            )
            s["credibility_score"] = assessment.score
            s["credibility_tier"] = assessment.tier
            s["credibility_reasons"] = assessment.reasons

        # Filter by min_credibility if configured (fallback to all if none pass)
        if self.config.min_credibility > 0 and all_sources:
            filtered = [s for s in all_sources if s.get("credibility_score", 0) >= self.config.min_credibility]
            if filtered:
                all_sources = filtered
                allowed_urls = {s["url"] for s in all_sources}
                all_scraped_docs = {u: d for u, d in all_scraped_docs.items() if u in allowed_urls}

        # Sort sources by credibility score descending
        all_sources.sort(key=lambda s: s.get("credibility_score", 0), reverse=True)

        evidence_blocks = self._build_evidence_blocks(list(all_scraped_docs.values()), all_sources)

        # Phase 2.5: Hypothesis Generation grounded in credible sources
        hypotheses: List[Hypothesis] = []
        if self.config.enable_hypotheses and evidence_blocks:
            report_step("Phase 2.5: Generating testable hypotheses from credible sources...")
            hypotheses = self.hypothesis_engine.generate(
                topic=topic,
                evidence_blocks=evidence_blocks,
                llm_call=self._call_llm,
            )
            report_step(f"Formulated {len(hypotheses)} empirically grounded hypotheses.")

        # Phase 3: Synthesis & Report Generation
        report_step("Phase 3: Synthesizing publication-grade report with citations...")
        markdown_report = self._synthesize_report(
            topic,
            list(all_scraped_docs.values()),
            all_sources,
            hypotheses=hypotheses,
        )

        # Phase 4: Adversarial Fact-Checking & Claim Verification
        verification: Optional[VerificationReport] = None
        if self.config.enable_verification and evidence_blocks:
            report_step("Phase 4: Running adversarial claim verification against primary sources...")
            verification = self.claim_verifier.verify(
                report_markdown=markdown_report,
                evidence_blocks=evidence_blocks,
                llm_call=self._call_llm,
            )
            report_step(f"Verification audit complete (Score: {verification.overall_score}/100).")

        report_step("Deep research completed successfully.")

        slug = re.sub(r"[^a-zA-Z0-9_-]", "_", topic.lower())[:50].strip("_")
        if not slug:
            slug = "research_report"
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

        total_chars = sum(d.char_count for d in all_scraped_docs.values())
        elapsed = round(time.time() - start_time, 2)
        est_tokens = (total_chars + len(markdown_report)) // 4

        return {
            "topic": topic,
            "slug": slug,
            "timestamp": timestamp,
            "markdown_report": markdown_report,
            "sources": all_sources,
            "hypotheses": [h.to_dict() for h in hypotheses],
            "verification": verification.to_dict() if verification else None,
            "document_count": len(all_scraped_docs),
            "total_chars_analyzed": total_chars,
            "telemetry": {
                "elapsed_seconds": elapsed,
                "estimated_tokens": est_tokens,
                "cache_hits": cache_hits,
            },
        }

    def _build_evidence_blocks(
        self,
        docs: List[ScrapedDocument],
        sources: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Build unified, credibility-annotated evidence blocks for synthesis & verification."""
        doc_map = {d.url: d for d in docs}
        blocks: List[Dict[str, Any]] = []
        if sources:
            for idx, s in enumerate(sources, 1):
                url = s.get("url", "")
                doc = doc_map.get(url)
                text = doc.text_content if doc else s.get("snippet", "")
                blocks.append({
                    "index": idx,
                    "title": (doc.title if doc else s.get("title", "Unknown")) or url,
                    "url": url,
                    "credibility_score": s.get("credibility_score", 50),
                    "tier": s.get("credibility_tier", "Tier 3: General / Secondary"),
                    "text": text,
                })
        elif docs:
            for idx, doc in enumerate(docs, 1):
                assessment = self.credibility_scorer.assess(doc.url, doc.text_content, doc.char_count)
                blocks.append({
                    "index": idx,
                    "title": doc.title,
                    "url": doc.url,
                    "credibility_score": assessment.score,
                    "tier": assessment.tier,
                    "text": doc.text_content,
                })
        return blocks

    def _generate_search_queries(self, topic: str) -> List[str]:
        """Prompt LLM to break topic down into diverse search queries."""
        prompt = f"""
You are an expert investigative research director.
Given the research topic: "{topic}"
Formulate {self.config.max_queries_per_step} high-precision, diverse search engine queries.
Cover:
1. Core technical definition / state of the art.
2. Concrete benchmark numbers, metrics, or recent developments.
3. Critiques, limitations, controversies, or competitor comparisons.

Return ONLY a JSON list of query strings. Example:
["query 1", "query 2", "query 3"]
"""
        try:
            response = self._call_llm(prompt)
            queries = parse_json_list(response)
            if queries:
                return queries[:self.config.max_queries_per_step]
        except Exception as e:
            logger.debug(f"Error generating search queries: {e}")

        return [f"{topic} overview", f"{topic} latest benchmarks", f"{topic} challenges"]

    def _generate_followup_queries(self, topic: str, docs: List[ScrapedDocument]) -> List[str]:
        """Determine what data is still ambiguous and generate next targeted queries."""
        snippets = "\n\n".join([f"[{d.title}]: {d.text_content[:800]}" for d in docs[:5]])
        prompt = f"""
Research Topic: "{topic}"
We have collected initial documents containing the following excerpts:
{snippets}

Identify the most critical missing pieces of data, contradictions, or unanswered questions.
Generate 2 targeted search queries to resolve these specific gaps.

Return ONLY a JSON array of query strings. Example:
["specific query 1", "specific query 2"]
"""
        try:
            response = self._call_llm(prompt)
            queries = parse_json_list(response)
            if queries:
                return queries[:2]
        except Exception as e:
            logger.debug(f"Error generating follow-up queries: {e}")

        return [f"{topic} detailed analysis", f"{topic} case studies"]

    def _synthesize_report(
        self,
        topic: str,
        docs: List[ScrapedDocument],
        sources: List[Dict[str, Any]],
        hypotheses: Optional[List[Hypothesis]] = None,
    ) -> str:
        """
        Synthesizes an extensive, publication-grade research report.
        Feeds the rich multi-document context and grounded hypotheses to the LLM.
        """
        context_blocks = []
        if docs:
            for idx, doc in enumerate(docs, 1):
                context_blocks.append(
                    f"--- SOURCE [{idx}] ---\n"
                    f"Title: {doc.title}\n"
                    f"URL: {doc.url}\n"
                    f"Content:\n{doc.text_content}\n"
                )
        elif sources:
            # Fallback to search snippets if no full documents could be scraped
            for idx, s in enumerate(sources, 1):
                cred = s.get("credibility_score", "N/A")
                tier = s.get("credibility_tier", "")
                context_blocks.append(
                    f"--- SOURCE [{idx}] ---\n"
                    f"Title: {s.get('title', 'Unknown')}\n"
                    f"URL: {s.get('url', '')}\n"
                    f"Credibility: {cred}/100 ({tier})\n"
                    f"Content:\n{s.get('snippet', '')}\n"
                )
        else:
            context_blocks.append(
                f"[No external web sources could be scraped for '{topic}'. Synthesize an authoritative overview based on foundational technical principles.]"
            )

        full_context = "\n\n".join(context_blocks)
        if len(full_context) > 200000:
            full_context = full_context[:200000] + "\n\n...[Truncated context]..."

        hypotheses_section = ""
        if hypotheses:
            h_lines = [
                f"- {h.id} ({h.status}, confidence {h.confidence:.2f}, sources {h.supporting_sources}): "
                f"{h.statement} | Evidence: {h.evidence_summary} | Falsification: {h.falsification_criteria}"
                for h in hypotheses
            ]
            hypotheses_section = (
                "\nGENERATED TESTABLE HYPOTHESES (GROUNDED IN CREDIBLE SOURCES):\n"
                + "\n".join(h_lines)
                + "\n"
            )

        system_instruction = (
            "You are a world-class research scientist and principal technology analyst. "
            "Write comprehensive, rigorous, deeply technical research reports. "
            "Never use fluff, cliches, or shallow generalities. Use concrete figures, tables, and citations."
        )

        prompt = f"""
RESEARCH TOPIC: "{topic}"

BELOW IS THE VERIFIED RAW SOURCE MATERIAL CRAWLED FROM THE WEB:
{full_context}
{hypotheses_section}
TASK:
Write an authoritative, publication-ready research dossier addressing "{topic}".

STRUCTURE YOUR REPORT USING THE FOLLOWING SECTIONS:
1. Executive Summary (Key takeaways, core findings, bottom-line verdict)
2. Background & Context (Why this matters, historical evolution)
3. Technical Architecture & Deep Dive (Specific mechanisms, formulations, protocols)
4. Empirical Data & Comparative Analysis (Create clear Markdown tables comparing metrics, benchmarks, or approaches)
5. Testable Hypotheses & Evidence Evaluation (Evaluate the formulated hypotheses against supporting and counter-evidence)
6. Critical Challenges & Limitations (What are the bottlenecks, failures, or tradeoffs?)
7. Future Trajectory & Strategic Implications (Where is this heading over the next 2-5 years?)
8. Key Takeaways & Actionable Guidance

CITATION RULES:
- Use in-text numeric citations like [1], [2], [3] whenever citing specific facts, numbers, or claims.
- Prioritize higher-credibility primary and academic sources where available.
- At the end of the report, include a 'References' section matching the numbers to the URLs from the source material.

Ensure the report is thorough, highly informative, and reads like a premier institutional research paper.
"""
        return self._call_llm(prompt, system_instruction=system_instruction)
