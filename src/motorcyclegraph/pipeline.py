"""Utilities to clean GS-911 log data and prepare it for plotting."""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path
from typing import Iterable, Sequence

import matplotlib.pyplot as plt
import pandas as pd

# Columns to render by default once the dataset has been cleaned.
DEFAULT_PLOT_COLUMNS: Sequence[str] = (
    "engine_rpm",
    "throttle_valve_position_pct",
    "throttle_twist_grip_position_pct",
    "fuel_pressure_mbar",
    "lambda_control_factor_cylinder_1_2",
    "lambda_sensor_voltage_cylinder_1_2_mv",
)

KPH_TO_MPH = 0.621371


def _sanitize_column_name(name: str) -> str:
    """Convert raw column labels into machine-friendly snake_case."""

    replacements = {"°": "deg", "�": "deg", "%": "pct"}
    cleaned = name.strip()
    for old, new in replacements.items():
        cleaned = cleaned.replace(old, new)
    cleaned = re.sub(r"[^0-9a-zA-Z]+", "_", cleaned)
    cleaned = re.sub(r"__+", "_", cleaned).strip("_").lower()
    cleaned = re.sub(r"deg(?=[a-z0-9])", "deg_", cleaned)
    cleaned = cleaned.replace("km_h", "kph")
    return cleaned


def _load_raw_rows(path: Path) -> list[list[str]]:
    """Read the semicolon-separated export and strip metadata rows."""

    rows: list[list[str]] = []
    with path.open(encoding="utf-8", errors="replace", newline="") as handle:
        reader = csv.reader(handle, delimiter=";")
        for row in reader:
            if not row:
                continue
            row[0] = row[0].lstrip("\ufeff")
            # Skip comment lines (starting with # or ##)
            if row[0].startswith("#"):
                continue
            # Skip empty rows or rows with only empty cells
            if all(cell.strip() == "" for cell in row):
                continue
            # Skip rows that are just commas (like the first row in test2.csv)
            if all(cell.strip() == "" or cell.strip() == "," for cell in row):
                continue
            # Skip rows that contain only commas (single cell with commas)
            if len(row) == 1 and all(c == "," for c in row[0].strip()):
                continue
            # Strip trailing empty cells (caused by extra commas)
            while row and row[-1].strip() == "":
                row.pop()
            if row:  # Only add non-empty rows
                rows.append(row)
    if not rows:
        raise ValueError(f"No usable data found in {path}")
    return rows


def _build_dataframe(rows: list[list[str]]) -> pd.DataFrame:
    """Turn the cleaned CSV rows into a DataFrame with sanitised columns."""

    header, data_rows = rows[0], rows[1:]
    max_len = max(len(r) for r in data_rows)
    extra_count = max_len - len(header)
    columns = header + [f"unlabeled_{i+1}" for i in range(extra_count)]

    df = pd.DataFrame(data_rows, columns=columns)
    for column in df.columns:
        df[column] = df[column].map(lambda value: value.strip() if isinstance(value, str) else value)
        df[column] = df[column].replace("", pd.NA)

    rename_map: dict[str, str] = {_col: _sanitize_column_name(_col) for _col in df.columns}
    df = df.rename(columns=rename_map)

    # Polish a few awkward auto-generated labels.
    alias_map = {
        "engine_rpm_rpm": "engine_rpm",
        "air_temperature_deg_c": "air_temp_deg_c",
        "engine_temperature_deg_c": "engine_temp_deg_c",
        "unlabeled_1": "unlabeled_metric_1",
        "unlabeled_2": "unlabeled_metric_2",
    }
    df = df.rename(columns={old: new for old, new in alias_map.items() if old in df.columns})

    redundant = [col for col in df.columns if col.startswith("unlabeled_metric")]
    df = df.drop(columns=redundant, errors="ignore")
    return df


def load_raw_csv(path: Path) -> pd.DataFrame:
    """Convenience wrapper to read and structure the GS-911 CSV export."""

    rows = _load_raw_rows(path)
    return _build_dataframe(rows)


