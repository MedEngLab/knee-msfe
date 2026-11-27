"""Rigid-body transforms used across CAMS-Knee coordinate systems.

Conventions
-----------
* A 4x4 matrix ``T_a_to_b`` maps homogeneous coordinates expressed in frame a to frame b:
  p_b = T_a_to_b @ [p_a, 1].  Vectors use a trailing 0 (translation ignored).
* Forces are polar vectors. Moments are pseudovectors: under a transform whose rotation
  part has det = -1 (left-handed <-> right-handed, e.g. left-knee CSJWI -> CSLMB) the
  transformed moment must be negated (description v1.1, supplementary Ex. 4).
"""
from __future__ import annotations

import numpy as np


def as_h(T: np.ndarray) -> np.ndarray:
    T = np.asarray(T, float)
    if T.shape == (3, 4):
        T = np.vstack([T, [0, 0, 0, 1]])
    if T.shape[-2:] != (4, 4):
        raise ValueError("expected (...,4,4) or (3,4) transform")
    return T


def invert(T: np.ndarray) -> np.ndarray:
    """Inverse of a rigid (or mirrored rigid) homogeneous transform; supports stacks."""
    T = as_h(T)
    R = T[..., :3, :3]
    t = T[..., :3, 3]
    Ri = np.linalg.inv(R)  # equals R^T for orthonormal R, valid also for det = -1
    out = np.zeros_like(T)
    out[..., :3, :3] = Ri
    out[..., :3, 3] = -np.einsum("...ij,...j->...i", Ri, t)
    out[..., 3, 3] = 1.0
    return out


def handedness(T: np.ndarray) -> float:
    """Determinant sign of the rotation part: +1 right-handed map, -1 mirror."""
    return float(np.sign(np.linalg.det(as_h(T)[..., :3, :3])))


def transform_points(T: np.ndarray, P: np.ndarray) -> np.ndarray:
    T = as_h(T)
    P = np.asarray(P, float)
    return np.einsum("...ij,...j->...i", T[..., :3, :3], P) + T[..., :3, 3]


def transform_vectors(T: np.ndarray, V: np.ndarray) -> np.ndarray:
    T = as_h(T)
    return np.einsum("...ij,...j->...i", T[..., :3, :3], np.asarray(V, float))


def transform_force_moment(T: np.ndarray, F: np.ndarray, M: np.ndarray):
    """Re-express a force and the moment about the same physical point in another frame.

    Only the basis changes; the reference point does not move (use ``shift_moment``
    to move the reference point). Mirrored transforms negate the moment.
    """
    T = as_h(T)
    R = T[..., :3, :3]
    s = np.sign(np.linalg.det(R))
    F2 = np.einsum("...ij,...j->...i", R, np.asarray(F, float))
    M2 = np.einsum("...ij,...j->...i", R, np.asarray(M, float))
    return F2, (s[..., None] if np.ndim(s) else s) * M2


def shift_moment(M_at_A: np.ndarray, F: np.ndarray, r_B_to_A: np.ndarray) -> np.ndarray:
    """Moment about point B of a force system given by (F, M_at_A).

    M_B = M_A + (A - B) x F, with ``r_B_to_A = A - B`` in the same frame and units
    consistent with the moment (e.g. metres for N m).
    """
    return np.asarray(M_at_A, float) + np.cross(np.asarray(r_B_to_A, float), np.asarray(F, float))


def lab_to_opensim(progression_sign: int) -> np.ndarray:
    """Rotation (3x3) from CSLAB to the OpenSim ground frame.

    CSLAB: Y along the walkway (FP1 -> FP5), Z up. OpenSim: X forward, Y up, Z to the right.
    ``progression_sign`` = +1 if walking toward +Y_lab (right-implant subjects per the
    description), -1 if toward -Y_lab (left-implant subjects).
    """
    if progression_sign not in (1, -1):
        raise ValueError("progression_sign must be +1 or -1")
    s = progression_sign
    x_os = np.array([0.0, s, 0.0])       # forward
    y_os = np.array([0.0, 0.0, 1.0])     # up
    z_os = np.cross(x_os, y_os)          # right
    return np.vstack([x_os, y_os, z_os])  # rows: OpenSim axes expressed in lab


def relative_pose(T_fem_to_lab: np.ndarray, T_tib_to_lab: np.ndarray) -> np.ndarray:
    """Pose of the femoral component in the tibial component frame: T_fem->tib."""
    return np.einsum("...ij,...jk->...ik", invert(T_tib_to_lab), as_h(T_fem_to_lab))


def sagittal_flexion_deg(T_fem_to_lab: np.ndarray, T_tib_to_lab: np.ndarray, side: str) -> np.ndarray:
    """Flexion angle between CSLMB component long axes in the femoral sagittal plane.

    CSLMB (description v1.1): Y along the stem/peg axis, Z medial, X posterior for right
    and anterior for left implants. The angle carries a constant offset set by the
    component peg geometry; use ``relative_pose`` to drive implant-level FE.
    Positive = flexion (tibial long axis tilted anteriorly relative to the femur).
    """
    Tf, Tt = as_h(T_fem_to_lab), as_h(T_tib_to_lab)
    yf, zf, xf = Tf[..., :3, 1], Tf[..., :3, 2], Tf[..., :3, 0]
    yt = Tt[..., :3, 1]
    anterior_f = xf if side.lower() == "left" else -xf
    # project onto plane normal to femoral ML axis
    def _proj(v):
        return v - np.sum(v * zf, axis=-1, keepdims=True) * zf
    yt_p = _proj(yt)
    return np.degrees(np.arctan2(np.sum(yt_p * anterior_f, axis=-1), np.sum(yt_p * yf, axis=-1)))
