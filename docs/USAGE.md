# Usage Guide

The `motorcyclegraph` package exposes a command line interface and a Python API. The CLI is the quickest way to convert GS-911 exports into cleaned datasets and plots.

## Command Line Basics

Run the tool from the repository root:

```powershell
python src/motorcyclegraph/pipeline.py --input data/raw/test2.csv
```

> If you prefer module syntax, export `PYTHONPATH=src` (or install the package) and run `python -m motorcyclegraph.pipeline`.

Important options:

| Flag | Description |
| --- | --- |
| `--input PATH` | Raw GS-911 CSV export (semicolon separated). Defaults to `data/raw/test2.csv`. |
| `--output-clean-csv PATH` | Destination for the cleaned dataset. Defaults to `data/processed/gs911_cleaned.csv`. Parent folders are created automatically. |
| `--forward-fill-limit N` | Maximum number of consecutive NaN slots to forward fill per column. Leave blank to fill all gaps. |
| `--no-forward-fill` | Skip forward filling entirely. Useful when you prefer to keep missing data explicit. |
| `--plot-columns COL ...` | Subset of sanitised column names to plot with Matplotlib. Defaults to a curated selection of engine metrics. |
| `--plot-out PATH` | PNG file that stores the Matplotlib chart grid. Defaults to `figures/gs911_overview.png`. |
| `--plotly-out PATH` | Optional Plotly HTML dashboard output. Requires the `plotly` dependency. |
| `--plotly-columns COL ...` | Override the metric list used in the Plotly dashboard. Defaults to all numeric fields. |
| `--show` | Display the Matplotlib figure interactively after saving it. |

Combine options to tailor the workflow:

```powershell
python src/motorcyclegraph/pipeline.py `
  --input data/raw/gs911_s1000rr_surge_issue.csv `
  --output-clean-csv data/processed/surge_cleaned.csv `
  --plot-columns engine_rpm throttle_valve_position_pct fuel_pressure_mbar `
  --plot-out figures/surge_overview.png `
  --plotly-out figures/surge_interactive.html
```

## Output Files

- **Cleaned CSV** – contains numeric casting, derived `time_s`, optional forward-filled gaps, and gear helper columns.
- **Summary CSV** – descriptive statistics stored alongside the cleaned CSV (`*.summary.csv`).
- **Matplotlib plot** – stacked time-series PNG for the selected metrics.
- **Plotly HTML** – interactive dashboard (optional, skipped unless `--plotly-out` is provided).

## Python API

Import the helpers to embed the pipeline inside larger analyses:

```python
from pathlib import Path
from motorcyclegraph import load_raw_csv, clean_dataframe

raw = load_raw_csv(Path("data/raw/test2.csv"))
cleaned = clean_dataframe(raw, forward_fill_limit=4)
```

The plotting functions are also exposed for programmatic use (`plot_signals`, `build_plotly_figure`, `export_plotly_html`).

## Troubleshooting

- The CLI expects UTF-8 encoded exports that use semicolons (`;`) as separators. The loader aggressively strips metadata rows, comment blocks, and corrupted delimiter rows.
- If Plotly is not installed, HTML export raises an informative error. Install via `pip install plotly` or remove the `--plotly-out` flag.
- The defaults assume you run commands from the project root so that relative paths resolve correctly.

