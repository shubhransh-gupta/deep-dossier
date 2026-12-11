# Changelog

All notable changes to **Deep Dossier** are documented in this file.

## [1.2.0] - 2026-12-11
### Added
- **Built-in MCP Server (`deep-dossier-mcp`)**: Zero-dependency stdio JSON-RPC 2.0 MCP server exposing `deep_research` and `score_source_credibility` for Antigravity, Claude Desktop, Cursor, and Windsurf.
- **Hybrid Local + Web Research (`--local-dir`)**: Ingests local `.md`, `.txt`, `.pdf`, `.rst`, `.csv`, and `.json` files alongside live web & academic search.
- **Persistent SQLite Research Cache (`ResearchCache`, `--no-cache`)**: Caches search results and scraped pages with configurable TTL.
- **HTML Dossier 2.0**: Auto-generated Mermaid Evidence & Hypothesis Flow diagrams, interactive Credibility Tier filter buttons, and `@media print` executive PDF styling.
- **Diagnostics (`deep-dossier doctor`)**: Verifies Python runtime, API keys, local Ollama status, and arXiv connectivity.
- **Telemetry**: Tracks elapsed time, estimated tokens, and cache hits in CLI and JSON output.
- **Repo Templates & Examples**: Added `.github/ISSUE_TEMPLATE/`, PR template, `CONTRIBUTING.md`, and `examples/`.

## [1.1.0] - 2026-12-11
### Added
- **Source Credibility Scoring (`CredibilityScorer`)**: 0–100 scoring across Tier 1–4 domain authority, HTTPS, content depth, and DOI/arXiv markers (`--min-credibility`).
- **Academic Connectors**: Native **arXiv** Atom API and **Semantic Scholar** Graph API search (`--sources web|academic|all`).
- **Grounded Hypothesis Engine (`HypothesisEngine`)**: Generates testable, falsifiable hypotheses with confidence scores and falsification criteria (`--no-hypotheses`).
- **Adversarial Claim Verification (`ClaimVerifier`)**: Secondary critic pass auditing claims against primary sources (`--no-verify`).
- **CI Workflow**: Added `.github/workflows/ci.yml` across Python 3.11–3.13.

## [1.0.2] - 2026-11-29
### Fixed
- Resolved `requires-python >= 3.11` for `google-genai>=3.0.0` and added `markdown` / `pypdf` dependencies.
- Fixed `--base-url` endpoint normalization, `GOOGLE_API_KEY` support, and Ollama key validation.
- Improved HTML content extraction, DuckDuckGo redirect unquoting, and `action.yml` safety.
- Added 37-test automated test suite.
