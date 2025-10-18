# motorcyclegraph

Utilities for cleaning BMW GS-911 diagnostic logs and turning them into quick visual summaries.

## Highlights
- Parse GS-911 CSV exports with aggressive header sanitising and data-type fixes.
- Fill intermittent gaps in the feed and derive helper metrics such as `time_s` and gear codes.
- Produce Matplotlib figures or optional Plotly dashboards for interactive exploration.

## Quick Start
1. Create a virtual environment (optional but recommended):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Run the pipeline against one of the bundled raw exports:
   ```powershell
   python src/motorcyclegraph/pipeline.py --input data/raw/test2.csv --plot-out figures/test2_overview.png --plotly-out figures/test2_interactive.html
   ```
   The cleaned dataset and column summary are written to `data/processed/` by default.

> ℹ️ You can also run `python -m motorcyclegraph.pipeline` after exporting `PYTHONPATH=src` (or installing the package in editable mode).

## Project Layout
```text
motorcyclegraph/
+-- README.md
+-- requirements.txt
+-- .gitignore
+-- data/
¦   +-- raw/               # Source GS-911 exports (kept under version control)
¦   +-- processed/         # Generated outputs; ignored except for .gitkeep
+-- docs/                  # Additional documentation (usage notes, data dictionary)
+-- figures/               # Example visualisations
+-- src/
    +-- motorcyclegraph/
        +-- __init__.py    # Package exports
        +-- __main__.py    # Allows `python -m motorcyclegraph`
        +-- pipeline.py    # Core cleaning + visualisation pipeline
```

## Data Notes
- `data/raw/test2.csv` is the lightweight sample used in unit testing during development.
- `data/raw/gs911_s1000rr_surge_issue.csv` contains the longer surge investigation log captured from a BMW S1000RR.
- Sanitised column names follow snake_case conventions and replace awkward symbols (see `docs/DATA-NOTES.md` for details).

## Documentation
- `docs/USAGE.md` walks through the CLI flags, output locations, and plotting options.
- `docs/DATA-NOTES.md` documents how raw GS-911 fields are transformed.
- `docs/DEVELOPMENT.md` summarises conventions for contributors and outlines future enhancements.

## Next Steps
- Add a license (`LICENSE` file) before publishing the repository.
- Wire up automated tests that exercise the pipeline against fixture CSV exports.
- Consider adding a thin command-line wrapper (e.g., via `typer` or `click`) if the CLI surface grows.

