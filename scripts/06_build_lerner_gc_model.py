#!/usr/bin/env python
"""Build the Lerner et al. (2015) model with Grand Challenge markers and check it before OpenSim.

Usage:
  python scripts/06_build_lerner_gc_model.py [--zip models/Med-LatKneeModel-latest.zip]
      [--configs config/gc_jw.toml config/gc_sc.toml config/gc_dm.toml config/gc_ps.toml]

1. Extracts the SimTK download (outer and inner zip) to models/MedLat_Knee_Model_Lerner_et_al/.
2. Writes models/MedLat_Knee_Model_Lerner_et_al/MedLat_Knee_Lerner_GC.osim
   (left knee joint renamed knee_l; 50 markers; see kneemsfe.osimio.lerner_gc).
3. Writes models/MedLat_Knee_Model_Lerner_et_al/gc_markers.csv (body, location, rule).
4. For each config with an existing <work_dir>/opensim_inputs/static.trc: implied scale factors
   (static-trial distance / model distance) to <work_dir>/../scale_check/implied_scale_factors.csv,
   and a marker-placement figure per body to models/.../gc_markers.png.
"""
from __future__ import annotations

import argparse
import io
import zipfile
from pathlib import Path

import _common
import numpy as np
import pandas as pd

from kneemsfe.osimio.lerner_gc import build
from kneemsfe.osimio.scale_check import implied_factors, model_positions
from kneemsfe.osimio.tables import read_trc
from kneemsfe.osimio.vtp import read_vtp_points

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "models" / "MedLat_Knee_Model_Lerner_et_al"


def extract(zip_path: Path) -> Path:
    src = MODEL_DIR / "MedLat_Knee_Model_Lerner_et_al.osim"
    if src.exists():
        return src
    with zipfile.ZipFile(zip_path) as outer:
        inner_name = next(n for n in outer.namelist() if n.lower().endswith(".zip"))
        with zipfile.ZipFile(io.BytesIO(outer.read(inner_name))) as inner:
            inner.extractall(MODEL_DIR.parent)
    if not src.exists():
        raise FileNotFoundError(f"{src} not found after extraction")
    return src


def default_pose_frames(osim_text: str) -> dict[str, np.ndarray]:
    """Body origins in the pelvis frame at the default pose (all coordinates 0), Lerner model.

    Offsets taken from the model file: hip_r location_in_parent, femur_weld + knee_r spline
    translations at 0 deg, ankle, subtalar and mtp locations, back joint location.
    """
    import xml.etree.ElementTree as ET
    root = ET.fromstring(osim_text)
    loc, knee_t = {}, np.zeros(3)
    for b in root.iter("Body"):
        j = b.find("Joint")
        if j is None or len(j) == 0:
            continue
        jt = j[0]
        loc[b.get("name")] = np.array(jt.findtext("location_in_parent").split(), float)
        if jt.get("name") == "knee_r":
            for ta in jt.iter("TransformAxis"):
                sp = ta.find(".//SimmSpline")
                if ta.get("name").startswith("translation") and sp is not None:
                    x, y = np.array(sp.findtext("x").split(), float), np.array(sp.findtext("y").split(), float)
                    knee_t += np.array(ta.findtext("axis").split(), float) * np.interp(0.0, x, y)
    f = {"pelvis": np.zeros(3), "torso": loc["torso"]}
    for s in ("r", "l"):
        f[f"femur_{s}"] = loc[f"femur_{s}"]
        tib = f[f"femur_{s}"] + loc[f"femoral_cond_{s}"] + knee_t
        f[f"tibia_{s}"] = tib
        f[f"patella_{s}"] = f[f"femur_{s}"] + loc[f"femoral_cond_{s}"] + loc[f"patella_{s}"]
        f[f"calcn_{s}"] = tib + loc[f"talus_{s}"] + loc[f"calcn_{s}"]
        f[f"toes_{s}"] = f[f"calcn_{s}"] + loc[f"toes_{s}"]
    return f


