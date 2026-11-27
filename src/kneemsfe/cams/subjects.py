"""Static CAMS-Knee subject and implant data.

Values are transcribed from "Description of the complete CAMS-Knee datasets",
version 1.1 (8 Feb 2023), Tables 1, 3 and 4, and (for K8L only) Table 2.
Re-check any value against the PDF shipped with the data before publication.

Known inconsistency: the K3R tibial Z-axis y-component is printed as -0.0130 in Table 4,
but orthogonality with the published X and Y axes implies about -0.0156 (Y.Z = -0.0026
with the printed value). The printed value is kept; ``T_jwi_to_ct(..., orthonormalize=True)``
projects the rotation onto the nearest orthonormal matrix (same handedness).

Coordinate systems (description v1.1):
  CSJWI_TIB  instrumented-implant system; loads reported here. Anatomical axes:
             X medial->lateral, Y posterior->anterior, Z inferior->superior.
             Right-handed for right knees, LEFT-handed for left knees.
  CSJWI_FEM  femoral component system (same handedness rule).
  CSLMB_*    implant systems used for fluoroscopic kinematics; right-handed for both sides.
  CSCT       CT image system (landmarks, implantation).
  CSLAB      lab system: origin at the centre of FP3, Y along the walkway from FP1 to FP5,
             Z up, X by the right-hand rule.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass(frozen=True)
class Subject:
    sid: str
    sex: str
    age: int
    height_cm: float
    body_mass_kg: float
    implanted_side: str          # "left" | "right"
    femoral_component: str       # "M" | "M+"
    posterior_tibial_slope_deg: float
    # CSJWI origin [mm] and unit axes expressed in CSCT (Table 4)
    jwi_fem_in_ct: dict = field(repr=False)
    jwi_tib_in_ct: dict = field(repr=False)
    landmarks_ct_mm: dict = field(default_factory=dict, repr=False)


def _cs(origin, x, y, z):
    return {"origin": np.array(origin, float), "x": np.array(x, float),
            "y": np.array(y, float), "z": np.array(z, float)}


SUBJECTS: dict[str, Subject] = {
    "K1L": Subject("K1L", "m", 70, 175, 101.5, "left", "M+", 5.0,
                   _cs([119.5260, -128.9620, -752.6720], [0.99965, -0.007616, 0.0254367],
                       [-0.00243316, -0.980234, -0.197823], [-0.0264409, -0.197691, 0.979905]),
                   _cs([119.820084, -137.935540, -773.672877], [0.999427, 0.006972, 0.033122],
                       [0.009055, -0.997961, -0.063184], [-0.032614, -0.063448, 0.997452])),
    "K2L": Subject("K2L", "m", 78, 169, 90.8, "left", "M+", 11.0,
                   _cs([101.297, -124.986, 472.930], [0.992702, 0.120182, -0.0100327],
                       [0.116578, -0.977577, -0.175364], [0.0308833, -0.172915, 0.984453]),
                   _cs([103.206022, -142.28882, 453.6557], [0.990450, 0.135526, -0.025277],
                       [0.137586, -0.983335, 0.118840], [0.008750, 0.121183, 0.992590])),
    "K3R": Subject("K3R", "m", 77, 173, 100.3, "right", "M+", 10.0,
                   _cs([-94.771, -111.721, -855.238], [-0.98971, 0.137963, -0.0379556],
                       [-0.129912, -0.977562, -0.165811], [-0.0599801, -0.159174, 0.985423]),
                   _cs([-96.186991, -126.435802, -876.344584], [-0.991545, 0.127620, -0.023489],
                       [-0.127195, -0.991700, -0.018790], [-0.025692, -0.0130, 0.999547])),
    "K5R": Subject("K5R", "m", 65, 174, 95.6, "right", "M+", 7.0,
                   _cs([-86.445425, -135.172358, 568.472927], [-0.973897, 0.225451, 0.0264166],
                       [-0.226912, -0.970066, -0.0865152], [0.00612095, -0.0902531, 0.995898]),
                   _cs([-88.769255, -144.785120, 548.024264], [-0.973696, 0.227635, 0.010014],
                       [-0.227686, -0.973725, -0.004271], [0.008778, -0.006439, 0.999937])),
    "K7L": Subject("K7L", "f", 80, 165, 66.5, "left", "M", 7.0,
                   _cs([103.126627, -131.110057, 502.012840], [0.997405, 0.0716995, 0.00643948],
                       [0.0717133, -0.997423, -0.00195904], [-0.0062824, -0.00241572, 0.999977]),
                   _cs([103.409011, -142.323896, 484.917609], [0.997785, 0.065533, -0.011403],
                       [0.066045, -0.996433, 0.052522], [0.007920, 0.053159, 0.998553])),
    "K8L": Subject("K8L", "m", 76, 175, 78.8, "left", "M+", 11.0,
                   _cs([100.152242, -125.782290, 469.639016], [0.987754, 0.1553, -0.0150367],
                       [0.152606, -0.981672, -0.114165], [0.0324913, -0.110474, 0.993347]),
                   _cs([102.268343, -140.304643, 449.560131], [0.988289, 0.150247, -0.026602],
                       [0.151956, -0.984949, 0.082370], [0.013826, 0.085448, 0.996246]),
                   # Table 2, implanted (left) side only; CSCT, mm.
                   landmarks_ct_mm={
                       "l_hip_center": np.array([96.9, -136.0, 896.5]),
                       "l_knee_center": np.array([101.4, -129.4, 474.1]),
                       "l_ankle_center": np.array([67.1, -116.5, 52.5]),
                       "l_med_epicondyle": np.array([60.0, -131.8, 473.9]),
                       "l_lat_epicondyle": np.array([142.8, -127.1, 474.3]),
                   }),
}


# Table 3: T_{JWI->LMB} per component and side. Translation in mm.
# Femur M exists only for a left knee (K7L); "No subject" for right knees.
_T_JWI_TO_LMB = {
    ("tib", "right"): [[0, -1, 0, 0.0], [0, 0, 1, 72.1100], [-1, 0, 0, 0.0]],
    ("tib", "left"): [[0, 1, 0, 0.0], [0, 0, 1, 72.1100], [-1, 0, 0, 0.0]],
    ("fem_M+", "right"): [[0, -1, 0, 2.3724], [0, 0, 1, -0.4520], [-1, 0, 0, 0.0]],
    ("fem_M+", "left"): [[0, 1, 0, -2.3724], [0, 0, 1, -0.4520], [-1, 0, 0, 0.0]],
    ("fem_M", "left"): [[0, 1, 0, -3.8592], [0, 0, 1, -1.6910], [-1, 0, 0, 0.0]],
}


def T_jwi_to_lmb(component: str, side: str, femoral_size: str | None = None) -> np.ndarray:
    """4x4 homogeneous transform from CSJWI to CSLMB (Table 3).

    component: "tib" or "fem"; femoral_size required for "fem" ("M" or "M+").
    """
    side = side.lower()
    if component == "tib":
        key = ("tib", side)
    elif component == "fem":
        if femoral_size not in ("M", "M+"):
            raise ValueError("femoral_size must be 'M' or 'M+' for the femoral component")
        key = (f"fem_{femoral_size}", side)
    else:
        raise ValueError("component must be 'tib' or 'fem'")
    if key not in _T_JWI_TO_LMB:
        raise KeyError(f"No Table 3 transform for {key} (no subject with this combination)")
    T = np.eye(4)
    T[:3, :] = np.array(_T_JWI_TO_LMB[key], float)
    return T


def T_jwi_to_ct(subject: Subject, component: str, orthonormalize: bool = False) -> np.ndarray:
    """4x4 transform from CSJWI to CSCT built from Table 4 (axes as columns).

    For left knees the rotation part has determinant -1 (left-handed CSJWI).
    orthonormalize=True replaces the rotation by the nearest orthonormal matrix with the
    same determinant sign (SVD), absorbing rounding in the printed table.
    """
    cs = subject.jwi_tib_in_ct if component == "tib" else subject.jwi_fem_in_ct
    T = np.eye(4)
    T[:3, 0], T[:3, 1], T[:3, 2] = cs["x"], cs["y"], cs["z"]
    T[:3, 3] = cs["origin"]
    if orthonormalize:
        U, _, Vt = np.linalg.svd(T[:3, :3])
        T[:3, :3] = U @ Vt
    return T


def frontal_hka_deg(subject: Subject) -> float:
    """Hip-knee-ankle angle of the implanted leg in the CT frontal (x-z) plane, degrees.

    180 deg = straight mechanical axis. Uses Table 2 landmarks; available for K8L only
    in this module. Sign interpretation (varus/valgus) depends on side and is left to
    the caller. CSCT orientation inferred from landmarks: x left-right, z superior.
    """
    p = "l_" if subject.implanted_side == "left" else "r_"
    lm = subject.landmarks_ct_mm
    try:
        hip, knee, ankle = lm[p + "hip_center"], lm[p + "knee_center"], lm[p + "ankle_center"]
    except KeyError as exc:
        raise KeyError(f"Landmarks not transcribed for {subject.sid}: {exc}") from None
    a = (hip - knee)[[0, 2]]
    b = (ankle - knee)[[0, 2]]
    cosang = np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
    return float(np.degrees(np.arccos(np.clip(cosang, -1.0, 1.0))))
