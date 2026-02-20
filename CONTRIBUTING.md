# Contributing to RootMapper

Thanks for helping improve RootMapper! Here's how to get started.

## Development Setup

```bash
git clone https://github.com/your-username/rootmapper.git
cd rootmapper
pip install -e ".[dev]"
cp .env.example .env
```

## Code Style

- **Formatter**: [Ruff](https://github.com/astral-sh/ruff) — `ruff check rootmapper/ tests/`
- **Type checking**: [mypy](https://mypy.readthedocs.io/) — `mypy rootmapper/`
- **Max line length**: 120 characters
- **Python**: 3.10+

## Testing

```bash
pytest tests/ -v
pytest tests/ --cov=rootmapper --cov-report=term-missing
```

All PRs must pass the existing test suite. Add tests for new functionality.

## Pull Requests

1. Fork the repo and create a feature branch
2. Write tests for new functionality
3. Ensure all tests pass: `pytest tests/ -v`
4. Run linting: `ruff check rootmapper/ tests/`
5. Submit a PR with a clear description
