# ⚡ Deep Dossier — Master Launch & Omnichannel Marketing Kit

This kit provides ready-to-use launch copy, social posts, community threads, newsletter pitches, and marketplace submission templates to promote **Deep Dossier** across GitHub, Product Hunt, X (Twitter), Hacker News, LinkedIn, Reddit, and developer communities.

---

## 📌 Executive Positioning & Elevator Pitch

- **The Hook:** Stop paying \$200/month for proprietary deep research subscriptions.
- **The Solution:** Deep Dossier is a 100% open-source, local-first multi-step research agent that autonomously decomposes prompts, recursively crawls dozens of web pages and PDF papers in parallel, fills knowledge gaps, and produces executive-grade HTML, Markdown, and JSON intelligence dossiers with verified in-text citations.
- **Key Differentiators:**
  1. **Universal Model Support:** Bring your own API key (Gemini, Claude 3.5/3.7, GPT-4o, DeepSeek-V3, NVIDIA Nemotron) or run **100% private & offline** with local Ollama (`llama3.2`, `qwen2.5`) or vLLM.
  2. **Zero-Cost Web Search:** Built-in DuckDuckGo integration requiring **zero search API keys** (no Serper, Tavily, or Google Custom Search setup needed).
  3. **Multi-Format Deliverables:** Exports formatted Markdown, raw JSON dossiers, and responsive dark-mode interactive HTML reports with clickable citation cards.
  4. **Reusable GitHub Action (`shubhransh-gupta/deep-dossier@v1`):** Drop automated research into any repository's CI/CD pipeline.
  5. **Instant One-Line Install:** `pip install deep-dossier`

---

## 1. Product Hunt Launch Kit

### Core Details
- **Product Name:** Deep Dossier
- **Tagline:** Open-Source Autonomous Deep Research Agent (Local & Cloud)
- **Topics:** Developer Tools, Artificial Intelligence, Open Source, Productivity, Tech
- **Repository URL:** `https://github.com/shubhransh-gupta/deep-dossier`
- **Documentation URL:** `https://agent-docs-coral.vercel.app`
- **PyPI URL:** `https://pypi.org/project/deep-dossier/`

### Short Description (60 characters)
Open-source multi-step deep research agent with citations.

### Medium Description (260 characters)
Deep Dossier is an open-source alternative to $200/mo deep research tools. It recursively crawls dozens of primary web sources in parallel, fills information gaps, and compiles publication-grade HTML, Markdown, and JSON dossiers with in-text citations.

### Maker's First Comment (Pin to Top)
> Hey Product Hunt! 👋
> 
> I built **Deep Dossier** because frontier AI labs are locking autonomous multi-step deep research behind $200/month enterprise tiers.
> 
> For researchers, founders, students, and engineers, that’s an unnecessary barrier. We already have incredible models (Gemini 3, Claude 3.5/3.7, DeepSeek-V3, GPT-4o) and powerful local models (Llama 3.2, Qwen 2.5 via Ollama). What was missing was an open-source, reproducible orchestrator that conducts true multi-hop investigative research without charging monthly fees or requiring 5 different API subscriptions.
> 
> **How Deep Dossier Works:**
> 1. 🎯 **Phase 1: Hypothesis Decomposition:** Takes your complex question and generates 3-4 diverse investigative search angles (technical architecture, benchmark data, criticisms, tradeoffs).
> 2. 🕷️ **Phase 2: Recursive Deep Crawl:** Fetches dozens of primary web pages and technical PDF whitepapers concurrently. It cleans boilerplate, reads the text, detects unanswered knowledge gaps, and dynamically generates follow-up queries.
> 3. 📑 **Phase 3: Large-Context Synthesis:** Synthesizes an executive-grade dossier with structured sections, empirical comparison tables, and in-text numeric citations (`[1]`, `[2]`) mapped directly to verified source bibliography cards.
> 4. 🌐 **Zero Search Keys Required:** Uses DuckDuckGo out of the box with zero external search API fees.
> 5. 🔒 **100% Private & Local Mode:** Point `--base-url http://localhost:11434/v1` to Ollama and conduct confidential research that never leaves your machine.
> 
> Deep Dossier is 100% free and open-source under the MIT license. You can install it right now:
> ```bash
> pip install deep-dossier
> deep-dossier "Solid-state battery commercial readiness in 2026"
> ```
> 
> Or automate weekly market intelligence in your GitHub repository via `uses: shubhransh-gupta/deep-dossier@v1`.
> 
> I'd love your feedback, feature ideas, and reports on what topics you’re investigating! 🚀

---

