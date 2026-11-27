#!/usr/bin/env python
"""Grand Challenge trials -> OpenSim inputs in the layout used by 02_run_opensim.py.

Usage:  python scripts/01_gc_to_opensim.py --config config/gc_jw.toml

Reads [data] gc_zip_file (a competition's 'Synchronized Motion Data.zip', extracted once to
<work_dir>/gc_raw) or gc_root_dir (already unzipped), converts [data] trials and the static
trial, and writes to <work_dir>/opensim_inputs/:
  <trial>.trc, <trial>_grf.mot, <trial>_implant.sto, <trial>_meta.json, static.trc,
  conversion_meta.json (stance_intervals = implanted stances fully on force plates;
  seat events for chair rise), conversion_summary.csv
and one provenance record per trial in <work_dir>/provenance/ (hashes of the raw files, of the
converted files and of the converter code). Rerunning this script after a change to the data or
the converter makes every downstream OpenSim result stale until it is recomputed.

Marker check (kneemsfe.gc.marker_qc): in every dynamic trial, markers listed in [data]
exclude_markers are removed, and pelvis, thigh, shank and foot markers whose distances to the other
markers of their segment differ from the static trial by more than [data] marker_tol_mm (default 50)
are removed for those frames, or for the whole trial if that happens in more than 20 % of frames.
What was removed is stored in <trial>_meta.json ("marker_qc") and conversion_summary.csv.
"""
from __future__ import annotations

import argparse
import json
import shutil
import zipfile

import _common
import numpy as np
import pandas as pd

