"""Prepare the Lerner et al. (2015) medial-lateral knee model for Grand Challenge marker data.

Edits (text level, OpenSim 3.0 file; OpenSim 4.x upgrades the file on load):
1. Rename the left tibiofemoral CustomJoint, which the distributed file names "knee_r" for both
   sides, to "knee_l" (component names must be unique).
2. Add the Grand Challenge markers. Anatomical markers are placed on bony landmarks found in the
   model's own bone meshes (rules below) plus a skin/marker offset; cluster and upper-body markers
   get initial positions near their segment surface and are relocated by the OpenSim
   MarkerPlacer from the static trial (all markers are added with fixed = false).

Body frames (Gait2392 family): X anterior, Y superior, Z right. Left-side markers mirror the right
side (z -> -z); the Gait2392 left meshes are mirror images of the right meshes.

Medial/lateral contact forces in this model (structure of the distributed file): the tibia hangs
from the medial condyle body (med_cond_joint_r -> med_cond_weld_r -> tibial_plat_r -> tibia_r)
and the lateral condyle body is welded to the tibial plateau by a WeldConstraint. Joint reaction
analysis therefore gives: total = knee_r (child sagittal_articulation_frame_r), medial =
med_cond_joint_r, lateral = lat_cond_joint_r. Check: medial + lateral = total.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .vtp import read_vtp_points

SKIN_MM = 10.0       # bone surface to marker centre for anatomical markers (assumption)
CLUSTER_MM = 25.0    # initial offset of cluster markers from the bone surface (relocated by MarkerPlacer)


@dataclass
class MarkerDef:
    name: str
    body: str
    location: tuple[float, float, float]
    kind: str      # "anatomical" | "cluster" | "upper_body"
    rule: str


def _surface(pts, y0, direction, band=0.012, offset_mm=0.0):
    """Point of a mesh slice |y - y0| < band that is furthest along `direction`, pushed outward."""
    d = np.asarray(direction, float)
    d /= np.linalg.norm(d)
    sl = pts[np.abs(pts[:, 1] - y0) < band]
    if len(sl) == 0:
        raise ValueError(f"empty slice at y={y0}")
    p = sl[np.argmax(sl @ d)]
    return p + d * offset_mm * 1e-3


def _extreme(pts, mask, direction, offset_mm=0.0):
    d = np.asarray(direction, float)
    d /= np.linalg.norm(d)
    sub = pts[mask(pts)]
    p = sub[np.argmax(sub @ d)]
    return p + d * offset_mm * 1e-3


def right_side_markers(geom: Path) -> list[MarkerDef]:
    g = lambda f: read_vtp_points(geom / f)  # noqa: E731
    pel, fem, tib, fib = g("pelvis.vtp"), g("femur_r.vtp"), g("tibia_r.vtp"), g("fibula_r.vtp")
    foot, toes, pat = g("foot.vtp"), g("bofoot.vtp"), g("pat.vtp")
    A, L, M = "anatomical", "cluster", "upper_body"
    out = []

    def add(name, body, p, kind, rule):
        out.append(MarkerDef(name, body, tuple(float(v) for v in p), kind, rule))

    add("R.Asis", "pelvis", _extreme(pel, lambda p: p[:, 0] > -0.01, (0, 0, 1), SKIN_MM) + [0.005, 0, 0],
        A, "most lateral pelvis-mesh point within 1 cm of the most anterior point; +10 mm lateral, +5 mm anterior")
    add("R.Psis", "pelvis", _extreme(pel, lambda p: p[:, 1] > 0.0, (-1, 0, 0), SKIN_MM),
        A, "most posterior pelvis-mesh point above the pelvis origin; +10 mm posterior")
    add("R.Knee.Lateral", "femur_r", _extreme(fem, lambda p: p[:, 1] < -0.40, (0, 0, 1), SKIN_MM),
        A, "most lateral point of the distal 3 cm of the femur mesh; +10 mm lateral")
    add("R.Knee.Medial", "femur_r", _extreme(fem, lambda p: p[:, 1] < -0.40, (0, 0, -1), SKIN_MM),
        A, "most medial point of the distal 3 cm of the femur mesh; +10 mm medial")
    add("R.Ankle.Lateral", "tibia_r", _extreme(fib, lambda p: p[:, 1] < -0.40, (0, 0, 1), SKIN_MM),
        A, "most lateral point of the distal fibula mesh (y < -0.40 m); +10 mm lateral")
    add("RankleMedial", "tibia_r", _extreme(tib, lambda p: p[:, 1] < -0.39, (0, 0, -1), SKIN_MM),
        A, "most medial point of the distal tibia mesh (y < -0.39 m); +10 mm medial (data name 'RankleMedial')")
    add("R.Heel", "calcn_r", _extreme(foot, lambda p: p[:, 1] < 0.02, (-1, 0, 0), SKIN_MM),
        A, "most posterior foot-mesh point below 2 cm; +10 mm posterior")
    add("R.Toe", "toes_r", _extreme(toes, lambda p: p[:, 1] > np.median(p[:, 1]), (1, 0, 0), SKIN_MM),
        A, "most anterior point of the upper half of the toes mesh (toe tip); +10 mm anterior. "
           "Static heel-toe distances of about 290-300 mm indicate a toe-tip marker, not the metatarsal heads")
    add("R.Patella", "patella_r", _extreme(pat, lambda p: np.ones(len(p), bool), (1, 0, 0), SKIN_MM),
        A, "most anterior patella-mesh point; +10 mm anterior")
    # cluster markers: initial guesses on the segment surface, relocated by MarkerPlacer
    al = (1, 0, 1)
    for nm, y0, d in (("R.Thigh.Superior", -0.12, al), ("R.Thigh.Inferior", -0.28, al),
                      ("R.Thigh.Lateral", -0.20, (0, 0, 1))):
        add(nm, "femur_r", _surface(fem, y0, d, offset_mm=CLUSTER_MM), L, f"femur surface at y={y0} m; +25 mm")
    for nm, y0, d in (("R.Shank.Superior", -0.12, al), ("R.Shank.Inferior", -0.28, al),
                      ("R.Shank.Lateral", -0.20, (0, 0, 1))):
        src = np.vstack([tib, fib])
        add(nm, "tibia_r", _surface(src, y0, d, offset_mm=CLUSTER_MM), L, f"tibia/fibula surface at y={y0} m; +25 mm")
    for nm, sel, d in (("R.Midfoot.Medial", lambda p: np.abs(p[:, 0] - 0.10) < 0.02, (0, 0, -1)),
                       ("R.Midfoot.Lateral", lambda p: np.abs(p[:, 0] - 0.10) < 0.02, (0, 0, 1)),
                       ("R.Midfoot.Superior", lambda p: np.abs(p[:, 0] - 0.10) < 0.02, (0, 1, 0)),
                       ("R.Hindfoot", lambda p: np.abs(p[:, 0] - 0.03) < 0.02, (0, 1, 0))):
        add(nm, "calcn_r", _extreme(foot, sel, d, SKIN_MM), L, "foot-mesh surface; +10 mm (relocated by MarkerPlacer)")
    for nm, d in (("R.ToeMedial", (0, 0, -1)), ("R.ToeLateral", (0, 0, 1))):
        add(nm, "toes_r", _extreme(toes, lambda p: p[:, 0] < 0.02, d, SKIN_MM), L, "toes-mesh surface; +10 mm")
    return out


def upper_body_markers(geom: Path) -> list[MarkerDef]:
    spine, ribs = read_vtp_points(geom / "hat_spine.vtp"), read_vtp_points(geom / "hat_ribs.vtp")
    sac = read_vtp_points(geom / "sacrum.vtp")
    M = "upper_body"
    mid = lambda p: np.abs(p[:, 2]) < 0.012  # noqa: E731
    out = [
        MarkerDef("Sternum", "torso", tuple(_extreme(ribs, lambda p: mid(p) & (p[:, 1] > 0.36), (1, 0.3, 0), SKIN_MM)), M,
                  "anterior-superior midline of the rib cage (jugular notch region); +10 mm"),
        MarkerDef("Xiphoid", "torso", tuple(_extreme(ribs, lambda p: mid(p) & (np.abs(p[:, 1] - 0.22) < 0.02), (1, 0, 0), SKIN_MM)), M,
                  "anterior midline of the rib cage at y = 0.22 m; +10 mm"),
        MarkerDef("Neck", "torso", tuple(_extreme(spine, lambda p: np.abs(p[:, 1] - 0.43) < 0.01, (-1, 0, 0), SKIN_MM)), M,
                  "posterior spine at y = 0.43 m (C7 region); +10 mm"),
        MarkerDef("Thoracic", "torso", tuple(_extreme(spine, lambda p: np.abs(p[:, 1] - 0.25) < 0.01, (-1, 0, 0), SKIN_MM)), M,
                  "posterior spine at y = 0.25 m; +10 mm"),
        MarkerDef("Lumbar", "torso", tuple(_extreme(spine, lambda p: np.abs(p[:, 1] - 0.06) < 0.01, (-1, 0, 0), SKIN_MM)), M,
                  "posterior spine at y = 0.06 m; +10 mm"),
        MarkerDef("Sacral", "pelvis", tuple(_extreme(sac, lambda p: p[:, 1] > 0.0, (-1, 0, 0), SKIN_MM)), M,
                  "most posterior sacrum-mesh point above the pelvis origin; +10 mm"),
    ]
    for side, s in (("R", 1), ("L", -1)):
        p = _extreme(ribs, lambda q: (s * q[:, 2] > 0) & (q[:, 1] > 0.36), (0, 0.5, s), SKIN_MM)
        out.append(MarkerDef(f"{side}.Shoulder", "torso", tuple(p), M, "superolateral rib cage (acromion region); +10 mm"))
    return out


def mirror(defs: list[MarkerDef]) -> list[MarkerDef]:
    out = []
    for d in defs:
        if d.name == "RankleMedial":
            name = "L.Ankle.Medial"
        else:
            name = "L." + d.name[2:]
        body = d.body[:-2] + "_l" if d.body.endswith("_r") else d.body
        x, y, z = d.location
        out.append(MarkerDef(name, body, (x, y, -z), d.kind, d.rule + " (mirrored)"))
    return out


def marker_set(geom: Path) -> list[MarkerDef]:
    r = right_side_markers(Path(geom))
    return r + mirror(r) + upper_body_markers(Path(geom))


def marker_xml(defs: list[MarkerDef], indent: str = "\t\t\t\t") -> str:
    rows = []
    for d in defs:
        x, y, z = d.location
        rows.append(f'{indent}<Marker name="{d.name}">\n{indent}\t<body> {d.body} </body>\n'
                    f'{indent}\t<location> {x:.6f} {y:.6f} {z:.6f} </location>\n{indent}\t<fixed> false </fixed>\n'
                    f'{indent}</Marker>')
    return "\n".join(rows)


def build(src_osim: Path, geom: Path, out_osim: Path, name: str = "MedLat_Knee_Lerner_GC") -> list[MarkerDef]:
    text = Path(src_osim).read_text()
    # 1) unique name for the left tibiofemoral joint (it is the knee_r joint whose child is the left frame)
    i_left = text.find('<Body name="sagittal_articulation_frame_l">')
    j = text.find('<CustomJoint name="knee_r">', i_left)
    if i_left < 0 or j < 0:
        raise ValueError("left knee joint not found where expected")
    text = text[:j] + '<CustomJoint name="knee_l">' + text[j + len('<CustomJoint name="knee_r">'):]
    if text.count('<CustomJoint name="knee_r">') != 1:
        raise ValueError("expected exactly one knee_r joint after renaming")
    # 2) markers
    defs = marker_set(geom)
    text, n = re.subn(r"<MarkerSet>\s*<objects\s*/>",
                      "<MarkerSet>\n\t\t\t<objects>\n" + marker_xml(defs) + "\n\t\t\t</objects>", text, count=1)
    if n != 1:
        raise ValueError("empty MarkerSet not found")
    text = text.replace('<Model name="3DGaitModel_med-lat_knee_Lerner_et_al">', f'<Model name="{name}">', 1)
    Path(out_osim).write_text(text)
    return defs
