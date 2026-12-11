"""
Configuration settings and environment management for Deep Dossier.
"""

import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional, List, Dict


def load_env_file(dotenv_path: Optional[str] = None):
    """Simple robust .env loader that checks local and ancestor directories."""
    paths_to_check = [dotenv_path] if dotenv_path else []
    
    # Check current directory and parents up to 3 levels
    curr = Path.cwd()
    for _ in range(3):
        paths_to_check.append(curr / ".env.local")
        paths_to_check.append(curr / ".env")
        if curr.parent == curr:
            break
        curr = curr.parent

    paths_to_check.append(Path.home() / ".config" / "deep-dossier" / ".env")

    loaded_any = False
    for p in paths_to_check:
        if p and Path(p).is_file():
            try:
                with open(p, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith("#") or "=" not in line:
                            continue
                        k, v = line.split("=", 1)
                        k = k.strip()
                        v = v.strip().strip("'\"")
                        if k and k not in os.environ:
                            os.environ[k] = v
                loaded_any = True
            except Exception:
                pass


load_env_file()


PROVIDER_ENV_VARS: Dict[str, List[str]] = {
    "gemini": ["GEMINI_API_KEY", "GOOGLE_API_KEY"],
    "openai": ["OPENAI_API_KEY"],
    "anthropic": ["ANTHROPIC_API_KEY"],
    "openrouter": ["OPENROUTER_API_KEY"],
    "deepseek": ["DEEPSEEK_API_KEY"],
    "nvidia": ["NVIDIA_API_KEY"],
    "ollama": [],
}


@dataclass
class ResearchConfig:
    """Config options for the Deep Dossier Agent supporting multiple LLM providers."""
    provider: Optional[str] = None  # 'gemini', 'openai', 'anthropic', 'deepseek', 'nvidia', 'ollama', 'openrouter'
    model: Optional[str] = None
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    max_depth: int = 2
    breadth: int = 4
    max_queries_per_step: int = 3
    max_sources_to_scrape: int = 15
    timeout_seconds: int = 20
    user_agent: str = (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 (DeepDossier/1.2.0)"
    )
    output_dir: Path = field(default_factory=lambda: Path.cwd() / "research_outputs")
    generate_html: bool = True
    generate_markdown: bool = True
    generate_json: bool = True
    source_mode: str = "all"  # "web", "academic", or "all"
    min_credibility: int = 0  # Minimum credibility score (0-100) to include in synthesis
    enable_hypotheses: bool = True
    enable_verification: bool = True
    local_dir: Optional[Path] = None
    use_cache: bool = True
    cache_dir: Optional[Path] = None
    cache_ttl_seconds: int = 86400
    verbose: bool = True

    def validate(self):
        """Validates that credentials or base_url for the selected provider are available."""
        # Local Ollama or endpoints with custom base_url do not require an API key
        prov = (self.provider or "").lower().strip()
        if prov == "ollama" or self.base_url:
            return

        # If a specific provider was selected
        if prov in PROVIDER_ENV_VARS:
            req_vars = PROVIDER_ENV_VARS[prov]
            if not req_vars:  # No key required for this provider
                return
            has_key = bool(self.api_key) or any(os.getenv(v) for v in req_vars)
            if not has_key:
                vars_str = " or ".join(f"export {v}='...'" for v in req_vars)
                raise ValueError(
                    f"No API Key found for provider '{prov}'.\n"
                    f"Please specify --api-key or set: {vars_str}"
                )
            return

        # If provider is not explicitly set, verify at least one provider key exists
        all_candidate_keys = [self.api_key]
        for vars_list in PROVIDER_ENV_VARS.values():
            for v in vars_list:
                all_candidate_keys.append(os.getenv(v))

        if not any(all_candidate_keys):
            raise ValueError(
                "No API Key found.\n"
                "Please set one of the following environment variables:\n"
                "  • export GEMINI_API_KEY='...' (or GOOGLE_API_KEY)\n"
                "  • export OPENAI_API_KEY='...'\n"
                "  • export ANTHROPIC_API_KEY='...'\n"
                "  • export OPENROUTER_API_KEY='...'\n"
                "  • export DEEPSEEK_API_KEY='...'\n"
                "  • export NVIDIA_API_KEY='...'\n"
                "Or specify --api-key / --base-url (for local Ollama/vLLM) / --provider ollama."
            )
