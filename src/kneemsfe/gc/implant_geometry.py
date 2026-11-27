"""Knee alignment and condylar contact locations from the Grand Challenge subject-specific OpenSim
models built from CT and implant CAD: JW ('OpenSim Model.zip', fourth competition, 'JW Right Leg
Model.osim') and SC ('Geometry Data.zip', third competition, 'SC Left Leg Model.osim').

In both models the femoral component and tibial tray are welded to their bones with the surgical
placement, the hip joint is at the femur origin, and the tibiofemoral joint is a reversed 6-DOF
joint (femoral component relative to the tray; X-Y-Z rotations, then translations). At the nominal
pose all knee rotations are zero and the superior-inferior translation puts both condyles in
contact with the insert (JW description: 20 N per compartment).

Medial is identified from the model's knee (femur) and ankle (tibia) epicondyle/malleolus markers,
not assumed: the JW description states ISB axes with Z medial, but the JW model's markers place
R.Knee.Medial at -Z and R.Knee.Lateral at +Z (and R.Asis at +Z of the pelvis), i.e. Z points right.

From the nominal pose, in the tibia frame (frontal plane = tibia Y-Z plane):
  - hka_varus_deg: angle between the femoral mechanical axis (hip centre to the femoral-component
    weld) and the tibial mechanical axis (ankle centre to tibia origin); > 0 varus (hip medial of
    the tibial-axis line), < 0 valgus;
  - femoral_component_varus_deg / tibial_tray_varus_deg: the split of that angle between the
    femoral component relative to the femoral axis and the tray relative to the tibial axis;
  - medial_contact_mm / lateral_contact_mm: medial-lateral distance of the distal-most points of the
    medial and lateral femoral condyles (contact at full extension) from the tibial mechanical axis.
Limitations: CT-based, non-weight-bearing geometry; contact assumed at the distal-most condylar
points; OpenSim 3 body-fixed X-Y-Z Euler convention for frame orientations.
"""
from __future__ import annotations

import re
import zipfile
from pathlib import Path

import numpy as np


