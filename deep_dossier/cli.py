"""
Command-line interface for Deep Dossier with rich terminal styling.
"""

import os
import sys
import argparse
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from . import __version__
from .config import ResearchConfig, PROVIDER_ENV_VARS
from .agent import DeepResearchAgent
from .report import save_reports

console = Console()

BANNER = """[bold cyan]
   ___                  ___               _           
  / _ \\___ ___ ___     / _ \\___  ___ ___ (_)__ ____   
 / // / -_) -_) _ \\   / // / _ \\(_-<-_-'/ / -_) __/   
/____/\\__/\\__/ .__/  /____/\\___/___/___//_/\\__/_/      
            /_/                                        
[/bold cyan]
[dim]⚡ Autonomous Multi-Step Research Agent • Gemini | Claude | GPT | DeepSeek | Nemotron | Ollama[/dim]
"""


def run_doctor() -> int:
    """Run environment and connectivity diagnostics for Deep Dossier."""
    import platform
    import requests

    table = Table(title=f"Deep Dossier v{__version__} — System Diagnostics", border_style="cyan")
    table.add_column("Check", style="cyan", no_wrap=True)
    table.add_column("Status", style="white")
    table.add_column("Details", style="dim")

    table.add_row("Python Runtime", "[green]OK[/green]", platform.python_version())

    # Check configured API keys
    configured = [
        f"{prov} ({v})"
        for prov, vars_list in PROVIDER_ENV_VARS.items()
        for v in vars_list
        if os.getenv(v)
    ]
    if configured:
        table.add_row("LLM API Keys", "[green]FOUND[/green]", ", ".join(configured))
    else:
        table.add_row("LLM API Keys", "[yellow]NONE[/yellow]", "Set GEMINI_API_KEY / OPENAI_API_KEY or use Ollama")

    # Check local Ollama
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=2)
        if r.status_code == 200:
            models = [m.get("name") for m in r.json().get("models", [])[:3]]
            table.add_row("Local Ollama", "[green]ONLINE[/green]", ", ".join(models) or "Running")
        else:
            table.add_row("Local Ollama", "[yellow]OFFLINE[/yellow]", f"HTTP {r.status_code}")
    except Exception:
        table.add_row("Local Ollama", "[dim]NOT RUNNING[/dim]", "http://localhost:11434 unreachable")

    # Check arXiv API reachability
    try:
        r = requests.get("https://export.arxiv.org/api/query?search_query=all:ai&max_results=1", timeout=4)
        table.add_row("arXiv Connector", "[green]OK[/green]" if r.status_code == 200 else "[yellow]WARN[/yellow]", f"HTTP {r.status_code}")
    except Exception as e:
        table.add_row("arXiv Connector", "[yellow]UNREACHABLE[/yellow]", str(e)[:50])

    console.print(table)
    return 0


