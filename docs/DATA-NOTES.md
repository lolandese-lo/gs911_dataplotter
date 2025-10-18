# Data Notes

This project ships with two raw GS-911 exports in `data/raw/`:

- `test2.csv` – compact excerpt used during development and regression testing.
- `gs911_s1000rr_surge_issue.csv` – full-length capture from a BMW S1000RR used to diagnose a fuelling surge.

## Column Sanitisation

Raw GS-911 exports contain headers with mixed casing, units, and stray characters. The loader applies several transformations:

1. Replace percent symbols (`%`) with `_pct`.
2. Collapse repeated punctuation into a single underscore and convert to snake_case.
3. Normalise degree symbols (e.g., `°`, `Â°`) to `deg`.
4. Replace `km_h` suffixes with `kph` and create MPH variants once numeric data is available.
5. Drop empty or unlabeled columns that survive the import.

The resulting column names are stable for downstream analysis. Examples:

| Original Header | Sanitised Column |
| --- | --- |
| `Lambda Control Factor Cylinder 1/2` | `lambda_control_factor_cylinder_1_2` |
| `Throttle Valve Position [%]` | `throttle_valve_position_pct` |
| `Gear Position` | `gear_position` |
| `Vehicle Speed [km/h]` | `vehicle_speed_mph` (after unit conversion) |

## Derived Fields

- `time_s` – seconds elapsed, derived from `time_ms`.
- `gear_position_code` – numeric representation of the gear indicator where `N` is mapped to `0`.
- Forward-filled columns – numeric series optionally filled up to the configured limit while preserving leading gaps.

## Processed Outputs

Everything produced by the pipeline is written to `data/processed/` and ignored by version control (except for `.gitkeep`). This keeps generated artefacts out of the repository while preserving the folder layout.

## Data Privacy

The bundled CSVs are provided for demonstration. Replace them with your own exports before sharing the repository publicly if the logs contain sensitive identifiers.