def figure(defs, geom: Path, path: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    meshes = {"pelvis": ["pelvis.vtp", "l_pelvis.vtp", "sacrum.vtp"], "femur_r": ["femur_r.vtp"],
              "tibia_r": ["tibia_r.vtp", "fibula_r.vtp"], "calcn_r": ["foot.vtp"], "toes_r": ["bofoot.vtp"],
              "patella_r": ["pat.vtp"], "torso": ["hat_spine.vtp", "hat_ribs.vtp"]}
    fig, axs = plt.subplots(2, len(meshes), figsize=(3.0 * len(meshes), 6.5))
    for k, (body, files) in enumerate(meshes.items()):
        P = np.vstack([read_vtp_points(geom / f) for f in files])
        ms = [d for d in defs if d.body == body]
        for row, (i, j, lab) in enumerate(((0, 1, "sagittal (x anterior, y up)"), (2, 1, "frontal (z right, y up)"))):
            ax = axs[row, k]
            ax.scatter(P[:, i], P[:, j], s=1, c="0.7")
            for d in ms:
                c = {"anatomical": "tab:red", "cluster": "tab:blue", "upper_body": "tab:green"}[d.kind]
                ax.scatter(d.location[i], d.location[j], s=18, c=c)
                ax.annotate(d.name, (d.location[i], d.location[j]), fontsize=5)
            ax.set_aspect("equal")
            ax.set_title(f"{body}\n{lab}" if row == 0 else lab, fontsize=7)
            ax.tick_params(labelsize=6)
    fig.tight_layout()
    fig.savefig(path, dpi=160)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", default=str(ROOT / "models" / "Med-LatKneeModel-latest.zip"))
    ap.add_argument("--configs", nargs="*", default=[str(ROOT / "config" / f"gc_{s}.toml") for s in ("jw", "sc", "dm", "ps")])
    a = ap.parse_args()
    src = extract(Path(a.zip))
    geom = MODEL_DIR / "Geometry"
    out = MODEL_DIR / "MedLat_Knee_Lerner_GC.osim"
    defs = build(src, geom, out)
    pd.DataFrame([{"marker": d.name, "body": d.body, "x_m": d.location[0], "y_m": d.location[1],
                   "z_m": d.location[2], "kind": d.kind, "rule": d.rule} for d in defs]).to_csv(
        MODEL_DIR / "gc_markers.csv", index=False)
    print(f"model written: {out} ({len(defs)} markers)")
    try:
        figure(defs, geom, MODEL_DIR / "gc_markers.png")
    except ImportError:
        pass
    frames = default_pose_frames(out.read_text())
    mp = model_positions(defs, frames)
    rows = {}
    for c in a.configs:
        cfg = _common.load_config(c)
        st = Path(cfg["project"]["work_dir"]) / "opensim_inputs" / "static.trc"
        if not st.exists():
            continue
        subj = _common.subject(cfg)
        _, mk, _ = read_trc(st)
        meas = [{"name": m["name"], "pairs": m["pairs"]} for m in cfg["model"]["scale_measurements"]]
        meas += [{"name": "(knee width, not used)", "pairs": [["R.Knee.Lateral", "R.Knee.Medial"], ["L.Knee.Lateral", "L.Knee.Medial"]]},
                 {"name": "(pelvis depth, not used)", "pairs": [["R.Asis", "R.Psis"], ["L.Asis", "L.Psis"]]}]
        rows[subj.sid] = {r["measurement"]: round(r["factor"], 3) for r in implied_factors(meas, mp, mk)}
        rows[subj.sid]["height_cm"] = subj.height_cm
        sc = Path(cfg["project"]["work_dir"]).parent / "scale_check"
    if rows:
        df = pd.DataFrame(rows)
        sc.mkdir(parents=True, exist_ok=True)
        df.to_csv(sc / "implied_scale_factors.csv")
        print(df.to_string())


if __name__ == "__main__":
    main()