from kneemsfe.gc import marker_qc
from kneemsfe.gc.convert import convert_trial, write_trc
from kneemsfe.osimio.tables import read_trc
from kneemsfe.provenance import STATIC, Provenance


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = _common.load_config(args.config)
    subj = _common.subject(cfg)
    wd = _common.work_dir(cfg)
    dcfg = cfg["data"]
    if dcfg.get("gc_root_dir"):
        root = dcfg["gc_root_dir"]
    else:
        root = wd / "gc_raw"
        if not root.exists():
            with zipfile.ZipFile(dcfg["gc_zip_file"]) as z:
                members = [m for m in z.namelist() if "__MACOSX" not in m and "/EMG Data/" not in m
                           and not m.endswith("_trajectories.csv")]
                z.extractall(root, members)
            print(f"extracted to {root}")
    out = wd / "opensim_inputs"
    out.mkdir(parents=True, exist_ok=True)
    meta, rows = {}, []
    prov = Provenance(wd)
    groups = marker_qc.marker_groups(cfg["model"]["generic_model_file"])
    exclude = list(dcfg.get("exclude_markers", []))
    tol = float(dcfg.get("marker_tol_mm", 50.0))
    static_markers = None
    # [data] grf_sign = [sx, sy, sz]: sign of the lab-frame plate forces (requires grf_sign_source);
    # used to correct a reversed channel found by the mediolateral consistency check below.
    grf_sign = tuple(float(v) for v in dcfg.get("grf_sign", (1, 1, 1)))
    # Ground reaction force low-pass cutoff: by default the cutoff of the generalized coordinates in ID, SO and
    # JRA ([opensim] coordinate_cutoff_hz), so that forces and kinematics are filtered alike (Kristianslund et
    # al. 2012). Matched 6 Hz since 2026-11-19 (before: 15 Hz GRF, 6 Hz coordinates; residual force peak
    # 9.8-15.2 % -> 7.5-9.0 %, work/_container_checks/2026-11-19/filter/). [data] grf_cutoff_hz overrides.
    grf_fc = float(dcfg.get("grf_cutoff_hz", cfg["opensim"]["coordinate_cutoff_hz"]))
    if grf_sign != (1.0, 1.0, 1.0) and not dcfg.get("grf_sign_source"):
        raise SystemExit("[data] grf_sign needs grf_sign_source (evidence for the correction)")
    for tr in [dcfg["static_trial"]] + list(dcfg["trials"]):
        m = convert_trial(root, tr, subj.gc, out, grf_sign=grf_sign, grf_fc=grf_fc)
        mlc = m["checks"].get("grf_ml_consistency", {})
        if "ngait" in tr.lower() and mlc.get("fraction_all", 1.0) < 0.5:
            print(f"WARNING {tr}: mediolateral GRF points towards the pelvis in only {mlc['fraction_all']:.0%} of "
                  "single-support samples; check the sign of the Fy channel ([data] grf_sign)")
        qc = None
        if tr == dcfg["static_trial"]:
            static_markers = read_trc(out / f"{tr}.trc")[1]
        else:
            t_mk, mk, _ = read_trc(out / f"{tr}.trc")
            for name in exclude:
                if name in mk:
                    mk[name] = np.full_like(mk[name], np.nan)
            mk, flagged = marker_qc.apply(static_markers, mk, groups, tol)
            qc = {"excluded_by_config": [n for n in exclude if n in mk], "rejected": flagged, "tol_mm": tol}
            write_trc(out / f"{tr}.trc", t_mk, mk, rate=1.0 / np.median(np.diff(t_mk)))
            mf = out / f"{tr}_meta.json"
            mm = json.loads(mf.read_text())
            mm["marker_qc"] = qc
            mf.write_text(json.dumps(mm, indent=1, default=float))
            whole = [k for k, v in flagged.items() if v["removed"] == "whole trial"]
            if whole:
                print(f"{tr}: markers removed for the whole trial: {whole}")
        outs = {k: out / f"{tr}{sfx}" for k, sfx in (("trc", ".trc"), ("grf", "_grf.mot"), ("implant", "_implant.sto"),
                                                    ("meta", "_meta.json"), ("seat", "_seat_estimate.sto"))}
        prov.record("convert", tr, inputs={k: v for k, v in m["files"].items() if k != "emg"},
                    outputs={k: v for k, v in outs.items() if v.exists()},
                    params={"grf_sign": list(grf_sign), "grf_cutoff_hz": grf_fc, "grf_ml_consistency": mlc})
        ev = m.get("events", {})
        events = {f: {"stance_intervals": (m["implanted_stance_covered"] if f == subj.implanted_side
                                           else ev[f]["stance"]),
                      "heel_strike": ev[f]["heel_strike"], "toe_off": ev[f]["toe_off"]} for f in ev}
        if "seat" in m:
            events["seat"] = m["seat"]
        meta[tr] = {"events": events, "load_bodies": {}, "gait_cycles_implanted": m.get("gait_cycles_implanted", []),
                    "heading_deg": m["heading_deg"], "checks": m["checks"], "marker_qc": qc}
        rows.append({"trial": tr, "heading_deg": round(m["heading_deg"], 1),
                     "covered_stances": len(m.get("implanted_stance_covered", [])),
                     "covered_cycles": len(m.get("gait_cycles_implanted", [])),
                     "seat_off": (m.get("seat") or {}).get("seat_off"),
                     "grf_over_bw_median": round(m["checks"].get("median_total_vertical_grf_over_bw", float("nan")), 3),
                     "grf_ml_towards_pelvis": mlc.get("fraction_all"),
                     "grf_sign": ",".join(f"{v:g}" for v in grf_sign), "grf_cutoff_hz": grf_fc,
                     "implant_peak_bw": round(m.get("implant_peak_total_BW", float("nan")), 2),
                     "markers_removed": "; ".join(
                         [f"{k} ({v['removed']}, {v['fraction']:.0%})" for k, v in (qc or {}).get("rejected", {}).items()]
                         + ([f"{', '.join(qc['excluded_by_config'])} (config)"] if qc and qc["excluded_by_config"] else []))})
    shutil.copyfile(out / f"{dcfg['static_trial']}.trc", out / "static.trc")
    prov.record("convert", STATIC, inputs={"source": out / f"{dcfg['static_trial']}.trc"},
                outputs={"static_trc": out / "static.trc"}, params={"static_trial": dcfg["static_trial"]})
    meta["static"] = {"source": dcfg["static_trial"]}
    _common.dump(out / "conversion_meta.json", meta)
    df = pd.DataFrame(rows)
    df.to_csv(out / "conversion_summary.csv", index=False)
    print(df.to_string(index=False))
    print(f"OpenSim inputs written to {out}")


if __name__ == "__main__":
    main()
