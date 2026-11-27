#!/usr/bin/env python
"""Knee alignment and contact locations from a Grand Challenge subject-specific model (JW, SC).

Usage:  python scripts/14_gc_knee_geometry.py --config config/gc_jw.toml

Reads [data] gc_model_file (JW: fourth competition "OpenSim Model.zip"; SC: third competition
"Geometry Data.zip"), computes the frontal-plane
alignment (and its femoral/tibial split) and the medial/lateral condylar contact locations with
kneemsfe.gc.implant_geometry, and writes <work_dir>/knee_geometry.json. The values are entered in
[model.personalization] of the config by hand, with this file cited as the source.
"""
from __future__ import annotations

import argparse
import json

import _common

from kneemsfe.gc.implant_geometry import knee_geometry


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    a = ap.parse_args()
    cfg = _common.load_config(a.config)
    z = cfg["data"].get("gc_model_file")
    if not z:
        raise SystemExit("[data] gc_model_file is not set for this subject")
    g = knee_geometry(z)
    out = _common.work_dir(cfg) / "knee_geometry.json"
    _common.dump(out, g)
    print(json.dumps({k: g[k] for k in ("hka_varus_deg", "femoral_component_varus_deg", "tibial_tray_varus_deg",
                                         "medial_contact_mm", "lateral_contact_mm", "medial_is_plus_z")},
                     indent=1))
    print(f"written {out}")


if __name__ == "__main__":
    main()