## 2. Hacker News: Show HN

### Post Title
```text
Show HN: Deep Dossier – Open-source autonomous deep research agent (Local + Cloud)
```

### Post Body
```text
Hi HN,

Proprietary deep research tools are currently locked behind $200/month subscriptions or expensive managed APIs. I built Deep Dossier as an open-source, local-first alternative that you can run straight from your terminal or CI/CD pipeline.

GitHub: https://github.com/shubhransh-gupta/deep-dossier
PyPI: https://pypi.org/project/deep-dossier/ (pip install deep-dossier)
Docs: https://agent-docs-coral.vercel.app

What it does:
Given a complex research topic (e.g., "Compare LFP vs NMC battery degradation in commercial fleet EVs"), Deep Dossier:
1. Decomposes the prompt into multi-angle investigative search queries.
2. Performs zero-config search via DuckDuckGo (no Serper, Bing, or Google Search keys required).
3. Concurrently scrapes primary sources and technical PDFs in parallel, stripping scripts, navigation, and ads.
4. Performs an empirical gap-analysis pass: after reading initial sources, it discovers missing data points or contradictions and executes recursive follow-up searches.
5. Feeds the aggregated context to large-context LLMs and generates:
   - A structured Markdown research paper
   - An interactive, responsive dark-mode HTML dossier with styled source citation cards
   - A machine-readable JSON dossier

Universal Provider Support:
- Google Gemini (Gemini 3 Flash, 3.8 Flash, 2.5 Flash)
- Anthropic Claude (Claude 3.5 Sonnet, Claude 3.7 Sonnet)
- OpenAI (GPT-4o, o1, o3-mini)
- DeepSeek (deepseek-chat, deepseek-reasoner)
- Local Ollama / vLLM (Llama 3.2, Mistral, Qwen 2.5) via `--base-url http://localhost:11434/v1`

Everything runs locally or in GitHub Actions via our composite action (`uses: shubhransh-gupta/deep-dossier@v1`). The project is MIT-licensed, has 37 automated tests, and has zero tracking.

I’d love to hear your feedback on the crawling pipeline, synthesis prompt heuristics, and what research sources (arXiv, Semantic Scholar) we should add next!
```

---

## 3. X (Twitter) Mega Launch Thread

### Tweet 1 (Hook + Banner)
> Proprietary AI labs want \$200/month for "Deep Research".
> 
> Today, I'm open-sourcing Deep Dossier: an autonomous multi-step research agent you can run for free from your terminal or GitHub Actions.
> 
> ⚡ Recursive crawling
> ⚡ In-text verified citations
> ⚡ Gemini, Claude, GPT, DeepSeek, or 100% local Ollama
> 
> Thread & demo 👇 🧵
> [Attach: assets/banner.svg]

### Tweet 2 (The Core Problem)
> Standard LLM search is shallow:
> It runs 1 search, skims snippets, and gives you high-level summaries with hallucinated URLs.
> 
> Real technical or market research requires:
> • Multi-hop query decomposition
> • Full-text page & PDF crawling
> • Gap analysis to find missing data
> • Verified in-text citations

### Tweet 3 (How Deep Dossier Works)
> Deep Dossier executes in 3 recursive phases:
> 
> 1️⃣ Phase 1 (Planning): Breaks your topic into technical, benchmark, and counter-argument angles.
> 2️⃣ Phase 2 (Crawl): Scrapes dozens of primary sources & PDFs in parallel with zero-cost DuckDuckGo search.
> 3️⃣ Phase 3 (Synthesis): Compiles a publication-grade dossier.

### Tweet 4 (Deliverables Showcase)
> Deep Dossier doesn't just print text to the terminal.
> 
> It exports:
> 📄 Complete Markdown dossier (`.md`)
> 🌐 Executive dark-mode interactive HTML report with citation cards (`.html`)
> 📦 Machine-readable JSON intelligence dossier (`.json`)
> 
> Every claim links directly to `[1]`, `[2]` source references.

### Tweet 5 (100% Private with Ollama)
> Have confidential technical IP or private market analysis?
> 
> You don't have to send queries to cloud APIs.
> 
> Run Deep Dossier completely offline with local Ollama:
> ```bash
> deep-dossier "Internal microservice audit" \
>   --base-url http://localhost:11434/v1 \
>   --model llama3.2
> ```
> Zero telemetry. Zero data leakage.

### Tweet 6 (GitHub Action Automation)
> You can also automate recurring research in your repo’s CI/CD.
> 
> Drop this into `.github/workflows/research.yml`:
> ```yaml
> - uses: shubhransh-gupta/deep-dossier@v1
>   with:
>     topic: 'Weekly competitor & AI framework updates'
>     api-key: ${{ secrets.GEMINI_API_KEY }}
> ```
> Run weekly on a cron and get fresh intelligence dossiers pushed to your artifacts!

### Tweet 7 (Quick Install & Links)
> Deep Dossier is 100% open-source under MIT.
> 
> 📦 PyPI: `pip install deep-dossier`
> ⭐ GitHub: https://github.com/shubhransh-gupta/deep-dossier
> 📖 Docs: https://agent-docs-coral.vercel.app
> 
> Star the repo on GitHub, give it a spin, and let me know what you build with it! 🚀

---

## 4. LinkedIn Post

### Post Copy
```text
Why pay $200/month for proprietary deep research when you can run it open-source from your terminal?

