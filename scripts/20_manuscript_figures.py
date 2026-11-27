#!/usr/bin/env python
"""Manuscript figures 2 to 4 for the Grand Challenge paper, from the result files only (no simulation).
Fig. 1 (overview schematic): scripts/22_overview_figure.py.

Usage (from the knee-msfe folder):  python scripts/20_manuscript_figures.py [--work ../../work] [--out ../../work/figures]

Fig. 2  Measured and predicted total tibiofemoral contact force (BW), mean and range over trials, per subject:
        gait stance and chair rise. Predicted: reference model (Level 0, generic strength, standard static
        optimization, gc_<id>) and EMG-bounded model (implant-blind rule, strength x1.5, gc_<id>_emgknee_f15).
Fig. 3  Error budget: change in the second-peak error (variant - reference, BW, mean over trials) per subject
        for each input-side and model-side choice; gait and chair rise.
Fig. 4  Effective knee-extensor lever arm against knee flexion: model curves and values implied in vivo
        (accepted dynamometer trials, bins with at least 30 samples; chair-rise peaks). From GC_LEVER_ARM.csv/.md (scripts/19).

Each figure is written as PDF (vector), TIFF (1000 dpi, LZW) and PNG (600 dpi, preview) with a CSV of the plotted values. Subjects are identified
by color and marker shape together.
"""
from __future__ import annotations

import argparse
import io
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

G = 9.80665
MASS = {"JW": 66.7, "SC": 78.4, "PS": 82.7, "DM": 70.0}        # kg used in the analysis (PS: force plates)
SUBJ = ["JW", "SC", "PS", "DM"]
COL = {"JW": "#2a78d6", "SC": "#eb6834", "PS": "#1baf7a", "DM": "#eda100"}
MRK = {"JW": "o", "SC": "s", "PS": "^", "DM": "D"}
INK, INK2, GRID = "black", "#52514e", "#e4e3df"
C_REF, C_EMG = "#2a78d6", "#eb6834"
MIN_BIN_SAMPLES = 30        # Fig. 3: minimum samples in a 10 deg dynamometer bin

# Arial where installed (e.g. macOS); otherwise Liberation Sans, which has Arial's metrics
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Liberation Sans"], "font.size": 8,
                     "axes.edgecolor": INK, "axes.labelcolor": INK, "text.color": INK,
                     "xtick.color": INK, "ytick.color": INK, "axes.linewidth": 0.6, "axes.spines.top": False,
                     "axes.spines.right": False, "legend.frameon": False, "pdf.fonttype": 42, "ps.fonttype": 42})


def save(fig, out: Path, name: str, table: pd.DataFrame):
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / f"{name}.pdf", bbox_inches="tight", facecolor="white")          # vector, for submission
    fig.savefig(out / f"{name}.tif", dpi=1000, bbox_inches="tight", facecolor="white",   # Elsevier line art
                pil_kwargs={"compression": "tiff_lzw"})
    fig.savefig(out / f"{name}.png", dpi=600, bbox_inches="tight", facecolor="white")    # preview
    table.to_csv(out / f"{name}_data.csv", index=False)
    plt.close(fig)
    print("written", out / f"{name}.png")


# ------------------------------------------------------------------------------------------------ Fig. 1
def curves(work: Path, run: str, sid: str, task: str):
    """(pct, measured[n_trials, 101], predicted[n_trials, 101]) in BW; None if the run has no such trials."""
    pat = "*chairrise*_contact_force.csv" if task == "chairrise" else "*ngait*_contact_force.csv"
    files = sorted((work / run / "validation").glob(pat))
    if not files:
        return None
    bw = MASS[sid] * G
    d = [pd.read_csv(f) for f in files]
    return (d[0]["pct"].to_numpy(), np.vstack([x["total_axial_measured_N"].to_numpy() / bw for x in d]),
            np.vstack([x["total_axial_predicted_N"].to_numpy() / bw for x in d]))


