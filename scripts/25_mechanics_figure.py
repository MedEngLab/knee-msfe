#!/usr/bin/env python
"""Fig. 4 of the Grand Challenge paper, J Biomech Open version: agreement against internal mechanics in gait.

Usage:  python scripts/25_mechanics_figure.py [--work ../../work] [--out ../../work/figures]
Reads   work/GC_SUMMARY{,_F15,_EMGKNEE_F15,_EMG_F15,_L1,_L1_F15,_L1_EMGKNEE_F15}.csv  (agreement per subject, task)
        work/GC_DECOMPOSITION{same suffixes}.csv                                    (script 18, muscle-group contributions)
Writes  fig4_agreement_mechanics.pdf (vector), .tif (1000 dpi, LZW), .png (600 dpi, preview) and
        fig4_agreement_mechanics_values.csv (plotted values).
Each point is one model variant of one subject (mean over that subject's gait trials).
  A: RMSE of total axial force against bias of the medial compartment force.
  B: RMSE of total axial force against the gastrocnemius axial contribution at the second peak.
Style: Arial (Liberation Sans fallback), black text, colour only for the data (Okabe-Ito, colour-vision safe).
Written 2026-12-06; same computation as work/_container_checks/2026-12-06/variant_agreement_mechanics.csv.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

VARIANTS = {  # name: (file suffix, marker, filled)
    "ref": ("", "o", False), "f15": ("_F15", "o", False),
    "rule_f15": ("_EMGKNEE_F15", "o", True), "hand_f15": ("_EMG_F15", "D", True),
    "L1": ("_L1", "s", False), "L1_f15": ("_L1_F15", "s", False), "L1_rule_f15": ("_L1_EMGKNEE_F15", "s", True),
}
COL = {"JW": "#0072B2", "SC": "#D55E00", "PS": "#009E73", "DM": "#CC79A7"}
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans"], "font.size": 8,
                     "axes.labelsize": 8, "axes.titlesize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7,
                     "legend.fontsize": 7, "axes.spines.top": False, "axes.spines.right": False,
                     "xtick.direction": "out", "ytick.direction": "out", "pdf.fonttype": 42, "ps.fonttype": 42})


def table(work: Path) -> pd.DataFrame:
    rows = []
    for v, (sfx, _, _) in VARIANTS.items():
        s = pd.read_csv(work / f"GC_SUMMARY{sfx}.csv")
        d = pd.read_csv(work / f"GC_DECOMPOSITION{sfx}.csv")
        s, d = s[s.task == "gait"], d[(d.task == "gait") & (d.event == "peak2")]
        for subj, g in s.groupby("subject"):
            t = g.set_index("quantity")
            dd = d[d.subject == subj]
            rows.append(dict(variant=v, subject=subj, rmse=t.loc["total_axial", "rmse_BW_mean"],
                             peak2_err=t.loc["total_axial", "peak2_err_BW_mean"],
                             med_bias=t.loc["medial", "bias_BW_mean"], lat_bias=t.loc["lateral", "bias_BW_mean"],
                             peak2_gastrocnemius=dd.gastrocnemius.mean(), peak2_quadriceps=dd.quadriceps.mean(),
                             peak2_hamstrings=dd.hamstrings.mean()))
    return pd.DataFrame(rows)


def main(work: Path, out: Path):
    G = table(work)
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9))
    for ax, col, yl in [(axs[0], "med_bias", "Medial compartment bias (BW)"),
                        (axs[1], "peak2_gastrocnemius", "Gastrocnemius contribution\nat second peak (BW)")]:
        for _, r in G.iterrows():
            _, m, filled = VARIANTS[r.variant]
            c = COL[r.subject]
            ax.scatter(r.rmse, r[col], marker=m, s=24 if m == "D" else 30, facecolor=c if filled else "white",
                       edgecolor=c, linewidth=1.0, zorder=3)
        ax.set_xlabel("RMSE of total force (BW)")
        ax.set_ylabel(yl)
        ax.margins(0.08)
    axs[0].axhline(0, color="0.6", lw=0.6, zorder=1)
    axs[0].set_title("Similar RMSE, different medial bias", loc="left")
    axs[1].set_title("Lower RMSE, less gastrocnemius load", loc="left")
    for ax, L in zip(axs, "AB"):
        ax.text(-0.18, 1.02, L, transform=ax.transAxes, fontsize=9, fontweight="bold", va="bottom")
    h = [Line2D([], [], ls="", marker="o", mfc=COL[s], mec=COL[s], ms=5, label=s) for s in COL]
    h += [Line2D([], [], ls="", marker="o", mfc="white", mec="k", ms=5, label="Standard SO, Level 0"),
          Line2D([], [], ls="", marker="o", mfc="k", mec="k", ms=5, label="EMG-bounded, rule, Level 0"),
          Line2D([], [], ls="", marker="D", mfc="k", mec="k", ms=4.5, label="EMG-bounded, hand-picked, Level 0"),
          Line2D([], [], ls="", marker="s", mfc="white", mec="k", ms=5, label="Standard SO, Level 1"),
          Line2D([], [], ls="", marker="s", mfc="k", mec="k", ms=5, label="EMG-bounded, rule, Level 1")]
    fig.legend(handles=h, loc="lower center", ncol=5, bbox_to_anchor=(0.5, -0.13), frameon=False,
               handletextpad=0.3, columnspacing=1.0)
    fig.tight_layout(w_pad=2.5)
    out.mkdir(parents=True, exist_ok=True)
    name = "fig4_agreement_mechanics"
    fig.savefig(out / f"{name}.pdf", bbox_inches="tight", facecolor="white")
    fig.savefig(out / f"{name}.tif", dpi=1000, bbox_inches="tight", facecolor="white",
                pil_kwargs={"compression": "tiff_lzw"})
    fig.savefig(out / f"{name}.png", dpi=600, bbox_inches="tight", facecolor="white")
    G.round(4).to_csv(out / f"{name}_values.csv", index=False)
    plt.close(fig)
    print("written", out / f"{name}.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--work", default="../../work")
    ap.add_argument("--out", default="../../work/figures")
    a = ap.parse_args()
    main(Path(a.work).resolve(), Path(a.out).resolve())