Today, I’m excited to release Deep Dossier — an autonomous multi-step research agent designed for engineers, researchers, and technical analysts.

Most AI search tools perform a single query, read brief search snippets, and output generic bullet points. Deep Dossier mimics an investigative research team:

1. Decomposes complex topics into distinct investigative angles (architecture, empirical metrics, limitations, competitive tradeoffs).
2. Recursively crawls dozens of primary web pages and technical PDF whitepapers in parallel.
3. Performs automated gap analysis: it analyzes what information is still missing or contradictory, then triggers targeted follow-up queries.
4. Synthesizes an authoritative dossier formatted with empirical tables, bottom-line takeaways, and in-text numeric citations mapped directly to source cards.

Key Highlights:
- Universal Provider Flexibility: Supports Google Gemini, Anthropic Claude, OpenAI, DeepSeek, and NVIDIA Nemotron.
- 100% Local Confidential Mode: Supports local inference via Ollama or vLLM (Llama 3.2, Qwen 2.5) for confidential enterprise investigations with zero cloud data leakage.
- Zero External Search Fees: Built-in DuckDuckGo search requires zero Google/Serper API keys.
- CI/CD Automation: Available as a reusable GitHub Action (shubhransh-gupta/deep-dossier@v1) for automated recurring market intelligence.

Deep Dossier is 100% open-source under the MIT license:
- Install: pip install deep-dossier
- GitHub: https://github.com/shubhransh-gupta/deep-dossier
- Docs: https://agent-docs-coral.vercel.app

I’d love to hear how your team approaches autonomous market and technical research! What features or data connectors would you like to see next?

#ArtificialIntelligence #OpenSource #MachineLearning #DeepResearch #Python #AIAgents #DeveloperTools
```

---

## 5. Reddit Posts

### Post A: r/LocalLLaMA
**Title:**
```text
I built an open-source Deep Research agent that runs 100% locally with Ollama (Llama 3.2 / Qwen 2.5) – zero search keys, zero cloud leaks
```

**Content:**
```text
Hey r/LocalLLaMA,

With OpenAI and other frontier labs charging $200/month for "Deep Research", I wanted a completely private, local-first alternative that doesn't leak research topics, IP, or confidential questions to cloud providers.

I created Deep Dossier: https://github.com/shubhransh-gupta/deep-dossier

How it works with local models:
1. Point it to your local Ollama instance:
   `deep-dossier "Local embedding latency benchmarks" --base-url http://localhost:11434/v1 --model llama3.2`
2. It breaks the question into 3-4 diverse search queries.
3. It performs concurrent web searches via DuckDuckGo (no Serper, Bing, or Google API keys required).
4. Concurrently scrapes and cleans dozens of primary web articles and PDF whitepapers using a thread pool.
5. Analyzes initial findings for gaps/contradictions and runs follow-up queries.
6. Feeds the cleaned context to your local model to synthesize an executive Markdown, JSON, and self-contained dark-mode HTML report with in-text numeric citations.

Features:
- Works with Ollama, vLLM, LM Studio, or cloud endpoints (Gemini, Claude, GPT, DeepSeek).
- Clean separation of concerns (SearchEngine, WebCrawler, UnifiedLLM, DeepResearchAgent, ReportGenerator).
- Includes 37 unit and integration tests.
- 100% MIT licensed.

PyPI package: `pip install deep-dossier`
GitHub: https://github.com/shubhransh-gupta/deep-dossier

Feedback, bug reports, and PRs are welcome!
```

---

### Post B: r/Python
**Title:**
```text
Deep Dossier – Open-source autonomous multi-step research agent with concurrent crawling and citation generation
```

**Content:**
```text
Hey r/Python,

I recently open-sourced Deep Dossier, a multi-step research agent that automates recursive web discovery and synthesis.

