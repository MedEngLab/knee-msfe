"""Static figures for reports (matplotlib): uncertainty bands, sensitivity, kinematic
envelopes and contact-pressure maps.

Colours follow a validated categorical order (blue, orange, aqua) and a single-hue blue
sequential ramp for magnitudes; text stays in neutral inks; no dual axes.
"""
from __future__ import annotations

import numpy as np

SERIES = ["#2a78d6", "#eb6834", "#1baf7a"]
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e1e0d9"
BLUES = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap
    plt.rcParams.update({"axes.edgecolor": "#c3c2b7", "axes.labelcolor": INK2, "xtick.color": INK2,
                         "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "font.size": 9,
                         "legend.frameon": False})
    return plt, LinearSegmentedColormap.from_list("blues", BLUES)


def band_plot(path, x, series: dict[str, dict], xlabel: str, ylabel: str, title: str | None = None):
    """series: {label: {"mean", "lo", "hi"}} (e.g. from uq.sampling.bounds) or {label: {"y"}}."""
    plt, _ = _plt()
    fig, ax = plt.subplots(figsize=(5.5, 3.4))
    for (label, s), col in zip(series.items(), SERIES):
        if "lo" in s:
            ax.fill_between(x, s["lo"], s["hi"], color=col, alpha=0.18, linewidth=0, label=f"{label} 5-95 %")
            ax.plot(x, s["mean"], color=col, lw=2, label=f"{label} mean")
        else:
            ax.plot(x, s["y"], color=col, lw=2, label=label)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title, loc="left", color=INK, fontsize=10)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


def sensitivity_bars(path, names: list[str], S1, ST=None, title: str | None = None):
    """Horizontal bars of first-order (and total) Sobol indices, sorted by total effect."""
    plt, _ = _plt()
    S1 = np.asarray(S1, float)
    ST = None if ST is None else np.asarray(ST, float)
    order = np.argsort(ST if ST is not None else S1)
    y = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(5.5, 0.35 * len(names) + 1.2))
    h = 0.38 if ST is not None else 0.6
    ax.barh(y + (h / 2 if ST is not None else 0), S1[order], height=h, color=SERIES[0], label="First order")
    if ST is not None:
        ax.barh(y - h / 2, ST[order], height=h, color=SERIES[1], label="Total")
    ax.set_yticks(y, [names[i] for i in order])
    ax.set_xlabel("Sobol index")
    ax.grid(axis="y", visible=False)
    if title:
        ax.set_title(title, loc="left", color=INK, fontsize=10)
    ax.legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


def envelope_plot(path, env, y_col: str, pred=None, k_sd: float = 2.0, ylabel: str | None = None):
    """Across-subject envelope (mean +/- k SD) versus flexion, optionally with a prediction (x, y)."""
    plt, _ = _plt()
    x = env.index.to_numpy(float)
    m, s = env[(y_col, "mean")].to_numpy(), env[(y_col, "std")].fillna(0).to_numpy()
    fig, ax = plt.subplots(figsize=(5.5, 3.4))
    ax.fill_between(x, m - k_sd * s, m + k_sd * s, color=SERIES[0], alpha=0.18, linewidth=0,
                    label=f"Measured mean ± {k_sd:g} SD")
    ax.plot(x, m, color=SERIES[0], lw=2, label="Measured mean")
    if pred is not None:
        ax.plot(pred[0], pred[1], color=SERIES[1], lw=2, label="Model")
    ax.set_xlabel("Flexion (deg)")
    ax.set_ylabel(ylabel or y_col)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


def pressure_map(path, xy: np.ndarray, tris: np.ndarray, pressure: np.ndarray, label="Contact pressure (MPa)",
                 xlabel="Anterior (mm)", ylabel="Lateral (mm)"):
    """Contact pressure on a surface projected to a plane (e.g. tibial plateau in TIB x-z)."""
    plt, cmap = _plt()
    fig, ax = plt.subplots(figsize=(4.8, 4.0))
    tpc = ax.tripcolor(xy[:, 0], xy[:, 1], tris, pressure, shading="gouraud", cmap=cmap, vmin=0)
    ax.set_aspect("equal")
    ax.grid(False)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    fig.colorbar(tpc, ax=ax, label=label, shrink=0.85)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path
