# Contributing to Deep Dossier

Thank you for contributing to **Deep Dossier**!

## Development Setup

```bash
git clone https://github.com/shubhransh-gupta/deep-dossier.git
cd deep-dossier
uv venv && uv pip install -e ".[dev]"
```

## Running Tests

```bash
pytest -v --cov=deep_dossier
```

## Pull Request Guidelines

1. Branch off `main` using a descriptive prefix (`feat/...`, `fix/...`, `docs/...`).
2. Add unit tests for any new modules, search connectors, or CLI options.
3. Ensure all `pytest` checks pass before opening a Pull Request.
