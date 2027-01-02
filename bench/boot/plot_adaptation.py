"""Render the 8 by 8 learned factor in two 1808 boot files. Requires matplotlib."""
import argparse
from pathlib import Path

from records import grids, read


def factor_grid(path):
    rows = [r for r in grids(*read(path)) if r[0] == "rpm_factor"]
    return ([r[2] for r in rows[::8]], [r[4] for r in rows[:8]],
            [[float(r[6]) for r in rows[i:i+8]] for i in range(0, 64, 8)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first")
    parser.add_argument("second")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.suffix.lower() != ".png":
        parser.error("Choose a new PNG filename")
    try:
        pair = [factor_grid(path) for path in (args.first, args.second)]
    except (OSError, ValueError) as error:
        parser.error(str(error))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

    navy = "#142f42"
    muted = "#455c6a"
    cmap = LinearSegmentedColormap.from_list("factor", ["#13539a", "#f0f4f6", "#a74408"], 257)
    limit = max(13, max(abs(v) for _, _, mat in pair for row in mat for v in row))
    norm = TwoSlopeNorm(vmin=-limit, vcenter=0, vmax=limit)
    fig = plt.figure(figsize=(14, 8), facecolor="white")
    fig.text(.05, .94, "59F.M3   /   HW303   /   1808-0MZ      •      EEPROM   0x178–0x1F7",
             color=muted, weight="bold", fontsize=11)
    fig.text(.05, .868, "Learned fuel factor by RPM and manifold pressure",
             weight="bold", fontsize=23, color=navy)
    fig.text(.05, .82, "Each cell shows the stored value’s percentage deviation from 40,000. "
             "Blue is below neutral. Orange is above.", fontsize=13, color=muted)
    for i, (rpm, pressure, mat) in enumerate(pair):
        left = .085 + i*.47
        values = [v for row in mat for v in row]
        fig.text(left, .745, f"ECU {i+1}", weight="bold", fontsize=16, color=navy)
        fig.text(left+.082, .745, f"{sum(x != 0 for x in values)} of 64 cells differ from neutral",
                 fontsize=12, color=muted)
        ax = fig.add_axes([left, .25, .39, .468])
        ax.imshow(mat, aspect="auto", interpolation="nearest", cmap=cmap, norm=norm)
        ax.set_xticks(range(8), pressure)
        ax.set_yticks(range(8), rpm)
        ax.tick_params(length=0, pad=7, labelsize=10, colors=muted)
        ax.set_ylabel("RPM", weight="bold", labelpad=10, color=navy)
        ax.set_xlabel("Selected MAP  ·  raw counts", weight="bold", labelpad=9, color=navy)
        for pos in range(7):
            ax.axhline(pos+.5, color="white", lw=1.5)
            ax.axvline(pos+.5, color="white", lw=1.5)
        for y, row in enumerate(mat):
            for x, val in enumerate(row):
                label = f"{val:+.2f}" if val else "0"
                ax.text(x, y, label, ha="center", va="center", fontsize=10,
                        color="white" if abs(norm(val)-.5) > .31 else (navy if val else "#6b808d"))
        for spine in ax.spines.values():
            spine.set_visible(False)
    fig.text(.05, .095, "How to read the sign", color=navy, weight="bold", fontsize=12)
    fig.text(.05, .052, "The ECU divides by the active factor in this calculation. A larger stored value reduces that "
             "intermediate result. Final injector time depends on other corrections.", fontsize=10.4, color=muted)
    with args.output.open("xb") as file:
        fig.savefig(file, format="png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