def clean_dataframe(
    df: pd.DataFrame,
    *,
    forward_fill_limit: int | None = None,
    forward_fill: bool = True,
) -> pd.DataFrame:
    """Normalise types, create helper columns, and optionally fill gaps."""

    if "time_ms" not in df:
        raise ValueError("Expected a 'time_ms' column after parsing; none found.")

    cleaned = df.copy()

    numeric_candidates = [col for col in cleaned.columns if col != "gear_position"]
    cleaned[numeric_candidates] = cleaned[numeric_candidates].apply(pd.to_numeric, errors="coerce")

    cleaned = cleaned.dropna(subset=["time_ms"])
    cleaned = cleaned.sort_values("time_ms").reset_index(drop=True)

    cleaned["time_s"] = cleaned["time_ms"] / 1000.0

    kph_columns = [col for col in cleaned.columns if col.endswith("_kph")]
    if kph_columns:
        for col in kph_columns:
            cleaned[col] = cleaned[col] * KPH_TO_MPH
        mph_rename = {col: col[:-4] + "_mph" for col in kph_columns}
        cleaned = cleaned.rename(columns=mph_rename)

    if "gear_position" in cleaned:
        cleaned["gear_position"] = cleaned["gear_position"].replace("", pd.NA).ffill()
        cleaned["gear_position_code"] = (
            cleaned["gear_position"]
            .replace({"N": 0})
            .apply(pd.to_numeric, errors="coerce")
        )

    if forward_fill:
        limit = None if forward_fill_limit is None or forward_fill_limit < 1 else forward_fill_limit
        numeric_columns = cleaned.select_dtypes(include="number").columns
        cleaned[numeric_columns] = cleaned[numeric_columns].ffill(limit=limit)

    return cleaned


def plot_signals(
    df: pd.DataFrame,
    columns: Iterable[str],
    *,
    output_path: Path,
    show: bool = False,
) -> None:
    """Draw time-series plots for the requested columns."""

    available = [col for col in columns if col in df.columns]
    if not available:
        raise ValueError("None of the requested columns are present in the DataFrame.")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(len(available), 1, sharex=True, figsize=(12, 2.8 * len(available)))

    if len(available) == 1:
        axes = [axes]  # normalise for single subplot

    for axis, column in zip(axes, available, strict=True):
        axis.plot(df["time_s"], df[column], linewidth=1.2)
        axis.set_ylabel(column.replace("_", " "))
        axis.grid(alpha=0.3, linestyle="--", linewidth=0.5)

    axes[-1].set_xlabel("time (s)")
    fig.tight_layout()
    fig.savefig(output_path, dpi=160)

    if show:
        plt.show()

    plt.close(fig)


def _select_plotly_columns(df: pd.DataFrame, requested: Iterable[str] | None) -> tuple[list[str], list[str]]:
    """Resolve which columns should appear in the Plotly export."""

    if requested:
        requested_list = [col.strip() for col in requested]
        available = [col for col in requested_list if col in df.columns]
        missing = [col for col in requested_list if col not in df.columns]
        return available, missing

    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    time_column = "time_s" if "time_s" in df.columns else "time_ms"
    available = [col for col in numeric_cols if col != time_column]
    return available, []


def build_plotly_figure(
    df: pd.DataFrame,
    columns: Iterable[str],
    *,
    title: str = "GS-911 Interactive Overview",
) -> "plotly.graph_objects.Figure":
    """Construct an interactive Plotly figure with stacked subplots."""

    try:
        from plotly.subplots import make_subplots
        import plotly.graph_objects as go
    except ImportError as exc:  # pragma: no cover - plotly optional
        raise RuntimeError(
            "Plotly is not installed. Install it with 'pip install plotly' to enable HTML export."
        ) from exc

    columns = list(columns)
    if not columns:
        raise ValueError("No columns provided for Plotly export.")

    time_column = "time_s" if "time_s" in df.columns else "time_ms"
    if time_column not in df.columns:
        raise ValueError("The dataset is missing a 'time_ms' or 'time_s' column required for Plotly export.")

    fig = make_subplots(
        rows=len(columns),
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.01,
        subplot_titles=[col.replace("_", " ") for col in columns],
    )

    x_values = df[time_column]
    for idx, column in enumerate(columns, start=1):
        fig.add_trace(
            go.Scatter(
                x=x_values,
                y=df[column],
                mode="lines",
                name=column,
                hovertemplate=f"time: %{{x}}<br>{column}: %{{y}}<extra></extra>",
            ),
            row=idx,
            col=1,
        )
        fig.update_yaxes(title_text=column.replace("_", " "), row=idx, col=1)

    fig.update_layout(
        title=title,
        height=max(400, 220 * len(columns)),
        hovermode="x unified",
        margin=dict(t=65, r=20, b=60, l=60),
        xaxis_title="time (s)" if time_column == "time_s" else "time (ms)",
    )

    return fig


