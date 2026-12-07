# Electrical Sheet Resistance Mapping

A Python tool for converting spatial electrical sheet-resistance measurements from instrument `.dat` files into 2D resistance maps.

The tool reads measurement coordinates and resistance values, applies optional coordinate mirroring and rotation, interpolates the measurements over a circular sample area, and exports a publication-quality plot.

All routine settings are controlled through `config.yaml`; no command-line arguments are required.

## Features

- Reads instrument `.dat` files containing X/Y coordinates and resistance values.
- Supports decimal-comma numeric values (for example, `4,323066`).
- Mirrors coordinates about the X-axis, Y-axis, both axes, or not at all.
- Rotates coordinates around the sample origin.
- Interpolates measurements using SciPy (`linear`, `nearest`, or `cubic`).
- Supports logarithmic and linear colour scales.
- Separates insulating measurements from conductive measurements using a configurable threshold.
- Marks error or missing measurements.
- Displays the circular sample boundary, coordinate directions, axis arrows, and a scale bar.
- Saves the resulting map as a high-resolution PNG image.

## Repository structure

```text
electrical-sheet-resistance-mapping/
├── resistance_map.py
├── config.yaml
├── requirements.txt
├── README.md
├── .gitignore
└── raw-data/
    └── .gitkeep
```

Place your measurement files in `raw-data/`, or update `input_file` in `config.yaml` to point to another file.

## Requirements

- Python 3.9 or newer
- NumPy
- Matplotlib
- SciPy
- PyYAML

## Installation

Clone the repository:

```bash
git clone https://github.com/YOUR-USERNAME/electrical-sheet-resistance-mapping.git
cd electrical-sheet-resistance-mapping
```

Create and activate a virtual environment (recommended):

**Windows**

```bash
python -m venv .venv
.venv\Scripts\activate
```

**Linux / macOS**

```bash
python -m venv .venv
source .venv/bin/activate
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

## Input data

The script expects a `.dat` file that contains measurement rows with at least four comma-separated fields:

1. X coordinate
2. Y coordinate
3. Measured resistance value (or `error`)
4. Measurement flag

The first three fields are used to create the map. Rows that cannot be interpreted as numeric coordinate/value data are skipped. The parser also skips rows containing `End_Header`.

The parser supports decimal-comma values when the instrument file stores fields in a CSV-compatible format, such as quoted values:

```text
"1,250","-2,500","4,323066","OK"
```

Use a representative file exported by your instrument to confirm that its delimiter and quoting format match the parser's expectations.

## Configuration

Edit `config.yaml` before running the tool.

```yaml
# Input / Output
input_file: "raw-data/your_measurement.dat"
output_file: null

# Coordinate transformation
rotation_angle: 0
mirror_axis: x

# Sample properties
sample_diameter_mm: 50.8
insulator_limit: 10000000

# Scale bar
scale_length_mm: 5

# Data processing
log_scale: true
grid_size: 300
interpolation: "linear"

# Visualization
colormap: "viridis"
show_measurement_points: true
figure_size: [9, 9]

plot_title: "Sheet Resistance Map"
colorbar_label: "Sheet resistance (Ω/□)"

# Output quality
output_dpi: 300
```

### Configuration options

| Setting | Description |
|---|---|
| `input_file` | Input `.dat` file. Relative paths are resolved from the script directory. |
| `output_file` | Output image path. Set to `null` to save beside the input file. |
| `rotation_angle` | Coordinate rotation angle in degrees, applied after mirroring. |
| `mirror_axis` | Coordinate mirroring: `none`, `x`, `y`, or `both`. |
| `sample_diameter_mm` | Circular sample diameter in millimetres. |
| `insulator_limit` | Values at or above this threshold are marked as insulating and excluded from interpolation. |
| `scale_length_mm` | Length of the scale bar in millimetres. |
| `log_scale` | Use logarithmic colour normalization when `true`; linear normalization when `false`. |
| `grid_size` | Number of grid points along each interpolation dimension. |
| `interpolation` | SciPy interpolation method: `linear`, `nearest`, or `cubic`. |
| `colormap` | Matplotlib colormap name. |
| `show_measurement_points` | Overlay the original conductive measurement positions. |
| `figure_size` | Figure dimensions in inches, `[width, height]`. |
| `plot_title` | Plot title. |
| `colorbar_label` | Colour-bar label. |
| `output_dpi` | Export resolution in dots per inch. |

### Mirroring convention

The `mirror_axis` setting describes the axis about which the sample is reflected:

| Value | Coordinate transformation |
|---|---|
| `none` | No mirroring |
| `x` | Mirror about the X-axis: `(x, y) → (x, -y)` |
| `y` | Mirror about the Y-axis: `(x, y) → (-x, y)` |
| `both` | Mirror about both axes: `(x, y) → (-x, -y)` |

**Important:** Mirroring is applied first, followed by rotation. The transformation is performed around the coordinate origin `(0, 0)`. Check the result against a known asymmetric sample feature or the instrument's coordinate convention before interpreting the orientation.

### Rotation convention

Positive angles follow the standard mathematical convention: counter-clockwise rotation in the X-Y coordinate plane.

## Run the tool

After setting the input file and options in `config.yaml`, run:

```bash
python resistance_map.py
```

The output is saved automatically. If `output_file` is `null`, the image is written next to the input file using the name:

```text
your_measurement_resistance_map.png
```

## Interpretation notes

- Conductive points are finite, positive resistance values below `insulator_limit`.
- Insulating points are finite values greater than or equal to `insulator_limit`; they are displayed separately and are not included in interpolation.
- Rows with an `error` value are displayed as error/missing points when their coordinates can be parsed.
- Interpolation estimates values between measured positions; it does not create additional measurements.
- With `linear` or `cubic` interpolation, areas outside the convex hull of the measured points may remain blank.
- Logarithmic colour scaling is appropriate only for positive values.
- The colour-bar unit is configured by `colorbar_label`. Use `Ω/□` only when the instrument data represent sheet resistance; use `Ω` if the values are ordinary resistance.

## Limitations and assumptions

- The sample boundary is treated as a circle centred at `(0, 0)`.
- The coordinate transformations are centred at `(0, 0)`.
- The current parser uses Python's CSV reader with its default comma delimiter. Decimal-comma fields therefore need to be quoted in a CSV-compatible export.
- The tool assumes the first three columns contain X, Y, and resistance, respectively.
- The plotted interpolation is a visualization of the measured data and should not be treated as a replacement for the original measurements.

## Reproducibility

For reproducible figures, keep a copy of the exact `config.yaml` used for each analysis together with the original measurement file. Record any mirroring and rotation applied.

## License

No license has been specified for this repository yet. Add a `LICENSE` file before distributing the code under an open-source license.
