"""
Built-in Model Context Protocol (MCP) stdio server for Deep Dossier.
Allows Antigravity, Claude Desktop, Cursor, and Windsurf to invoke Deep Dossier
tools directly over JSON-RPC 2.0.
"""

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import __version__
from .config import ResearchConfig
from .agent import DeepResearchAgent
from .credibility import CredibilityScorer
from .report import save_reports


TOOLS_SCHEMA: List[Dict[str, Any]] = [
    {
        "name": "deep_research",
        "description": (
            "Run an autonomous multi-step deep research mission with recursive web/academic "
            "crawling, credibility scoring, grounded hypothesis generation, and adversarial "
            "claim verification."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "Research topic or question."},
                "depth": {"type": "integer", "default": 2, "description": "Recursive search depth (1-3)."},
                "breadth": {"type": "integer", "default": 4, "description": "Sources per query."},
                "source_mode": {
                    "type": "string",
                    "enum": ["web", "academic", "all"],
                    "default": "all",
                    "description": "Search backends to query.",
                },
                "local_dir": {
                    "type": "string",
                    "description": "Optional local directory of PDFs/Markdown to include.",
                },
                "output_dir": {
                    "type": "string",
                    "default": "./research_outputs",
                    "description": "Directory to save .md, .html, and .json dossiers.",
                },
            },
            "required": ["topic"],
        },
    },
    {
        "name": "score_source_credibility",
        "description": "Evaluate the 0-100 credibility score and tier of a URL and optional text excerpt.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Source URL to evaluate."},
                "text_content": {"type": "string", "default": "", "description": "Optional text excerpt."},
            },
            "required": ["url"],
        },
    },
]


def handle_mcp_request(req: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Process a single JSON-RPC 2.0 MCP request and return a response dict (or None for notifications)."""
    method = req.get("method", "")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "deep-dossier", "version": __version__},
            },
        }

    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"tools": TOOLS_SCHEMA},
        }

    if method == "tools/call":
        tool_name = params.get("name")
        args = params.get("arguments") or {}
        try:
            text_out = _dispatch_tool(tool_name, args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": text_out}]},
            }
        except Exception as e:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "isError": True,
                    "content": [{"type": "text", "text": f"Tool error: {e}"}],
                },
            }

    if req_id is not None:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }
    return None


def _dispatch_tool(name: Optional[str], args: Dict[str, Any]) -> str:
    if name == "score_source_credibility":
        scorer = CredibilityScorer()
        res = scorer.assess(
            url=args["url"],
            text_content=args.get("text_content", ""),
        )
        return json.dumps(
            {
                "url": res.url,
                "domain": res.domain,
                "score": res.score,
                "tier": res.tier,
                "reasons": res.reasons,
            },
            indent=2,
        )

    if name == "deep_research":
        topic = args["topic"]
        output_dir = Path(args.get("output_dir", "./research_outputs"))
        config = ResearchConfig(
            max_depth=int(args.get("depth", 2)),
            breadth=int(args.get("breadth", 4)),
            source_mode=args.get("source_mode", "all"),
            local_dir=Path(args["local_dir"]) if args.get("local_dir") else None,
            output_dir=output_dir,
            verbose=False,
        )
        agent = DeepResearchAgent(config=config)
        result = agent.research(topic=topic)
        paths = save_reports(result, output_dir, result["slug"], config=config)
        summary = {
            "topic": result["topic"],
            "document_count": result["document_count"],
            "hypotheses": result.get("hypotheses", []),
            "verification": result.get("verification"),
            "saved_files": {k: str(v.resolve()) for k, v in paths.items()},
            "markdown_report": result["markdown_report"],
        }
        return json.dumps(summary, indent=2, ensure_ascii=False)

    raise ValueError(f"Unknown tool: {name}")


def main() -> None:
    """Run stdio JSON-RPC 2.0 MCP server loop."""
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue

        resp = handle_mcp_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
