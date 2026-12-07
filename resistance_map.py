
import csv
import json
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

from matplotlib.patches import Circle
from matplotlib.colors import LogNorm
from scipy.interpolate import griddata
import yaml

# ============================================================
# CONFIGURATION
# ============================================================


BASE_DIR = Path(__file__).resolve().parent
CONFIG_FILE = BASE_DIR / "config.yaml"


def load_config():
    """Load settings from config.yaml."""

    if not CONFIG_FILE.exists():
        raise FileNotFoundError(
            f"Configuration file not found: {CONFIG_FILE}"
        )

    with CONFIG_FILE.open("r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    return config



# ============================================================
# DATA READING
# ============================================================

def parse_dat(filename):
    """Read instrument .dat file with decimal-comma values."""

    points = []

    with Path(filename).open(
        newline="",
        encoding="utf-8-sig"
    ) as f:

        for row in csv.reader(f):

            if not row or len(row) < 4 or "End_Header" in row:
                continue

            try:
                x = float(row[0].strip().replace(",", "."))
                y = float(row[1].strip().replace(",", "."))

                value = (
                    np.nan
                    if row[2].strip().lower() == "error"
                    else float(row[2].strip().replace(",", "."))
                )

                points.append((x, y, value))

            except ValueError:
                continue

    if not points:
        raise ValueError("No measurement points found.")

    return np.asarray(points, dtype=float)


# ============================================================
# COORDINATE TRANSFORMATIONS
# ============================================================

def mirror_coordinates(x, y, mirror_axis="none"):
    """
    Mirror sample coordinates.

    none : No mirroring
    x    : Mirror about X-axis (invert Y)
    y    : Mirror about Y-axis (invert X)
    both : Mirror about both axes
    """

    if mirror_axis == "x":
        y = -y

    elif mirror_axis == "y":
        x = -x

    elif mirror_axis == "both":
        x = -x
        y = -y

    elif mirror_axis != "none":
        raise ValueError(
            "mirror_axis must be none, x, y, or both."
        )

    return x, y


def rotate_coordinates(x, y, angle):
    """Rotate coordinates around the sample origin."""

    theta = np.radians(angle)

    xr = x * np.cos(theta) - y * np.sin(theta)
    yr = x * np.sin(theta) + y * np.cos(theta)

    return xr, yr


# ============================================================
# PLOTTING
# ============================================================

def plot_map(data, config, output):

    x, y, values = data.T

    # --------------------------------------------------------
    # Coordinate transformation
    # --------------------------------------------------------

    mirror_axis = config["mirror_axis"]
    angle = config["rotation_angle"]

    # Apply mirroring first
    x, y = mirror_coordinates(
        x, y, mirror_axis
    )

    # Apply rotation afterwards
    x, y = rotate_coordinates(
        x, y, angle
    )

    # --------------------------------------------------------
    # Measurement classification
    # --------------------------------------------------------

    valid = np.isfinite(values)

    conductive = (
        valid
        & (values > 0)
        & (values < config["insulator_limit"])
    )

    insulator = (
        valid
        & (values >= config["insulator_limit"])
    )

    errors = ~valid

    if conductive.sum() < 3:
        raise ValueError(
            "Not enough conductive measurements to generate map."
        )

    xc = x[conductive]
    yc = y[conductive]
    vc = values[conductive]

    diameter = config["sample_diameter_mm"]
    radius = diameter / 2

    # --------------------------------------------------------
    # Interpolation
    # --------------------------------------------------------

    grid_size = config["grid_size"]

    xi = np.linspace(-radius, radius, grid_size)
    yi = np.linspace(-radius, radius, grid_size)

    xx, yy = np.meshgrid(xi, yi)

    zz = griddata(
        (xc, yc),
        vc,
        (xx, yy),
        method=config["interpolation"],
    )

    # Mask outside circular sample
    mask = xx**2 + yy**2 > radius**2
    zz[mask] = np.nan

    # --------------------------------------------------------
    # Figure
    # --------------------------------------------------------

    fig, ax = plt.subplots(
        figsize=tuple(config["figure_size"])
    )

    log_scale = config["log_scale"]

    norm = None

    if log_scale:

        vmin = np.min(vc)
        vmax = np.max(vc)

        if vmin == vmax:
            vmax = vmin * 1.01

        norm = LogNorm(
            vmin=vmin,
            vmax=vmax,
        )

    # Interpolated map
    image = ax.pcolormesh(
        xx,
        yy,
        zz,
        shading="auto",
        cmap=config["colormap"],
        norm=norm,
        rasterized=True,
    )

    # Actual measurement positions
    if config["show_measurement_points"]:

        ax.scatter(
            xc,
            yc,
            c=vc,
            cmap=config["colormap"],
            norm=norm,
            edgecolors="white",
            linewidths=0.4,
            s=20,
            zorder=3,
        )

    # Insulating points
    if insulator.any():

        ax.scatter(
            x[insulator],
            y[insulator],
            marker="s",
            facecolors="none",
            edgecolors="red",
            s=35,
            linewidths=1,
            label="Insulating points",
            zorder=4,
        )

    # Error points
    if errors.any():

        ax.scatter(
            x[errors],
            y[errors],
            marker="x",
            color="red",
            s=35,
            label="Error / missing",
            zorder=4,
        )

    # --------------------------------------------------------
    # Sample boundary
    # --------------------------------------------------------

    ax.add_patch(
        Circle(
            (0, 0),
            radius,
            fill=False,
            edgecolor="black",
            linestyle="--",
            linewidth=1.5,
            zorder=5,
        )
    )

    # --------------------------------------------------------
    # Coordinate axes with four arrows
    # --------------------------------------------------------

    arrow_end = radius * 1.07

    arrow_style = dict(
        arrowstyle="-|>",
        color="black",
        linewidth=1.4,
        mutation_scale=15,
    )

    # +X
    ax.annotate(
        "",
        xy=(arrow_end, 0),
        xytext=(0, 0),
        arrowprops=arrow_style,
        zorder=6,
    )

    # -X
    ax.annotate(
        "",
        xy=(-arrow_end, 0),
        xytext=(0, 0),
        arrowprops=arrow_style,
        zorder=6,
    )

    # +Y
    ax.annotate(
        "",
        xy=(0, arrow_end),
        xytext=(0, 0),
        arrowprops=arrow_style,
        zorder=6,
    )

    # -Y
    ax.annotate(
        "",
        xy=(0, -arrow_end),
        xytext=(0, 0),
        arrowprops=arrow_style,
        zorder=6,
    )

    # Origin
    ax.scatter(
        0,
        0,
        color="black",
        s=15,
        zorder=7,
    )

    # --------------------------------------------------------
    # Direction labels
    # --------------------------------------------------------

    label_offset = radius * 1.13

    label_style = dict(
        fontsize=11,
        fontweight="bold",
        color="black",
        clip_on=False,
    )

    # X labels
    ax.text(
        label_offset,
        0,
        "+X",
        ha="left",
        va="center",
        **label_style,
    )

    ax.text(
        -label_offset,
        0,
        "-X",
        ha="right",
        va="center",
        **label_style,
    )

    # Y labels
    ax.text(
        0,
        label_offset,
        "+Y",
        ha="center",
        va="bottom",
        **label_style,
    )

    ax.text(
        0,
        -label_offset,
        "-Y",
        ha="center",
        va="top",
        **label_style,
    )

    # --------------------------------------------------------
    # Scale bar: centred below sample
    # --------------------------------------------------------

    scale_length = config["scale_length_mm"]

    if scale_length <= 0 or scale_length > diameter:
        raise ValueError(
            "Scale bar length must be positive and no larger "
            "than the sample diameter."
        )

    scale_y = -radius * 1.48
    scale_x = -scale_length / 2

    # Main scale bar
    ax.plot(
        [scale_x, scale_x + scale_length],
        [scale_y, scale_y],
        color="black",
        linewidth=3,
        solid_capstyle="butt",
        clip_on=False,
        zorder=6,
    )

    # End marks
    for xpos in (scale_x, scale_x + scale_length):

        ax.plot(
            [xpos, xpos],
            [scale_y - 0.7, scale_y + 0.7],
            color="black",
            linewidth=1.5,
            clip_on=False,
        )

    # Scale label
    ax.text(
        0,
        scale_y - radius * 0.06,
        f"{scale_length:g} mm",
        ha="center",
        va="top",
        fontsize=10,
        color="black",
        clip_on=False,
    )

    # --------------------------------------------------------
    # Final formatting
    # --------------------------------------------------------

    ax.set_aspect("equal", adjustable="box")

    # Remove rectangular frame and ticks
    ax.set_xticks([])
    ax.set_yticks([])

    for spine in ax.spines.values():
        spine.set_visible(False)

    ax.set_frame_on(False)

    # Space for direction labels and scale bar
    ax.set_xlim(
        -radius * 1.32,
        radius * 1.32,
    )

    ax.set_ylim(
        -radius * 1.75,
        radius * 1.32,
    )

    # Title
    ax.set_title(
        config["plot_title"],
        fontsize=13,
        pad=15,
    )

    # Colour bar
    cbar = fig.colorbar(
        image,
        ax=ax,
        shrink=0.75,
        pad=0.04,
    )

    cbar.set_label(
        config["colorbar_label"]
        + (" (Log scale)" if log_scale else ""),
        fontsize=11,
    )

    cbar.ax.tick_params(labelsize=9)

    # Legend
    handles, labels = ax.get_legend_handles_labels()

    if handles:
        ax.legend(
            handles,
            labels,
            loc="upper right",
            fontsize=9,
            frameon=True,
        )

    # Save figure
    fig.subplots_adjust(
        left=0.08,
        right=0.88,
        top=0.90,
        bottom=0.08,
    )

    output = Path(output)

    fig.savefig(
        output,
        dpi=config["output_dpi"],
        bbox_inches="tight",
        facecolor="white",
    )

    plt.close(fig)

    print(f"\nMap saved: {output}")
    print(f"Rotation: {angle} degrees")
    print(f"Mirror operation: {mirror_axis}")
    print(f"Total measurements: {len(data)}")
    print(f"Conductive points: {conductive.sum()}")
    print(f"Insulating points: {insulator.sum()}")
    print(f"Error points: {errors.sum()}")


# ============================================================
# MAIN
# ============================================================

def main():

    config = load_config()

    input_file = Path(config["input_file"])

    if not input_file.is_absolute():
        input_file = BASE_DIR / input_file

    if not input_file.exists():
        raise FileNotFoundError(
            f"Input data file not found: {input_file}"
        )

    output_file = config["output_file"]

    if output_file:
        output = Path(output_file)

        if not output.is_absolute():
            output = BASE_DIR / output

    else:
        output = input_file.with_name(
            f"{input_file.stem}_resistance_map.png"
        )

    data = parse_dat(input_file)

    plot_map(
        data,
        config,
        output,
    )


if __name__ == "__main__":
    main()
