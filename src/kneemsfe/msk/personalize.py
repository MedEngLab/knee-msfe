"""Subject-specific frontal-plane alignment and compartment contact locations for the Lerner et al.
(2015) knee (Level 1 personalization).

Lerner et al. (2015) specify (i) tibiofemoral varus-valgus alignment as two frontal-plane rotations,
theta1 of the distal femoral component (femoral_cond) relative to the femur and theta2 of the tibia
relative to the tibial plateau, each one half of the alignment angle, and (ii) the medial-lateral
locations of the medial and lateral compartment contact points relative to the knee joint center
(generic: 20 mm medial and 20 mm lateral).

Model geometry used here (MedLat_Knee_Lerner_GC.osim, both sides):
  femur_weld_<s>      parent frame in femur at the knee; its orientation carries theta1
  tibial_plat_weld_<s> parent frame in tibial_plat; its orientation carries theta2
  med/lat_cond_joint_<s> parent frames in the sagittal articulation frame (SAF) at (0, -0.035, z)
  med_cond_weld_<s>   frame in med_cond at (0, 0.035, -z_med) placing tibial_plat at the SAF origin
  Lat_Cond_<s>_Constraint frame in lat_cond at (0, 0.035, -z_lat) closing the loop
The tibia's long axis passes through the SAF origin at zero coordinates, so contact offsets are
relative to the tibial mechanical axis. OpenSim Z points to the subject's right for both legs, so
medial is -Z for the right knee and +Z for the left; a varus rotation moves the ankle medially.

Offsets are applied to the scaled model in metres (not scaled with the femur afterwards).
"""
from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from pathlib import Path


def _frame(joint_el, which: str):
    """PhysicalOffsetFrame of a joint whose socket_<which> names it (which: parent|child)."""
    name = joint_el.find(f"socket_{which}_frame").text.strip()
    for f in joint_el.find("frames"):
        if f.get("name") == name:
            return f
    raise KeyError(f"{joint_el.get('name')}: frame {name} not found")


def _vec(el, tag):
    return [float(x) for x in el.find(tag).text.split()]


def _set(el, tag, v):
    el.find(tag).text = " ".join(f"{x:.8f}" for x in v)


def personalize(model_in: Path, model_out: Path, *, side: str, femoral_varus_deg: float, tibial_varus_deg: float,
                medial_contact_mm: float, lateral_contact_mm: float) -> dict:
    """Write a copy of `model_in` with the knee of `side` ("r"/"l") personalized.

    femoral_varus_deg (theta1) and tibial_varus_deg (theta2): frontal-plane rotations of the distal
    femoral component relative to the femur and of the tibia relative to the tibial plateau;
    > 0 varus, < 0 valgus; their sum is the varus-valgus alignment (180 deg minus Lerner's theta).
    Lerner et al. (2015) split a radiographic angle equally; implant-bone geometry can give the split.
    Contact offsets (mm, positive): medial and lateral contact points from the knee joint center,
    in the tibial plateau (sagittal articulation) frame, as in Lerner et al. (2015)."""
    s = side
    sign = 1.0 if s == "r" else -1.0                 # rotation about +X that moves the ankle medially
    med_z = -sign * medial_contact_mm / 1000.0       # right: medial = -Z
    lat_z = sign * lateral_contact_mm / 1000.0
    th1 = math.radians(femoral_varus_deg) * sign
    th2 = math.radians(tibial_varus_deg) * sign
    tree = ET.parse(model_in)
    root = tree.getroot()
    joints = {j.get("name"): j for j in root.iter() if j.get("name") and j.find("socket_parent_frame") is not None}
    before = {}
    f = _frame(joints[f"femur_weld_{s}"], "parent")
    before["theta1_rad"] = _vec(f, "orientation")
    _set(f, "orientation", [th1, 0.0, 0.0])
    f = _frame(joints[f"tibial_plat_weld_{s}"], "parent")
    before["theta2_rad"] = _vec(f, "orientation")
    _set(f, "orientation", [th2, 0.0, 0.0])
    for cond, z in (("med", med_z), ("lat", lat_z)):
        f = _frame(joints[f"{cond}_cond_joint_{s}"], "parent")
        t = _vec(f, "translation")
        before[f"{cond}_z_m"] = t[2]
        _set(f, "translation", [t[0], t[1], z])
    f = _frame(joints[f"med_cond_weld_{s}"], "parent")
    t = _vec(f, "translation")
    _set(f, "translation", [t[0], t[1], -med_z])
    found = False
    for c in root.iter("WeldConstraint"):
        if c.get("name", "").lower() != f"lat_cond_{s}_constraint":
            continue
        for fr in c.find("frames"):
            parent = fr.find("socket_parent").text.strip()
            if parent.endswith(f"lat_cond_{s}"):
                t = _vec(fr, "translation")
                _set(fr, "translation", [t[0], t[1], -lat_z])
                found = True
    if not found:
        raise KeyError(f"lat_cond_{s} frame of the WeldConstraint not found")
    tree.write(model_out, encoding="UTF-8", xml_declaration=True)
    return {"side": s, "femoral_varus_deg": femoral_varus_deg, "tibial_varus_deg": tibial_varus_deg,
            "medial_contact_mm": medial_contact_mm,
            "lateral_contact_mm": lateral_contact_mm, "before": before}


def check(model_path: Path, side: str) -> dict:
    """Frontal-plane hip-knee-ankle deviation (deg, + varus; femoral vs tibial mechanical axis, in the
    tibia frame) and contact offsets (mm, in the tibial plateau frame) at the default pose."""
    from .runner import require_opensim
    osim = require_opensim()
    m = osim.Model(str(model_path))
    st = m.initSystem()
    g = lambda frame, p=(0, 0, 0): frame.findStationLocationInGround(st, osim.Vec3(*p))  # noqa: E731
    tib = m.getBodySet().get(f"tibia_{side}")
    ground = m.getGround()
    v = lambda x: [x.get(i) for i in range(3)]  # noqa: E731
    to_tib = lambda frame: v(ground.findStationLocationInAnotherFrame(  # noqa: E731
        st, frame.findStationLocationInGround(st, osim.Vec3(0, 0, 0)), tib))
    H = to_tib(m.getBodySet().get(f"femur_{side}"))                       # hip centre
    K = to_tib(m.getBodySet().get(f"sagittal_articulation_frame_{side}"))  # knee joint centre
    A = to_tib(m.getJointSet().get(f"ankle_{side}").getParentFrame())      # ankle centre
    plat = m.getBodySet().get(f"tibial_plat_{side}")
    to_plat = lambda frame: v(ground.findStationLocationInAnotherFrame(  # noqa: E731
        st, frame.findStationLocationInGround(st, osim.Vec3(0, 0, 0)), plat))
    med, lat, Kp = (to_plat(m.getBodySet().get(f"{n}_{side}")) for n in ("med_cond", "lat_cond", "sagittal_articulation_frame"))
    medial_sign = -1.0 if side == "r" else 1.0
    fem = [H[i] - K[i] for i in range(3)]
    tibax = [K[i] - A[i] for i in range(3)]
    ang = lambda u: math.degrees(math.atan2(medial_sign * u[2], u[1]))  # noqa: E731  + = medial
    return {"hka_varus_deg": ang(fem) - ang(tibax),
            "medial_contact_mm": 1000 * medial_sign * (med[2] - Kp[2]),
            "lateral_contact_mm": -1000 * medial_sign * (lat[2] - Kp[2])}