def fig1(work: Path, out: Path):
    fig, axs = plt.subplots(4, 2, figsize=(6.5, 7.6), sharex="col")
    rows = []
    for i, sid in enumerate(SUBJ):
        for j, task in enumerate(["gait", "chairrise"]):
            ax = axs[i, j]
            ref = curves(work, f"gc_{sid}", sid, task)
            emg = curves(work, f"gc_{sid}_emgknee_f15", sid, task)
            ax.grid(axis="y", color=GRID, lw=0.5)
            ax.set_axisbelow(True)
            if ref is None:
                ax.text(0.5, 0.5, "no usable chair-rise trial", transform=ax.transAxes, ha="center", va="center",
                        color=INK)
                ax.set_yticks([])
                ax.spines["left"].set_visible(False)
            else:
                x, meas, pref = ref
                for y, c, lab, ls in [(meas, INK, "Measured (implant)", "-"),
                                      (pref, C_REF, "Reference model", "-"),
                                      (emg[2] if emg else None, C_EMG, "EMG-bounded model", "--")]:
                    if y is None:
                        continue
                    if len(y) > 1:
                        ax.fill_between(x, y.min(0), y.max(0), color=c, alpha=0.15, lw=0)
                    ax.plot(x, y.mean(0), color=c, lw=1.4, ls=ls, label=lab)
                    for k, v in enumerate(y.mean(0)):
                        rows.append({"subject": sid, "task": task, "series": lab, "pct": x[k], "mean_BW": v,
                                     "min_BW": y[:, k].min(), "max_BW": y[:, k].max(), "trials": len(y)})
                ax.set_ylim(0, 6.2 if task == "chairrise" else 4.6)
                n = len(meas)
                ax.text(0.02, 0.96, f"{sid}  (n = {n})", transform=ax.transAxes, va="top", ha="left", color=INK,
                        fontweight="bold")
            if j == 0:
                ax.set_ylabel("Contact force (BW)")
            if i == 0:
                ax.set_title("Gait (stance)" if task == "gait" else "Chair rise", fontsize=9, color=INK)
    axs[3, 0].set_xlabel("Stance (%)")
    axs[3, 1].set_xlabel("Chair-rise cycle (%)")
    h, l = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    save(fig, out, "fig2_contact_force", pd.DataFrame(rows))


# ------------------------------------------------------------------------------------------------ Fig. 2
def d_peak2(csv: Path) -> pd.DataFrame:
    d = pd.read_csv(csv)
    d = d[d.quantity == "total_axial"].assign(task=lambda x: x.task.str.replace(" ", ""))
    return d.groupby(["subject", "task"], as_index=False).d_peak2_err_BW.mean()


def level1_effect(work: Path) -> pd.DataFrame:
    rows = []
    for sid in ("JW", "SC", "DM"):
        for task, f in (("gait", "summary_ngait.csv"), ("chairrise", "summary_chairrise.csv")):
            a, b = work / f"gc_{sid}" / "validation" / f, work / f"gc_{sid}_L1" / "validation" / f
            if a.exists() and b.exists():
                m = pd.read_csv(a).merge(pd.read_csv(b), on=["trial", "quantity"], suffixes=("_0", "_1"))
                m = m[m.quantity == "total_axial"]
                rows.append({"subject": sid, "task": task,
                             "d_peak2_err_BW": (m.peak2_err_BW_1 - m.peak2_err_BW_0).mean()})
    return pd.DataFrame(rows)