def main():
    parser = argparse.ArgumentParser(
        prog="deep-dossier",
        description="Deep Dossier — Autonomous multi-step deep research agent supporting Gemini, OpenAI, Anthropic, DeepSeek, and Ollama."
    )
    parser.add_argument("topic", nargs="?", help="The topic or research question to investigate.")
    parser.add_argument("--version", "-v", action="version", version=f"Deep Dossier v{__version__}")
    parser.add_argument("--depth", "-d", type=int, default=2, help="Research depth iterations (default: 2)")
    parser.add_argument("--breadth", "-b", type=int, default=4, help="Breadth per search step (default: 4)")
    parser.add_argument("--provider", "-p", type=str, default=None, help="LLM Provider: gemini, openai, anthropic, deepseek, nvidia, ollama, openrouter")
    parser.add_argument("--model", "-m", type=str, default=None, help="Model identifier (e.g. gemini-3-flash-preview, claude-3-5-sonnet, gpt-4o, etc.)")
    parser.add_argument("--output", "-o", type=str, default="./research_outputs", help="Output directory")
    parser.add_argument("--api-key", "-k", type=str, default=None, help="API Key override")
    parser.add_argument("--base-url", type=str, default=None, help="Custom API Base URL (for Ollama, vLLM, or self-hosted endpoints)")
    parser.add_argument("--sources", choices=["web", "academic", "all"], default="all", help="Search backends to query: web, academic (arXiv + Semantic Scholar), or all (default: all)")
    parser.add_argument("--min-credibility", type=int, default=0, help="Minimum source credibility score (0-100) required for synthesis (default: 0)")
    parser.add_argument("--local-dir", type=str, default=None, help="Local directory of PDFs/Markdown/text files to include in hybrid research")
    parser.add_argument("--no-cache", action="store_true", help="Disable SQLite search and document caching")
    parser.add_argument("--no-hypotheses", action="store_true", help="Disable grounded hypothesis generation")
    parser.add_argument("--no-verify", action="store_true", help="Disable adversarial claim verification pass")
    parser.add_argument("--no-html", action="store_true", help="Disable HTML report generation")

    args = parser.parse_args()

    console.print(BANNER)

    if args.topic and args.topic.strip().lower() == "doctor":
        sys.exit(run_doctor())

    topic = args.topic
    if not topic:
        try:
            topic = console.input("[bold yellow]Enter your research topic/question: [/bold yellow]").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[yellow]Research mission aborted.[/yellow]")
            sys.exit(0)

    if not topic:
        console.print("[red]Error: Research topic cannot be empty.[/red]")
        sys.exit(1)

    config = ResearchConfig(
        provider=args.provider,
        model=args.model,
        api_key=args.api_key,
        base_url=args.base_url,
        max_depth=args.depth,
        breadth=args.breadth,
        output_dir=Path(args.output),
        generate_html=not args.no_html,
        source_mode=args.sources,
        min_credibility=args.min_credibility,
        local_dir=Path(args.local_dir) if args.local_dir else None,
        use_cache=not args.no_cache,
        enable_hypotheses=not args.no_hypotheses,
        enable_verification=not args.no_verify,
    )

    try:
        config.validate()
    except ValueError as e:
        console.print(Panel(f"[bold red]Configuration Error:[/bold red]\n{str(e)}", border_style="red"))
        sys.exit(1)

    try:
        agent = DeepResearchAgent(config=config)
    except Exception as e:
        console.print(Panel(f"[bold red]Initialization Error:[/bold red]\n{str(e)}", border_style="red"))
        sys.exit(1)

    console.print(Panel(
        f"[bold white]Topic:[/bold white] {topic}\n"
        f"[bold white]Provider:[/bold white] {agent.llm.provider.upper()} | [bold white]Model:[/bold white] {agent.llm.model}\n"
        f"[bold white]Depth:[/bold white] {config.max_depth} | [bold white]Breadth:[/bold white] {config.breadth}",
        title="[bold green]Research Mission Activated[/bold green]",
        border_style="cyan"
    ))

    with console.status("[bold green]Agent orchestrating deep research...[/bold green]", spinner="dots") as status:
        def on_progress(msg: str):
            status.update(f"[bold cyan]{msg}[/bold cyan]")
            console.print(f"  [dim]•[/dim] {msg}")

        try:
            result = agent.research(topic=topic, on_progress=on_progress)
        except KeyboardInterrupt:
            console.print("\n[yellow]Mission interrupted by user.[/yellow]")
            sys.exit(130)
        except Exception as e:
            console.print(f"\n[bold red]Error during research execution:[/bold red] {e}")
            sys.exit(1)

    # Attach provider info for report template
    result["provider"] = agent.llm.provider

    # Save reports respecting configuration
    paths = save_reports(result, config.output_dir, result["slug"], config=config)

    # Output Summary Table
    table = Table(title="Generated Research Deliverables", border_style="green")
    table.add_column("Format", style="cyan", no_wrap=True)
    table.add_column("Location", style="white")

    if "markdown" in paths:
        table.add_row("Markdown (.md)", str(paths["markdown"].resolve()))
    if "html" in paths:
        table.add_row("Interactive HTML", str(paths["html"].resolve()))
    if "json" in paths:
        table.add_row("JSON Dossier", str(paths["json"].resolve()))

    console.print("\n")
    console.print(table)
    console.print(f"\n[bold green]✨ Research Complete![/bold green] Analyzed [bold]{result['document_count']}[/bold] sources ({result['total_chars_analyzed']:,} characters).")
    hyps = result.get("hypotheses") or []
    ver = result.get("verification")
    tel = result.get("telemetry") or {}
    if hyps or ver or tel:
        v_score = ver.get("overall_score", "N/A") if isinstance(ver, dict) else "N/A"
        elapsed = tel.get("elapsed_seconds", "?")
        tokens = tel.get("estimated_tokens", "?")
        hits = tel.get("cache_hits", 0)
        console.print(
            f"[dim]Hypotheses: {len(hyps)} | Verification: {v_score}/100 | "
            f"Time: {elapsed}s | Est. tokens: {tokens} | Cache hits: {hits}[/dim]"
        )
    if "html" in paths:
        console.print(f"To view HTML report in browser: [bold cyan]open {paths['html']}[/bold cyan]\n")


if __name__ == "__main__":
    main()
