"""Small shared-data/shared-geometry example, NOT a universal plot converter.

All numbers below are synthetic engineering fixtures, not research results.
For real work, load the project's data and derive the scene from a viewed reference.
"""
from pathlib import Path
import argparse
import csv
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "resources/scipilot/scripts"))
from export_figure import export_figure


def build_scene(out):
    width, height = 336, 252  # 3.5 x 2.625 inch, using 96 CSS pixels per inch.
    scene = {"width": width, "height": height, "font": "Arial", "elements": [],
             "provenance": "Synthetic engineering test only; no paper or experimental claim."}
    elements = scene["elements"]
    colors = {"A": "#317B72", "B": "#BA6836"}
    rows = []
    # Three independent synthetic observations per x/group; error = sample SD.
    for group, centers in [("A", [0.20, 0.34, 0.50, 0.61]), ("B", [0.25, 0.45, 0.63, 0.79])]:
        for dose, center in enumerate(centers, 1):
            for replicate, delta in enumerate([-0.04, 0.00, 0.04], 1):
                rows.append({"group": group, "dose": dose, "replicate": replicate, "value": center+delta})
    with (out / "synthetic_data.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    def path(name, points, color="#333333", line_width=0.8):
        elements.append(dict(kind="path", name=name, points=points, color=color, line_width=line_width))

    def text(name, value, box, size=7, color="#222222", rotation=0):
        elements.append(dict(kind="text", name=name, text=value, box=box, font_pt=size,
                             color=color, rotation=rotation))

    left, top, plot_w, plot_h = 55, 32, 262, 174
    def map_xy(x, y):
        return [left+(x-0.5)/4*plot_w, top+plot_h-y*plot_h]

    path("axis-x", [map_xy(.5, 0), map_xy(4.5, 0)])
    path("axis-y", [map_xy(.5, 0), map_xy(.5, 1)])
    for x in range(1, 5):
        px, py = map_xy(x, 0)
        path(f"tick-x-{x}", [[px, py], [px, py+4]])
        text(f"ticklabel-x-{x}", str(x), [px-10, py+6, 20, 13])
    for y in [0, .25, .5, .75, 1]:
        px, py = map_xy(.5, y)
        path(f"tick-y-{y}", [[px-4, py], [px, py]])
        text(f"ticklabel-y-{y}", f"{y:g}", [px-29, py-7, 22, 14])
    text("label-x", "Dose (a.u.)", [135, 230, 100, 15], size=8)
    text("label-y", "Response (a.u.)", [-50, 112, 124, 15], size=8, rotation=270)

    for group in ["A", "B"]:
        color = colors[group]
        means = []
        for dose in range(1, 5):
            values = np.array([r["value"] for r in rows if r["group"] == group and r["dose"] == dose])
            mean, sd = float(values.mean()), float(values.std(ddof=1))
            x = dose + (-.045 if group == "A" else .045)
            point = map_xy(x, mean)
            means.append(point)
            high, low = map_xy(x, mean+sd), map_xy(x, mean-sd)
            path(f"sd-{group}-{dose}", [high, low], color)
            for label, endpoint in [("high", high), ("low", low)]:
                path(f"cap-{label}-{group}-{dose}", [[endpoint[0]-2, endpoint[1]], [endpoint[0]+2, endpoint[1]]], color)
        path(f"series-{group}", means, color, 1.1)
        for dose, center in enumerate(means, 1):
            elements.append(dict(kind="circle", name=f"point-{group}-{dose}", center=center, radius=2.2, color=color))
        legend_x = 90 if group == "A" else 190
        path(f"legend-line-{group}", [[legend_x, 15], [legend_x+15, 15]], color, 1.1)
        elements.append(dict(kind="circle", name=f"legend-marker-{group}", center=[legend_x+7.5, 15], radius=2.2, color=color))
        text(f"legend-label-{group}", f"Group {group}", [legend_x+18, 8, 53, 14])
    return scene


def render_journal(scene, out):
    w, h = scene["width"], scene["height"]
    fig = plt.figure(figsize=(w/96, h/96), dpi=96)
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, w), ylim=(h, 0))
    ax.set_axis_off()
    for i, item in enumerate(scene["elements"]):
        style = dict(zorder=i+1)
        if item["kind"] == "path":
            points = np.asarray(item["points"])
            ax.plot(points[:, 0], points[:, 1], color=item["color"],
                    linewidth=item["line_width"]*72/96, solid_capstyle="butt", **style)
        elif item["kind"] == "circle":
            ax.add_patch(Circle(item["center"], item["radius"], facecolor=item["color"], linewidth=0, **style))
        elif item["kind"] == "text":
            x, y, tw, th = item["box"]
            ax.text(x+tw/2, y+th/2, item["text"], fontsize=item["font_pt"],
                    fontfamily=scene["font"], ha="center", va="center",
                    rotation=-item["rotation"], color=item["color"], clip_on=False, **style)
        else:
            raise ValueError(f"Unsupported primitive: {item['kind']}")
    export_figure(fig, str(out / "figure"), dpi=600)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    scene = build_scene(args.out)
    (args.out / "scene.json").write_text(json.dumps(scene, indent=2, allow_nan=False), encoding="utf-8")
    (args.out / "caption.txt").write_text(
        "Synthetic engineering fixture, not experimental data. Lines show means of three synthetic observations; "
        "error bars show sample SD. Shared data and geometry drive the journal and PPT outputs.\n", encoding="utf-8")
    render_journal(scene, args.out)


if __name__ == "__main__":
    main()