def fig2(work: Path, out: Path):
    items = [("Static fit", "input", d_peak2(work / "GC_CALIBRATION_SENSITIVITY.csv")),
             ("Force filtering (15 Hz)", "input", d_peak2(work / "GC_FILTER_SENSITIVITY.csv")),
             ("Body mass (PS, 75.0 kg)", "input", d_peak2(work / "GC_MASS_SENSITIVITY.csv")),
             ("Knee geometry (Level 1)", "model", level1_effect(work)),
             ("Muscle strength ×1.5", "model", d_peak2(work / "GC_STRENGTH_F15.csv")),
             ("EMG bounds (rule) at ×1.5", "model", d_peak2(work / "GC_EMG_RULE_EFFECT_F15.csv"))]
    # body mass: the chair-rise interval moved with the mass, so its peak errors are not comparable
    items[2] = (items[2][0], "input", items[2][2][items[2][2].task == "gait"])
    fig, axs = plt.subplots(1, 2, figsize=(6.5, 3.0), sharey=True)
    rows = []
    ypos = {name: len(items) - 1 - k for k, (name, _, _) in enumerate(items)}
    off = {"JW": 0.24, "SC": 0.08, "PS": -0.08, "DM": -0.24}
    for ax, task, title in zip(axs, ["gait", "chairrise"], ["Gait, second peak", "Chair rise, second peak"]):
        ax.axvline(0, color=INK2, lw=0.6)
        ax.axhspan(2.5, 5.5, color="#f3f2ee", lw=0)                  # input-side band
        ax.grid(axis="x", color=GRID, lw=0.5)
        ax.set_axisbelow(True)
        for name, side, d in items:
            for r in d[d.task == task].itertuples():
                ax.plot(r.d_peak2_err_BW, ypos[name] + off[r.subject], MRK[r.subject], color=COL[r.subject], ms=5.5,
                        mec="white", mew=0.6, label=r.subject)
                rows.append({"choice": name, "side": side, "task": task, "subject": r.subject,
                             "d_peak2_err_BW": r.d_peak2_err_BW})
        ax.set_title(title, fontsize=9, color=INK)
        ax.set_xlabel("Change in second-peak error (BW)")
        ax.set_xlim(-2.0, 1.0)
        ax.set_ylim(-0.6, len(items) - 0.4)
    axs[0].set_yticks(list(ypos.values()))
    axs[0].set_yticklabels(list(ypos.keys()))
    axs[0].tick_params(axis="y", length=0)
    axs[1].tick_params(axis="y", length=0)
    axs[1].text(0.98, 4.0, "input side", ha="right", va="center", color=INK, fontsize=7,
                transform=axs[1].get_yaxis_transform())
    axs[1].text(0.98, 1.0, "model side", ha="right", va="center", color=INK, fontsize=7,
                transform=axs[1].get_yaxis_transform())
    hs = [plt.Line2D([], [], marker=MRK[s], color=COL[s], ls="", ms=5.5, mec="white", mew=0.6, label=s) for s in SUBJ]
    fig.legend(handles=hs, loc="lower center", ncol=4, bbox_to_anchor=(0.5, -0.04), handletextpad=0.2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, out, "fig3_error_budget", pd.DataFrame(rows))


# ------------------------------------------------------------------------------------------------ Fig. 3
def lever_sections(csv: Path) -> dict[str, pd.DataFrame]:
    out, name, buf = {}, None, []
    for line in csv.read_text().splitlines():
        if line.startswith("# "):
            if name:
                out[name] = pd.read_csv(io.StringIO("\n".join(buf)))
            name, buf = line[2:].strip(), []
        elif line.strip():
            buf.append(line)
    if name:
        out[name] = pd.read_csv(io.StringIO("\n".join(buf)))
    return out


def model_curve(md: Path) -> pd.DataFrame:
    """Model lever arm table of GC_LEVER_ARM.md ('## Model curve'): rows subject, columns flexion angle (deg)."""
    txt = md.read_text().split("## Model curve")[1].split("\n## ")[0]
    lines = [ln for ln in txt.splitlines() if ln.startswith("|") and "---" not in ln]
    ang = [float(re.search(r"[\d.]+", c).group()) for c in lines[0].strip("|").split("|")[1:]]
    rows = []
    for ln in lines[1:]:
        c = [x.strip() for x in ln.strip("|").split("|")]
        rows += [{"subject": c[0], "knee_flexion_deg": a, "lever_arm_mm": float(re.search(r"[\d.]+", v).group())}
                 for a, v in zip(ang, c[1:])]
    return pd.DataFrame(rows)


