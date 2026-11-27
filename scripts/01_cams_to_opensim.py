#!/usr/bin/env python
"""Convert CAMS-Knee trials to OpenSim inputs.

Usage:  python scripts/01_cams_to_opensim.py --config config/k8l_sample.toml

Trials: [data] gait_csv_file (required); squat_csv_file, sit_stand_csv_file and
static_csv_file (optional). Sit-to-stand trials take the stool load from [seat].

Writes to <work_dir>/opensim_inputs/:
  <trial>.trc, <trial>_grf.mot for each trial, static.trc (stillest window),
  <trial>_implant.sto (measured loads in CSJWI_TIB + plateau CoP), <trial>_emg_env.sto,
  conversion_meta.json (walking direction, plate-to-foot assignment, gait events)
"""
from __future__ import annotations

import argparse

import _common

from kneemsfe.cams.implant import plateau_center_of_pressure
from kneemsfe.cams.io import read_cams_csv
from kneemsfe.msk.emg import envelopes_for_trials
from kneemsfe.osimio.convert import convert_trial, markers_to_opensim, stillest_window
from kneemsfe.cams.frames import lab_to_opensim
from kneemsfe.osimio.tables import write_storage, write_trc


def seat_settings(cfg: dict) -> dict:
    """[seat] table -> convert_trial(seat=...). plate = "auto" detects the stool plate from the pelvis marker."""
    sc = dict(cfg.get("seat", {}))
    plate = sc.get("plate", "auto")
    if isinstance(plate, str) and plate.endswith("TODO"):
        raise SystemExit("Set [seat] plate (force plate under the stool) or plate = \"auto\".")
    return {"plate": None if plate == "auto" else int(plate), "marker": cfg["markers"]["pelvis"],
            "height_mm": float(sc.get("height_mm", 0.0)), "bodies": dict(sc.get("bodies", {"pelvis": 1.0})),
            "tare": sc.get("tare", "none")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = _common.load_config(args.config)
    _common.todo_check(cfg, ["markers.pelvis", "markers.left_foot", "markers.right_foot"])
    subj = _common.subject(cfg)
    out = _common.work_dir(cfg) / "opensim_inputs"
    out.mkdir(parents=True, exist_ok=True)
    mcfg, gcfg = cfg["markers"], cfg["grf"]
    feet = {"left": mcfg["left_foot"], "right": mcfg["right_foot"]}
    # Description v1.1: right-implant subjects walked toward +Y_lab, left-implant toward -Y_lab.
    documented = 1 if subj.implanted_side == "right" else -1

    dcfg = cfg["data"]
    trials = {"gait": dcfg["gait_csv_file"]}
    for name in ("squat", "sit_stand", "static"):
        if dcfg.get(f"{name}_csv_file"):
            trials[name] = dcfg[f"{name}_csv_file"]
    seat = seat_settings(cfg) if "sit_stand" in trials else None
    meta, emg_raw, loaded = {}, {}, {}
    for name, path in trials.items():
        tr = read_cams_csv(path)
        loaded[name] = tr
        # walking direction is detected on gait only; other trials face the same way in CSLAB
        # (assumption: check the sit-to-stand and static trials in the 3D viewer)
        prog = None if name == "gait" else meta.get("gait", {}).get("progression_sign", documented)
        m = convert_trial(tr, out, stem=name, pelvis_marker=mcfg["pelvis"], foot_markers=feet,
                          progression=prog, marker_rename=dict(mcfg.get("rename", {})),
                          marker_fc=mcfg["lowpass_hz"], grf_fc=gcfg["lowpass_hz"],
                          grf_threshold=gcfg["threshold_N"], max_gap=mcfg["max_gap_frames"],
                          grf_decimate=gcfg["decimate"], seat=seat if name == "sit_stand" else None)
        if "seat" in m:
            print(f"{name}: seat {m['seat']}")
            if "warning" in m["seat"]:
                print(f"WARNING: {m['seat']['warning']}")
            ev = m["events"].get("seat")
            if ev:
                print(f"{name}: seat-off {ev['seat_off']} s, seat-on {ev['seat_on']} s")
        if name == "gait" and m["progression_sign"] != documented:
            print(f"WARNING: detected walking direction {m['progression_sign']:+d} differs from the "
                  f"documented direction {documented:+d} for a {subj.implanted_side} implant; check markers.")
        meta[name] = m
        il = tr.implant_loads()
        if not il.empty:
            cx, cy = plateau_center_of_pressure(il[["Fx", "Fy", "Fz"]].to_numpy(), il[["Mx", "My", "Mz"]].to_numpy())
            write_storage(out / f"{name}_implant.sto", il.assign(cop_x_mm=cx, cop_y_mm=cy), name=f"{name}_implant")
        cols = mcfg.get("emg_columns") or tr.columns.emg
        if cols:
            emg_raw[name] = tr.data[[tr.columns.time] + cols].rename(columns={tr.columns.time: "time"})

    # static pose: stillest window of the chosen trial
    st = loaded[cfg["static"]["source"]]
    tm, mk = st.markers()
    t0, t1, speed = stillest_window(tm, mk, cfg["static"]["window_s"])
    sel = (tm >= t0) & (tm <= t1)
    R = lab_to_opensim(meta["gait"]["progression_sign"])
    mk_os = markers_to_opensim(tm[sel], {k: v[sel] for k, v in mk.items()}, R, max_gap=mcfg["max_gap_frames"],
                               fc=None, rename=dict(mcfg.get("rename", {})))
    write_trc(out / "static.trc", tm[sel], mk_os)
    meta["static"] = {"source": cfg["static"]["source"], "t0": t0, "t1": t1, "mean_marker_speed_mm_s": speed}
    print(f"static window {t0:.3f}-{t1:.3f} s, mean marker speed {speed:.1f} mm/s")
    if speed > 20.0:
        print("WARNING: no quiet-standing period found (mean marker speed > 20 mm/s); "
              "scaling on this window is unreliable. Use a Two Legged Stance trial when available.")

    if emg_raw:
        fs = loaded["gait"].analog_rate
        for name, env in envelopes_for_trials(emg_raw, fs).items():
            write_storage(out / f"{name}_emg_env.sto", env[["time"] + [c for c in env.columns if c != "time"]],
                          name=f"{name}_emg_env")
    _common.dump(out / "conversion_meta.json", meta)
    # provenance: one record per trial and one for the static pose (see kneemsfe.provenance)
    from kneemsfe.provenance import STATIC, Provenance
    prov = Provenance(_common.work_dir(cfg))
    for name, path in trials.items():
        outs = {k: out / f"{name}{sfx}" for k, sfx in (("trc", ".trc"), ("grf", "_grf.mot"), ("implant", "_implant.sto"))}
        prov.record("convert", name, inputs={"csv": path}, outputs={k: v for k, v in outs.items() if v.exists()})
    prov.record("convert", STATIC, inputs={"csv": trials[cfg["static"]["source"]]},
                outputs={"static_trc": out / "static.trc"}, params=meta["static"])
    print(f"OpenSim inputs written to {out}")
    for name in trials:
        ev = meta[name].get("events", {})
        side = subj.implanted_side
        if side in ev:
            print(f"{name}: {side} (implanted) stance intervals: {ev[side]['stance_intervals']}")


if __name__ == "__main__":
    main()
