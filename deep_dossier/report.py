"""
Report generators for Markdown, interactive HTML, and JSON dossiers.
"""

import html as html_lib
import json
import re
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone


def save_reports(
    data: Dict[str, Any],
    output_dir: Path,
    slug: str,
    generate_markdown: bool = True,
    generate_html: bool = True,
    generate_json: bool = True,
    config: Optional[Any] = None,
) -> Dict[str, Path]:
    """Saves report in Markdown, HTML, and JSON formats according to configuration."""
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: Dict[str, Path] = {}

    if config is not None:
        generate_markdown = getattr(config, "generate_markdown", generate_markdown)
        generate_html = getattr(config, "generate_html", generate_html)
        generate_json = getattr(config, "generate_json", generate_json)

    # 1. Save Markdown
    if generate_markdown:
        md_path = output_dir / f"{slug}.md"
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(data.get("markdown_report", ""))
        paths["markdown"] = md_path

    # 2. Save JSON Dossier
    if generate_json:
        json_path = output_dir / f"{slug}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        paths["json"] = json_path

    # 3. Save Interactive HTML
    if generate_html:
        html_content = generate_html_report(data)
        html_path = output_dir / f"{slug}.html"
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_content)
        paths["html"] = html_path

    return paths


def _render_fallback_markdown(text: str) -> str:
    """Safe fallback renderer if markdown library is unavailable."""
    lines = []
    in_code_block = False
    for line in text.splitlines():
        if line.startswith("```"):
            in_code_block = not in_code_block
            lines.append("<pre><code>" if in_code_block else "</code></pre>")
            continue
        if in_code_block:
            lines.append(html_lib.escape(line))
            continue

        if line.startswith("### "):
            lines.append(f"<h3>{html_lib.escape(line[4:])}</h3>")
        elif line.startswith("## "):
            lines.append(f"<h2>{html_lib.escape(line[3:])}</h2>")
        elif line.startswith("# "):
            lines.append(f"<h1>{html_lib.escape(line[2:])}</h1>")
        elif line.startswith("- ") or line.startswith("* "):
            lines.append(f"<li>{html_lib.escape(line[2:])}</li>")
        elif line.strip():
            lines.append(f"<p>{html_lib.escape(line)}</p>")

    return "\n".join(lines)


def generate_evidence_mermaid(data: Dict[str, Any]) -> str:
    """Build a Mermaid flowchart mapping Topic -> Hypotheses -> Credible Sources -> Verification."""
    topic = str(data.get("topic", "Research Topic")).replace('"', "'")[:60]
    hypotheses = data.get("hypotheses") or []
    sources = data.get("sources") or []
    verification = data.get("verification")

    if not hypotheses and not sources:
        return ""

    lines = ["flowchart LR", f'    T["{topic}"]']

    for h in hypotheses[:5]:
        hid = re.sub(r"[^a-zA-Z0-9_]", "_", str(h.get("id", "H")))
        stmt = str(h.get("statement", ""))[:45].replace('"', "'")
        conf = int(float(h.get("confidence", 0.5)) * 100)
        lines.append(f'    {hid}["{hid}: {stmt}... ({conf}%)"]')
        lines.append(f"    T --> {hid}")
        for s_idx in (h.get("supporting_sources") or [])[:4]:
            lines.append(f"    {hid} --> S{s_idx}")

    for idx, s in enumerate(sources[:6], 1):
        stitle = str(s.get("title") or s.get("url", f"Source {idx}"))[:38].replace('"', "'")
        score = s.get("credibility_score")
        label = f"[{idx}] {stitle}" + (f" ({score}/100)" if score is not None else "")
        lines.append(f'    S{idx}["{label}"]')
        if not hypotheses:
            lines.append(f"    T --> S{idx}")

    if isinstance(verification, dict):
        v_score = verification.get("overall_score", 0)
        lines.append(f'    V["Adversarial Audit: {v_score}/100"]')
        lines.append("    T -.-> V")

    return "\n".join(lines)