def fig3(work: Path, out: Path):
    sec = lever_sections(work / "GC_LEVER_ARM.csv")
    mc = model_curve(work / "GC_LEVER_ARM.md")
    bins, chair = sec["bins"], sec["chair_rise"]
    acc = bins[bins.accepted.astype(str).str.lower() == "true"]
    # Bins with fewer than MIN_BIN_SAMPLES samples are not plotted (end of the range of motion of an isokinetic
    # trial); they are listed in fig3_lever_arm_excluded.csv.
    excluded = acc[acc.samples < MIN_BIN_SAMPLES]
    acc = acc[acc.samples >= MIN_BIN_SAMPLES]
    out.mkdir(parents=True, exist_ok=True)
    excluded.to_csv(out / "fig4_lever_arm_excluded.csv", index=False)
    fig, ax = plt.subplots(figsize=(6.2, 3.4))
    ax.grid(color=GRID, lw=0.5)
    ax.set_axisbelow(True)
    rows = []
    g = mc.groupby("knee_flexion_deg").lever_arm_mm
    ax.fill_between(g.min().index, g.min(), g.max(), color=INK2, alpha=0.25, lw=0)
    ax.plot(g.mean().index, g.mean(), color=INK, lw=1.4, label="Model (range of the four subjects)")
    rows += [{"series": "model", "subject": r.subject, "knee_flexion_deg": r.knee_flexion_deg,
              "lever_arm_mm": r.lever_arm_mm} for r in mc.itertuples()]
    for (sid, trial), d in acc.groupby(["subject", "trial"]):
        ax.plot(d.knee_flexion_deg, d.implied_lever_arm_offset_corrected_mm, MRK[sid], color=COL[sid], ms=5.5, mec="white",
                mew=0.6, ls="-" if len(d) > 2 else "", lw=0.8)
        rows += [{"series": f"dynamometer {trial}", "subject": sid, "knee_flexion_deg": r.knee_flexion_deg,
                  "lever_arm_mm": r.implied_lever_arm_offset_corrected_mm} for r in d.itertuples()]
    for r in chair.itertuples():
        ax.plot(r.knee_flexion_deg, r.implied_lever_arm_mm, MRK[r.subject], color=COL[r.subject], ms=6.5, mfc="white",
                mew=1.3)
        rows.append({"series": f"chair rise {r.event}", "subject": r.subject, "knee_flexion_deg": r.knee_flexion_deg,
                     "lever_arm_mm": r.implied_lever_arm_mm})
    ax.set_xlabel("Knee flexion (°)")
    ax.set_ylabel("Effective extensor lever arm (mm)")
    ax.set_xlim(15, 115)
    ax.set_ylim(15, 75)
    subs = [s for s in SUBJ if s in set(acc.subject) | set(chair.subject)]
    hs = [plt.Line2D([], [], color=INK, lw=1.4, label="Model (band: four subjects)")]
    hs += [plt.Line2D([], [], marker=MRK[s], color=COL[s], ls="", ms=5.5, label=s) for s in subs]
    hs += [plt.Line2D([], [], marker="o", color=INK2, ls="", ms=5.5, label="dynamometer (filled)"),
           plt.Line2D([], [], marker="o", color=INK2, mfc="white", mew=1.3, ls="", ms=6, label="chair-rise peak (open)")]
    ax.legend(handles=hs, loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=7, ncol=1, handletextpad=0.4)
    fig.tight_layout()
    save(fig, out, "fig4_lever_arm", pd.DataFrame(rows))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--work", default="../../work")
    ap.add_argument("--out", default=None)
    ap.add_argument("--only", default="1,2,3")
    a = ap.parse_args()
    work = Path(a.work).resolve()
    out = Path(a.out).resolve() if a.out else work / "figures"
    for k, f in (("1", fig1), ("2", fig2), ("3", fig3)):
        if k in a.only.split(","):
            f(work, out)
