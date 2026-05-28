# Contributing to AI-Powered ETL Copilot

## Development Setup

1. Fork and clone the repository
2. Follow [docs/setup_guide.md](docs/setup_guide.md) for local setup
3. Create a feature branch: `git checkout -b feature/your-feature-name`

## Code Style

- **Python**: Ruff for linting/formatting (`make lint`)
- **Line length**: 100 characters
- **Type hints**: Required on all new public functions
- **Docstrings**: Not required on private methods, encouraged on services/API endpoints

## Testing

All new features require tests. Run the full suite before submitting:

```bash
make test
```

Test file placement:
- `backend/tests/unit/` — pure logic, no I/O
- `backend/tests/integration/` — API endpoints, DB interaction (mocked external services)

## Pull Request Process

1. Ensure CI passes (lint + all tests)
2. Update `docs/api_spec.md` if adding/changing endpoints
3. Add your change to the relevant section in `README.md` if user-facing
4. Request review from a maintainer

## Branch Naming

| Prefix | Use |
|--------|-----|
| `feature/` | New features |
| `fix/` | Bug fixes |
| `docs/` | Documentation only |
| `refactor/` | Code restructuring |
| `test/` | Test additions/fixes |

## Commit Message Format

```
<type>(<scope>): <short summary>

[optional body]
```

Examples:
```
feat(prompts): add streaming response support for long SQL generation
fix(auth): correct refresh token expiry calculation
docs(api): add schema drift endpoint examples
```