def export_plotly_html(
    df: pd.DataFrame,
    columns: Iterable[str],
    output_path: Path,
    *,
    title: str = "GS-911 Interactive Overview",
) -> None:
    """Create an interactive Plotly HTML report for the provided columns."""

    fig = build_plotly_figure(df, columns, title=title)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(output_path, include_plotlyjs="cdn", full_html=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/raw/test2.csv"),
        help="Path to the raw GS-911 CSV export (relative paths resolve from the repo root).",
    )
    parser.add_argument(
        "--output-clean-csv",
        type=Path,
        default=Path("data/processed/gs911_cleaned.csv"),
        help="Where to write the cleaned dataset (CSV).",
    )
    parser.add_argument(
        "--forward-fill-limit",
        type=int,
        default=None,
        help="Max consecutive gaps to forward fill; default fills all gaps.",
    )
    parser.add_argument(
        "--no-forward-fill",
        action="store_true",
        help="Keep NaNs in place instead of forward filling.",
    )
    parser.add_argument(
        "--plot-columns",
        nargs="+",
        default=None,
        help="Column names to plot (sanitised form). Defaults to a curated list.",
    )
    parser.add_argument(
        "--plot-out",
        type=Path,
        default=Path("figures/gs911_overview.png"),
        help="Destination for the plot image.",
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="Display the plot interactively after saving.",
    )
    parser.add_argument(
        "--plotly-out",
        type=Path,
        default=None,
        help="Write an interactive HTML dashboard with Plotly to this path.",
    )
    parser.add_argument(
        "--plotly-columns",
        nargs="+",
        default=None,
        help="Columns to include in the Plotly export (defaults to all numeric metrics).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    apply_forward_fill = not args.no_forward_fill

    raw_df = load_raw_csv(args.input)
    cleaned_df = clean_dataframe(
        raw_df,
        forward_fill_limit=args.forward_fill_limit,
        forward_fill=apply_forward_fill,
    )

    args.output_clean_csv.parent.mkdir(parents=True, exist_ok=True)
    cleaned_df.to_csv(args.output_clean_csv, index=False)

    columns_to_plot = tuple(args.plot_columns) if args.plot_columns else DEFAULT_PLOT_COLUMNS
    try:
        plot_signals(cleaned_df, columns_to_plot, output_path=args.plot_out, show=args.show)
    except ValueError as exc:
        print(f"Skipping plot: {exc}")

    summary = cleaned_df.describe(include="all")
    summary_path = args.output_clean_csv.with_suffix(".summary.csv")
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(summary_path)
    print(f"Cleaned data saved to {args.output_clean_csv}")
    print(f"Column summary written to {summary_path}")
    print(f"Plot stored at {args.plot_out}")

    if args.plotly_out:
        columns, missing = _select_plotly_columns(cleaned_df, args.plotly_columns)
        if missing:
            print(f"Skipping missing Plotly columns: {', '.join(missing)}")

        try:
            export_plotly_html(cleaned_df, columns, args.plotly_out)
        except (RuntimeError, ValueError) as exc:
            print(f"Skipping Plotly export: {exc}")
        else:
            print(f"Interactive Plotly report stored at {args.plotly_out}")


if __name__ == "__main__":
    main()