def generate_html_report(data: Dict[str, Any]) -> str:
    """Generates an executive-grade HTML report with modern dark theme and responsive typography."""
    title = html_lib.escape(data.get("topic", "Research Report"))
    timestamp = data.get("timestamp", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"))
    sources: List[Dict[str, str]] = data.get("sources", [])
    markdown_content = data.get("markdown_report", "")
    provider_name = data.get("provider", "Gemini").title()

    # Markdown to HTML conversion with rich extensions
    try:
        import markdown
        rendered_body = markdown.markdown(
            markdown_content,
            extensions=["tables", "fenced_code", "toc", "sane_lists"]
        )
    except Exception:
        rendered_body = _render_fallback_markdown(markdown_content)

    sources_html = ""
    for idx, s in enumerate(sources, 1):
        url = html_lib.escape(s.get("url", "#"))
        stitle = html_lib.escape(s.get("title") or url)
        cred_score = s.get("credibility_score")
        cred_tier = html_lib.escape(str(s.get("credibility_tier", "")))
        tier_key = "all"
        if "Tier 1" in cred_tier:
            tier_key = "tier1"
        elif "Tier 2" in cred_tier:
            tier_key = "tier2"
        elif cred_tier:
            tier_key = "tier3"
        cred_badge = ""
        if cred_score is not None:
            cred_badge = f'<span class="cred-badge">Credibility: {cred_score}/100 &bull; {cred_tier}</span>'
        sources_html += f"""
        <div class="source-card" data-tier="{tier_key}">
            <span class="source-num">[{idx}]</span>
            <div class="source-info">
                <a href="{url}" target="_blank" rel="noopener noreferrer" class="source-title">{stitle}</a>
                <span class="source-url">{url}</span>
                {cred_badge}
            </div>
        </div>
        """

    hypotheses = data.get("hypotheses") or []
    hypotheses_html = ""
    if hypotheses:
        cards = []
        for h in hypotheses:
            hid = html_lib.escape(str(h.get("id", "H")))
            stmt = html_lib.escape(str(h.get("statement", "")))
            status = html_lib.escape(str(h.get("status", "inconclusive")).upper())
            conf = h.get("confidence", 0.5)
            ev = html_lib.escape(str(h.get("evidence_summary", "")))
            fals = html_lib.escape(str(h.get("falsification_criteria", "")))
            srcs = ", ".join(f"[{i}]" for i in h.get("supporting_sources", []))
            cards.append(f"""
            <div class="source-card" style="flex-direction:column;gap:0.5rem;">
                <div style="display:flex;justify-content:space-between;width:100%;align-items:center;">
                    <span class="source-num">{hid} &bull; {status}</span>
                    <span class="cred-badge">Confidence: {int(float(conf)*100)}% {('• Sources: ' + srcs) if srcs else ''}</span>
                </div>
                <div style="color:#ffffff;font-weight:600;">{stmt}</div>
                {f'<div style="color:#cbd5e1;font-size:0.9rem;"><strong>Evidence:</strong> {ev}</div>' if ev else ''}
                {f'<div style="color:var(--text-muted);font-size:0.85rem;"><strong>Falsification criteria:</strong> {fals}</div>' if fals else ''}
            </div>
            """)
        hypotheses_html = f"""
        <section class="sources-section">
            <h2>Testable Hypotheses &amp; Evidence Matrix ({len(hypotheses)})</h2>
            {''.join(cards)}
        </section>
        """

    verification = data.get("verification")
    verification_html = ""
    if isinstance(verification, dict):
        v_score = verification.get("overall_score", 0)
        v_summary = html_lib.escape(str(verification.get("summary", "")))
        v_verified = verification.get("verified_count", 0)
        v_disputed = verification.get("disputed_count", 0)
        v_unverified = verification.get("unverified_count", 0)
        checks_cards = []
        for c in verification.get("checks", []):
            c_claim = html_lib.escape(str(c.get("claim", "")))
            c_verdict = html_lib.escape(str(c.get("verdict", "unverified")).upper())
            c_notes = html_lib.escape(str(c.get("notes", "")))
            checks_cards.append(f"""
            <div class="source-card" style="flex-direction:column;gap:0.35rem;">
                <div style="display:flex;justify-content:space-between;width:100%;">
                    <span class="source-num">{c_verdict}</span>
                </div>
                <div style="color:#ffffff;font-size:0.95rem;">{c_claim}</div>
                {f'<div style="color:var(--text-muted);font-size:0.85rem;">{c_notes}</div>' if c_notes else ''}
            </div>
            """)
        verification_html = f"""
        <section class="sources-section">
            <h2>Adversarial Verification Audit (Score: {v_score}/100)</h2>
            <p style="color:var(--text-muted);margin-bottom:1rem;">
                Verified: {v_verified} &bull; Disputed: {v_disputed} &bull; Unverified: {v_unverified}
                {(' — ' + v_summary) if v_summary else ''}
            </p>
            {''.join(checks_cards)}
        </section>
        """

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} — Deep Dossier Intelligence Report</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg: #090d16;
            --surface: #111726;
            --surface-border: #1e293b;
            --primary: #38bdf8;
            --primary-glow: rgba(56, 189, 248, 0.15);
            --text-main: #f1f5f9;
            --text-muted: #94a3b8;
            --accent: #818cf8;
            --success: #34d399;
        }}
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
            background-color: var(--bg);
            color: var(--text-main);
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
            line-height: 1.7;
            padding: 2.5rem 1.5rem;
        }}
        .container {{
            max-width: 900px;
            margin: 0 auto;
        }}
        header {{
            border-bottom: 1px solid var(--surface-border);
            padding-bottom: 2rem;
            margin-bottom: 2.5rem;
        }}
        .badge {{
            display: inline-block;
            background: var(--primary-glow);
            color: var(--primary);
            border: 1px solid rgba(56, 189, 248, 0.3);
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            padding: 0.25rem 0.75rem;
            border-radius: 9999px;
            margin-bottom: 1rem;
        }}
        h1 {{
            font-size: 2.25rem;
            font-weight: 700;
            line-height: 1.25;
            color: #ffffff;
            margin-bottom: 0.75rem;
        }}
        .meta {{
            color: var(--text-muted);
            font-size: 0.875rem;
            display: flex;
            gap: 1.5rem;
            flex-wrap: wrap;
        }}
        .content {{
            background: var(--surface);
            border: 1px solid var(--surface-border);
            border-radius: 1rem;
            padding: 2.5rem;
            margin-bottom: 3rem;
            box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.3);
        }}
        .content h1 {{
            color: #ffffff;
            font-size: 1.75rem;
            margin-top: 2rem;
            margin-bottom: 1rem;
            border-bottom: 1px solid var(--surface-border);
            padding-bottom: 0.5rem;
        }}
        .content h2 {{
            color: #ffffff;
            font-size: 1.5rem;
            margin-top: 2rem;
            margin-bottom: 1rem;
            border-bottom: 1px solid var(--surface-border);
            padding-bottom: 0.5rem;
        }}
        .content h3 {{
            color: var(--primary);
            font-size: 1.2rem;
            margin-top: 1.5rem;
            margin-bottom: 0.75rem;
        }}
        .content p {{
            margin-bottom: 1.25rem;
            color: #cbd5e1;
            font-size: 1rem;
        }}
        .content ul, .content ol {{
            margin-left: 1.5rem;
            margin-bottom: 1.25rem;
            color: #cbd5e1;
        }}
        .content li {{ margin-bottom: 0.5rem; }}
        .content blockquote {{
            border-left: 4px solid var(--primary);
            padding-left: 1rem;
            margin: 1.5rem 0;
            color: var(--text-muted);
            font-style: italic;
        }}
        .content table {{
            width: 100%;
            border-collapse: collapse;
            margin: 1.5rem 0;
        }}
        .content th, .content td {{
            padding: 0.75rem 1rem;
            border: 1px solid var(--surface-border);
            text-align: left;
        }}
        .content th {{ background: #1e293b; color: #ffffff; }}
        code {{
            font-family: 'JetBrains Mono', monospace;
            background: #1e293b;
            color: #38bdf8;
            padding: 0.2rem 0.4rem;
            border-radius: 4px;
            font-size: 0.9em;
        }}
        pre code {{
            display: block;
            padding: 1rem;
            overflow-x: auto;
            border-radius: 0.5rem;
        }}
        .sources-section {{
            margin-top: 2rem;
        }}
        .sources-section h2 {{
            color: #ffffff;
            font-size: 1.5rem;
            margin-bottom: 1rem;
        }}
        .source-card {{
            background: var(--surface);
            border: 1px solid var(--surface-border);
            border-radius: 0.5rem;
            padding: 1rem 1.25rem;
            margin-bottom: 0.75rem;
            display: flex;
            align-items: flex-start;
            gap: 1rem;
            transition: border-color 0.2s ease;
        }}
        .source-card:hover {{
            border-color: var(--primary);
        }}
        .source-num {{
            color: var(--primary);
            font-weight: 600;
            font-family: 'JetBrains Mono', monospace;
        }}
        .source-title {{
            color: #ffffff;
            font-weight: 500;
            text-decoration: none;
            display: block;
            margin-bottom: 0.25rem;
        }}
        .source-title:hover {{
            text-decoration: underline;
            color: var(--primary);
        }}
        .source-url {{
            color: var(--text-muted);
            font-size: 0.8rem;
            word-break: break-all;
            display: block;
        }}
        .cred-badge {{
            display: inline-block;
            margin-top: 0.35rem;
            font-size: 0.75rem;
            color: var(--success);
            background: rgba(52, 211, 153, 0.1);
            border: 1px solid rgba(52, 211, 153, 0.25);
            padding: 0.15rem 0.55rem;
            border-radius: 9999px;
            font-family: 'JetBrains Mono', monospace;
        }}
        .toolbar {{
            display: flex;
            gap: 0.5rem;
            flex-wrap: wrap;
            margin: 1rem 0;
        }}
        .filter-btn, .print-btn {{
            background: var(--surface);
            color: var(--text-main);
            border: 1px solid var(--surface-border);
            padding: 0.35rem 0.75rem;
            border-radius: 0.4rem;
            cursor: pointer;
            font-size: 0.8rem;
            font-family: inherit;
        }}
        .filter-btn.active, .filter-btn:hover, .print-btn:hover {{
            border-color: var(--primary);
            color: var(--primary);
        }}
        .mermaid-box {{
            background: var(--surface);
            border: 1px solid var(--surface-border);
            border-radius: 1rem;
            padding: 1.5rem;
            margin-bottom: 2rem;
            overflow-x: auto;
        }}
        @media print {{
            body {{ background: #ffffff; color: #0f172a; padding: 1rem; }}
            .content, .source-card, .mermaid-box {{ background: #ffffff; border-color: #cbd5e1; box-shadow: none; }}
            .content p, .content li, h1, h2 {{ color: #0f172a !important; }}
            .toolbar, .print-btn {{ display: none !important; }}
        }}
        footer {{
            text-align: center;
            color: var(--text-muted);
            font-size: 0.875rem;
            margin-top: 3rem;
            border-top: 1px solid var(--surface-border);
            padding-top: 1.5rem;
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <span class="badge">Deep Dossier &bull; Autonomous Research Agent</span>
            <h1>{title}</h1>
            <div class="meta">
                <span>Generated: {timestamp}</span>
                <span>Sources verified: {len(sources)}</span>
                <span>Synthesized via: {provider_name}</span>
                <button class="print-btn" onclick="window.print()">Print / Save PDF</button>
            </div>
        </header>

        {f'<section class="mermaid-box"><h2 style="margin-bottom:1rem;font-size:1.25rem;color:#ffffff;">Evidence &amp; Hypothesis Flow</h2><pre class="mermaid">{html_lib.escape(generate_evidence_mermaid(data))}</pre></section>' if generate_evidence_mermaid(data) else ''}

        <main class="content">
            {rendered_body}
        </main>

        {hypotheses_html}

        {verification_html}

        <section class="sources-section">
            <h2>Verified Citations & Bibliography ({len(sources)})</h2>
            <div class="toolbar">
                <button class="filter-btn active" onclick="filterSources('all', this)">All Sources</button>
                <button class="filter-btn" onclick="filterSources('tier1', this)">Tier 1 (Academic/Primary)</button>
                <button class="filter-btn" onclick="filterSources('tier2', this)">Tier 2 (Authoritative)</button>
                <button class="filter-btn" onclick="filterSources('tier3', this)">General Web</button>
            </div>
            {sources_html if sources_html else '<p style="color:var(--text-muted);">No external citations collected.</p>'}
        </section>

        <footer>
            Generated by <a href="https://github.com/shubhransh-gupta/deep-dossier" style="color:var(--primary);text-decoration:none;">Deep Dossier</a> &bull; Autonomous Multi-Step AI Agent
        </footer>
    </div>
    <script>
        function filterSources(tier, btn) {{
            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            if (btn) btn.classList.add('active');
            document.querySelectorAll('.sources-section .source-card[data-tier]').forEach(card => {{
                card.style.display = (tier === 'all' || card.dataset.tier === tier) ? 'flex' : 'none';
            }});
        }}
    </script>
    <script type="module">
        import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
        mermaid.initialize({{ startOnLoad: true, theme: 'dark' }});
    </script>
</body>
</html>
"""
    return html