def _rx(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def _ry(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def _rz(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def _xyz(v):
    return _rx(v[0]) @ _ry(v[1]) @ _rz(v[2])


def _bodies(text):
    """{body: (joint_type, joint_name, joint_xml, body_xml)} for OpenSim 3 models (joint inside body)."""
    out = {}
    for m in re.finditer(r'<Body name="([^"]+)">(.*?)</Body>', text, re.S):
        j = re.search(r'<(\w+Joint) name="([^"]+)">(.*?)</\1>', m.group(2), re.S)
        if j:
            out[m.group(1)] = (j.group(1), j.group(2), j.group(3), m.group(2))
    return out


def _vec(xml, tag):
    return np.array(list(map(float, re.search(f"<{tag}>([^<]+)</{tag}>", xml).group(1).split())))


def _vtp_points(text):
    a = re.search(r'Name="Points"[^>]*format="ascii"[^>]*>(.*?)</DataArray>', text, re.S)
    if not a:
        raise ValueError("only ASCII VTP point arrays are supported")
    return np.array(a.group(1).split(), float).reshape(-1, 3)


def _markers(text):
    out = {}
    for n, b in re.findall(r'<Marker name="([^"]+)">(.*?)</Marker>', text, re.S):
        body = re.search(r"<(?:body|socket_parent_frame)>\s*(?:/bodyset/)?([^<\s]+)\s*</", b).group(1)
        out[n] = (body, _vec(b, "location"))
    return out


def knee_geometry(archive: Path) -> dict:
    z = zipfile.ZipFile(archive)
    names = [n for n in z.namelist() if "__MACOSX" not in n]
    osim_name = next(n for n in names if n.endswith(".osim"))
    text = z.read(osim_name).decode()
    B = _bodies(text)
    fc = next(b for b in B if "femoral_component" in b.lower())
    tray = next(b for b in B if "tibial_tray" in b.lower())
    femur = re.search(r"<parent_body>\s*([^<\s]+)\s*</parent_body>", B[fc][2]).group(1)
    tibia = next(b for b, v in B.items() if re.search(r"<parent_body>\s*%s\s*</parent_body>" % tray, v[2]) and b.lower().startswith("tibia"))
    talus = next(b for b, v in B.items() if re.search(r"<parent_body>\s*%s\s*</parent_body>" % tibia, v[2]) and "talus" in b.lower())
    kx = B[tray][2]
    if "true" not in re.search(r"<reverse>([^<]+)</reverse>", kx).group(1):
        raise ValueError("expected a reversed knee joint (femoral component relative to tray)")
    ty_name = next(c for c in re.findall(r'<Coordinate name="([^"]+)">', kx) if "ty" in c)
    ty = float(re.search(r'<Coordinate name="%s">.*?<default_value>([^<]+)</default_value>' % ty_name, kx, re.S).group(1))
    # all positions in the tray frame T: knee rotations zero, femoral component = T + ty * Y
    p_fc = np.array([0.0, ty, 0.0])
    lf, Rf = _vec(B[fc][2], "location_in_parent"), _xyz(_vec(B[fc][2], "orientation_in_parent"))
    R_fem = Rf.T
    p_fem = p_fc - R_fem @ lf
    lt, Rt = _vec(B[tibia][2], "location_in_parent"), _xyz(_vec(B[tibia][2], "orientation_in_parent"))
    la = _vec(B[talus][2], "location_in_parent")
    to_tib = lambda p: Rt.T @ (p - lt)  # noqa: E731
    H, K, A = to_tib(p_fem), to_tib(p_fem + R_fem @ lf), to_tib(lt + Rt @ la)
    # medial direction (sign of Z) in the femur and tibia frames from the model markers
    mk = _markers(text)
    zsign = {}
    for body, R in ((femur, None), (tibia, None)):
        med = [v[1][2] for n, v in mk.items() if v[0] == body and "medial" in n.lower()]
        lat = [v[1][2] for n, v in mk.items() if v[0] == body and "lateral" in n.lower()]
        if not med or not lat:
            raise ValueError(f"no medial/lateral markers on {body}")
        zsign[body] = 1.0 if np.mean(med) > np.mean(lat) else -1.0
    s = zsign[tibia]
    fr = lambda v: np.degrees(np.arctan2(s * v[2], v[1]))  # noqa: E731  frontal angle from +Y, + medial
    fem_axis, tib_axis = H - K, -A                             # knee->hip, ankle->knee (tibia origin)
    fc_y = Rt.T @ np.array([0, 1.0, 0])                        # femoral component Y (parallel to tray Y)
    V = _vtp_points(z.read(next(n for n in names if n.lower().endswith(".vtp") and "femoral" in n.lower() and "component" in n.lower())).decode())
    Vt = (Rt.T @ ((V + p_fc) - lt).T).T
    c = to_tib(p_fc)
    # medial-lateral position measured perpendicular to the tibial mechanical axis in the frontal plane
    ax = tib_axis[1:] / np.linalg.norm(tib_axis[1:])
    ml = lambda P: s * (P[..., 2] - P[..., 1] * ax[1] / ax[0])  # noqa: E731  + medial, from the axis line
    out = {}
    for side, sel in (("medial", s * (Vt[:, 2] - c[2]) > 0), ("lateral", s * (Vt[:, 2] - c[2]) <= 0)):
        P = Vt[sel]
        low = P[np.argmin(P[:, 1])]
        band = P[P[:, 1] < low[1] + 0.001]
        out[side] = {"lowest_point_tibia_frame_mm": (low * 1000).round(2).tolist(),
                     "distance_from_tibial_axis_mm": float(abs(ml(band).mean()) * 1000), "n_band": int(len(band))}
    return {"source": f"{Path(archive).name}:{osim_name}", "bodies": {"femur": femur, "femoral_component": fc,
            "tray": tray, "tibia": tibia, "talus": talus}, "knee_ty_m": ty, "medial_is_plus_z": bool(s > 0),
            "hka_varus_deg": float(fr(fem_axis) - fr(tib_axis)),
            "femoral_component_varus_deg": float(fr(fem_axis) - fr(fc_y)),
            "tibial_tray_varus_deg": float(fr(fc_y) - fr(tib_axis)),
            "hip_knee_ankle_in_tibia_mm": {"hip": (H * 1000).round(1).tolist(), "knee": (K * 1000).round(1).tolist(),
                                           "ankle": (A * 1000).round(1).tolist()},
            "medial_contact_mm": out["medial"]["distance_from_tibial_axis_mm"],
            "lateral_contact_mm": out["lateral"]["distance_from_tibial_axis_mm"],
            "contact_detail": out}


jw_knee_geometry = knee_geometry   # backwards-compatible name
