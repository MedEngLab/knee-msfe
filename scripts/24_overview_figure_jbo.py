#!/usr/bin/env python
"""Fig. 1 of the Grand Challenge paper, J Biomech Open version: workflow overview (methods schematic).

Derived 2026-12-06 from scripts/22_overview_figure.py (unchanged, used for the J Biomech submission):
the dynamometer input and the extensor lever-arm evaluation are removed; panel E lists internal mechanics.

Usage:  python scripts/22_overview_figure.py [--out ../../work/figures]
Writes fig1_overview_jbo.pdf (vector), .tif (1000 dpi, LZW) and .png (600 dpi, preview). No result files are read; the figure carries no study
results. Style: white background, black text in Arial (Liberation Sans, which has Arial's metrics, where Arial is not
installed), sharp-cornered boxes; colour only in the schematic graph of panel D. The curves in panel D are
schematic. Coordinates are in millimetres of the printed figure (188 x 110 mm).
Revised 2026-11-26 (author request: traditional workflow figure; previous version in
work/figures/_superseded_fig1_20261126/).
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, Polygon, Rectangle

W, H = 188.0, 110.0
K = "black"
GREY = "#d9d9d9"
LW_PANEL, LW_NODE = 0.7, 0.6
FS, FS_TITLE = 6.5, 7.0
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans"],
                     "font.size": FS, "pdf.fonttype": 42, "ps.fonttype": 42})


def panel(ax, x, y, w, h, letter, title):
    ax.add_patch(Rectangle((x, y), w, h, fc="white", ec=K, lw=LW_PANEL, zorder=1))
    ax.text(x + 2.0, y + h - 3.6, f"{letter}", fontsize=FS_TITLE + 1, fontweight="bold", va="center", color=K)
    ax.text(x + 6.0, y + h - 3.6, title, fontsize=FS_TITLE, fontweight="bold", va="center", color=K)


def node(ax, x, y, w, h, text, fs=FS, bold=False):
    ax.add_patch(Rectangle((x, y), w, h, fc="white", ec=K, lw=LW_NODE, zorder=3))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=K, zorder=4,
            linespacing=1.2, fontweight="bold" if bold else "normal")


def arrow(ax, pts, lw=0.7, ls="-", ms=6.0):
    """polyline with an arrow head at the last point"""
    pts = np.asarray(pts, float)
    if len(pts) > 2:
        ax.plot(pts[:-1, 0], pts[:-1, 1], color=K, lw=lw, ls=ls, zorder=2, solid_capstyle="butt")
    ax.add_patch(FancyArrowPatch(tuple(pts[-2]), tuple(pts[-1]), arrowstyle="-|>", mutation_scale=ms, color=K, lw=lw,
                                 ls=ls, zorder=2, shrinkA=0, shrinkB=0))


def bullets(ax, x, y, items, dy=3.3, fs=FS):
    for k, s in enumerate(items):
        ax.text(x, y - k * dy, "•", fontsize=fs, va="center", color=K)
        ax.text(x + 2.2, y - k * dy, s, fontsize=fs, va="center", color=K)


def knee(ax, cx, cy, s=1.0, med=-1.4, lat=1.4):
    """frontal-plane tibiofemoral joint: femoral condyles on a tibial tray, medial and lateral contact points"""
    p = lambda dx, dy: (cx + dx * s, cy + dy * s)
    ax.add_patch(Rectangle(p(-1.0, 1.3), 2.0 * s, 2.2 * s, fc="white", ec="none", zorder=4))
    ax.plot(*zip(p(-1.0, 1.55), p(-1.0, 3.5)), color=K, lw=0.5, zorder=5)
    ax.plot(*zip(p(1.0, 1.55), p(1.0, 3.5)), color=K, lw=0.5, zorder=5)
    for dx in (-1.25, 1.25):
        ax.add_patch(Ellipse(p(dx, 0.95), 2.2 * s, 1.7 * s, fc="white", ec=K, lw=0.5, zorder=4))
    ax.add_patch(Rectangle(p(-2.6, -0.4), 5.2 * s, 0.4 * s, fc=GREY, ec=K, lw=0.5, zorder=4))
    ax.add_patch(Polygon([p(-1.3, -0.4), p(1.3, -0.4), p(0.75, -2.6), p(-0.75, -2.6)], closed=True, fc="white",
                         ec=K, lw=0.5, zorder=4))
    for dx in (med, lat):
        ax.add_patch(Circle(p(dx, 0.08), 0.28 * s, fc=K, ec="white", lw=0.3, zorder=6))


def main(out: Path):
    fig = plt.figure(figsize=(W / 25.4, H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")

    # columns: 1 = x 2-50, 2 = x 56-130, 3 = x 136-186; rows: top y 58-100, bottom y 4-52
    # ---------------------------------------------------------------- A: data
    panel(ax, 2, 58, 48, 42, "A", "Grand Challenge data")
    bullets(ax, 5.0, 89.5, ["4 subjects, instrumented knee implants", "Gait (25 trials), chair rise (3 trials)",
                            "Marker trajectories", "Ground reaction forces", "EMG, 15 channels",
                            "Implant forces"], dy=4.0)

    # ---------------------------------------------------------------- B: data checks
    panel(ax, 2, 4, 48, 48, "B", "Data checks")
    for k, s in enumerate(["Body mass from force plates", "Mediolateral force direction",
                           "Marker distances vs static trial"]):
        node(ax, 6, 34 - k * 11.0, 40, 7.0, f"{k + 1}  {s}")
    arrow(ax, [(26, 41.0), (26, 37.0)])
    arrow(ax, [(26, 30.0), (26, 26.0)])
    arrow(ax, [(26, 58), (26, 52)])                                              # A -> B

    # ---------------------------------------------------------------- C: OpenSim chain
    panel(ax, 56, 58, 74, 42, "C", "OpenSim chain")
    names = ["Scale", "IK", "ID", "SO", "JRA"]
    x0, w, gap = 59.0, 11.4, 3.25
    xs = [x0 + k * (w + gap) for k in range(5)]
    for x, nme in zip(xs, names):
        node(ax, x, 84.0, w, 7.0, nme, bold=True)
    for x in xs[:-1]:
        arrow(ax, [(x + w, 87.5), (x + w + gap, 87.5)], ms=5.0)
    ax.text(59.0, 79.0, "Low-pass 6 Hz: forces, coordinates", ha="left", va="center", fontsize=FS)
    knee(ax, 70.0, 70.0, s=1.5, med=-1.45, lat=1.45)
    knee(ax, 93.0, 70.0, s=1.5, med=-1.95, lat=1.75)
    ax.text(70.0, 62.0, "Level 0: generic", ha="center", va="center", fontsize=FS)
    ax.text(93.0, 62.0, "Level 1: CT, implant", ha="center", va="center", fontsize=FS)
    # B -> C (corrected data)
    arrow(ax, [(50, 15.0), (53, 15.0), (53, 87.5), (59.0, 87.5)])
    ax.text(52.2, 33.0, "corrected data", rotation=90, ha="center", va="center", fontsize=FS - 0.5,
            bbox=dict(fc="white", ec="none", pad=0.6))

    # ---------------------------------------------------------------- D: implant-blind EMG bounds
    panel(ax, 56, 4, 74, 48, "D", "Implant-blind EMG bounds")
    so_x = xs[3] + w / 2
    arrow(ax, [(so_x, 84.0), (so_x, 45.0)])                                      # SO activations to D
    ax.text(so_x + 1.0, 55.0, "SO activations", ha="left", va="center", fontsize=FS - 0.5,
            bbox=dict(fc="white", ec="none", pad=0.6))
    # schematic graph (the only coloured element)
    px, py, pw, ph = 61, 21, 22, 16
    ax.plot([px, px, px + pw], [py + ph, py, py], color=K, lw=0.5, zorder=3)
    t = np.linspace(0, 1, 200)
    env = 0.18 + 0.42 * np.exp(-((t - 0.24) ** 2) / 0.006) + 0.10 * np.exp(-((t - 0.78) ** 2) / 0.006)
    act = 0.14 + 0.25 * np.exp(-((t - 0.24) ** 2) / 0.006) + 0.62 * np.exp(-((t - 0.76) ** 2) / 0.005)
    X, Ye, Ya = px + pw * t, py + ph * env, py + ph * act
    ax.fill_between(X, Ye, Ya, where=act - env > 0.10, color="#eb6834", alpha=0.35, lw=0, zorder=4)
    ax.plot(X, Ye, color="#1b8a5a", lw=1.0, zorder=5)
    ax.plot(X, Ya, color="#2a78d6", lw=0.9, ls=(0, (2.4, 1.2)), zorder=5)
    ax.text(px + pw / 2, py - 2.2, "time (one channel, one trial)", ha="center", va="center", fontsize=FS - 0.5)
    for k, (c, ls, lab) in enumerate([("#1b8a5a", "-", "EMG envelope"), ("#2a78d6", (0, (2.4, 1.2)), "SO activation")]):
        yy = 14.0 - k * 3.2
        ax.plot([px, px + 4.0], [yy, yy], color=c, lw=1.0, ls=ls)
        ax.text(px + 5.0, yy, lab, va="center", fontsize=FS - 0.5)
    ax.add_patch(Rectangle((px, 7.8 - 0.9), 4.0, 1.8, fc="#eb6834", alpha=0.35, ec="none"))
    ax.text(px + 5.0, 7.8, "excess > 0.10", va="center", fontsize=FS - 0.5)
    # rule flow
    rx, rw = 91.0, 37.0
    cx = rx + rw / 2
    node(ax, rx, 39.0, rw, 6.0, "9 knee-crossing EMG channels")
    node(ax, rx, 27.5, rw, 8.5, "Bound if SO − EMG > 0.10\nin ≥ 10 % of frames and\n≥ half of the task's trials")
    node(ax, rx + 7, 19.0, rw - 14, 5.5, "EMG-bounded SO", bold=True)
    arrow(ax, [(cx, 39.0), (cx, 36.0)], ms=5.0)
    arrow(ax, [(cx, 27.5), (cx, 24.5)], ms=5.0)
    dy, hw, hh = 11.0, 10.0, 4.8
    ax.add_patch(Polygon([[cx, dy + hh], [cx + hw, dy], [cx, dy - hh], [cx - hw, dy]], closed=True, fc="white",
                         ec=K, lw=LW_NODE, zorder=3))
    ax.text(cx, dy, "Reserves\n< 5 %?", ha="center", va="center", fontsize=FS, zorder=4, linespacing=1.05)
    arrow(ax, [(cx, 19.0), (cx, dy + hh)], ms=5.0)
    node(ax, 84.5, dy - 3.4, 11.5, 6.8, "Strength\n×1.5")
    arrow(ax, [(cx - hw, dy), (96.0, dy)], ms=5.0)
    ax.text(cx - hw - 0.5, dy + 1.6, "no", ha="right", va="center", fontsize=FS - 0.5)
    arrow(ax, [(90.25, dy + 3.4), (90.25, 21.75), (rx + 7, 21.75)], ms=5.0)
    arrow(ax, [(cx + hw, dy), (136, dy)])
    ax.text(cx + hw + 1.0, dy + 1.6, "yes", ha="left", va="center", fontsize=FS - 0.5)

    # ---------------------------------------------------------------- E: evaluation
    panel(ax, 136, 4, 50, 96, "E", "Evaluation against implant")
    arrow(ax, [(xs[4] + w, 87.5), (136, 87.5)])                                  # JRA -> E
    y = 89.0
    for head, items in [("Agreement", ["Total, medial and lateral force", "RMSE, bias, Pearson's r",
                                       "Peak 1 and peak 2 errors"]),
                        ("Error budget", ["One choice varied at a time", "Input side: static fit, filtering,",
                                          "   residual reduction, body mass", "Model side: knee geometry,",
                                          "   strength, EMG bounds", "Change in peak 2 and chair-rise error"]),
                        ("Internal mechanics", ["Muscle-group contributions", "   at the force peaks",
                                                "Medial and lateral bias", "Variants with similar",
                                                "   agreement compared"])]:
        ax.text(139.0, y, head, fontsize=FS, fontweight="bold", va="center")
        y -= 4.4
        for s in items:
            if s.startswith("   "):
                ax.text(141.2, y, s.strip(), fontsize=FS, va="center")
            else:
                ax.text(139.0, y, "•", fontsize=FS, va="center")
                ax.text(141.2, y, s, fontsize=FS, va="center")
            y -= 3.7
        y -= 4.0

    # implant forces held out of the model: dashed route along the top
    ax.plot([2, 0.8, 0.8, 161], [65.5, 65.5, 105.0, 105.0], color=K, lw=0.6, ls=(0, (3, 2)), zorder=2)
    arrow(ax, [(161, 105.0), (161, 100.0)], ls=(0, (3, 2)), lw=0.6)
    ax.text(81, 107.0, "implant forces: evaluation only", ha="center", va="center", fontsize=FS, style="italic")

    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "fig1_overview_jbo.pdf", facecolor="white")                        # vector, for submission
    fig.savefig(out / "fig1_overview_jbo.tif", dpi=1000, facecolor="white", pil_kwargs={"compression": "tiff_lzw"})
    fig.savefig(out / "fig1_overview_jbo.png", dpi=600, facecolor="white")               # preview
    print("written", out / "fig1_overview_jbo.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default="../../work/figures")
    main(Path(ap.parse_args().out).resolve())