Code: https://github.com/shubhransh-gupta/deep-dossier
PyPI: https://pypi.org/project/deep-dossier/ (pip install deep-dossier)

Technical details under the hood:
- **Crawler:** Parallel `ThreadPoolExecutor` crawling with `requests.Session` connection pooling (`HTTPAdapter` with custom retries and backoff). HTML content extraction uses BeautifulSoup with text-density scoring to extract main articles while stripping navigation, footers, and scripts.
- **Search:** Zero-config DuckDuckGo search integration with automatic HTML fallback and `uddg` redirect unquoting.
- **LLM Abstraction:** Lightweight, unified multi-provider client supporting Google GenAI SDK, Anthropic Messages API (with thinking block handling), and OpenAI-compatible completions.
- **Report Engine:** Markdown parser with table and TOC extensions, emitting self-contained responsive HTML with modern CSS variable dark themes.
- **Testing:** 37 automated tests with 76% test coverage (`pytest`, `pytest-cov`).

Check it out and let me know your thoughts!
```

---

## 6. Newsletter Pitch Kit

Send to:
- **TLDR AI** (`dan@tldr.tech`)
- **The Rundown AI** (`rowan@therundown.ai`)
- **Ben's Bites** (`ben@bensbites.co`)
- **Hacker Newsletter** (`kale@hackernewsletter.com`)
- **Console.dev** (`submissions@console.dev`)

### Subject
```text
Project for consideration: Deep Dossier — Open-Source Autonomous Deep Research Agent
```

### Body
```text
Hi [Editor Name],

I love your newsletter and wanted to share a new open-source developer project that your readers might find valuable.

Deep Dossier is an open-source, local-first alternative to $200/month deep research subscriptions. It allows developers and researchers to conduct autonomous multi-hop research from their terminal or CI/CD pipelines.

Key points:
- Autonomous Multi-Step Pipeline: Generates investigative angles, crawls dozens of web pages and technical PDFs in parallel, fills knowledge gaps, and produces publication-grade dossiers with verified in-text citations.
- Universal Model Support: Works with Google Gemini, Anthropic Claude, OpenAI, DeepSeek, or 100% locally and privately with Ollama / vLLM.
- Zero-Cost Search: Built-in DuckDuckGo integration requiring no Google or Serper API keys.
- Open Source (MIT) with a 37-test test suite and GitHub Action automation.

GitHub: https://github.com/shubhransh-gupta/deep-dossier
PyPI: https://pypi.org/project/deep-dossier/
Docs: https://agent-docs-coral.vercel.app

Thanks for considering it, and keep up the great work!

Best regards,
Shubhransh Gupta
```

---

## 7. Awesome-Lists Submissions

Submit PRs to these curated GitHub repositories:

1. **`e2b-dev/awesome-ai-agents`**:
   - Section: *Research & Autonomous Web Search Agents*
   - Entry: `[Deep Dossier](https://github.com/shubhransh-gupta/deep-dossier) - Open-source autonomous multi-step research agent supporting Gemini, Claude, GPT, DeepSeek, and local Ollama.`

2. **`vinta/awesome-python`**:
   - Section: *Natural Language Processing / Web Scraping*
   - Entry: `[Deep Dossier](https://github.com/shubhransh-gupta/deep-dossier) - Recursive web crawler and autonomous research agent with in-text citation synthesis.`

3. **`google-gemini/cookbook` & `awesome-gemini`**:
   - Section: *Agents & Deep Research*
   - Entry: `[Deep Dossier](https://github.com/shubhransh-gupta/deep-dossier) - Multi-step investigative research agent powered by Gemini 3 Flash and universal model fallbacks.`

---

## 8. Launch Day Execution Checklist

- [ ] **GitHub Repo:** Ensure banner (`assets/banner.svg`) is featured at the top of `README.md`.
- [ ] **PyPI:** Confirm `pip install deep-dossier==1.0.2` installs and runs cleanly.
- [ ] **Product Hunt:** Post Product Hunt launch page with maker comment.
- [ ] **X (Twitter):** Publish 7-tweet launch thread with `assets/banner.svg`.
- [ ] **Hacker News:** Submit `Show HN: Deep Dossier` on Tuesday/Wednesday morning (9:00 AM ET / 1:00 PM UTC).
- [ ] **Reddit:** Post tailored submissions to `r/LocalLLaMA`, `r/Python`, and `r/MachineLearning`.
- [ ] **LinkedIn:** Post thought leadership article on deep research commoditization.
- [ ] **Newsletters:** Submit pitch emails to TLDR AI, The Rundown, and Ben's Bites.
