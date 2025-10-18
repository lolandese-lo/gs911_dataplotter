# Development Notes

## Environment
- Python 3.11+ recommended.
- Install dependencies via `pip install -r requirements.txt`.
- Use a virtual environment to keep the workspace isolated (`python -m venv .venv`).

## Code Style
- The codebase targets standard library type hints (`from __future__ import annotations`), so keep annotations up to date.
- Prefer smaller, composable functions when extending the pipeline.
- When adding dependencies, update both `requirements.txt` and the docs.

## Testing
- No automated tests ship yet. Suggested next steps:
  - Introduce lightweight smoke tests under `tests/` that exercise the CLI against fixture files in `data/raw/`.
  - Validate unit conversions and forward-fill behaviour with parametrised tests.

## Releasing
1. Update documentation (`README`, usage docs) with any new options.
2. Tag the repository with a semantic version (e.g., `v0.1.0`).
3. Publish a release summary describing data sources and compatibility.

## Suggested Enhancements
- CLI ergonomics: wrap argparse with `typer` or `click` for richer UX.
- Data cataloguing: generate a YAML manifest describing each input file.
- Analytics: surface derived metrics such as acceleration or lambda deltas.

