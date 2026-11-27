"""Implied scale factors before running OpenSim: experimental marker-pair distances (static
trial) divided by the same distances on the generic model in its default pose.

The default-pose chain offsets are read from the model file by the caller (Lerner model:
hip, knee at 0 deg including the spline translations, back joint). Factors far from the
subject's height ratio point to a misplaced model marker or a wrong landmark choice.
"""
from __future__ import annotations

import numpy as np


def model_positions(defs, frames: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Marker positions in the pelvis frame; frames: body -> origin in the pelvis frame (default pose)."""
    return {d.name: frames[d.body] + np.asarray(d.location) for d in defs if d.body in frames}


def implied_factors(measurements, model_pos, exp_markers) -> list[dict]:
    """measurements: [{"name", "pairs": [[a, b], ...]}]; exp_markers: {name: (N,3) mm}."""
    out = []
    for m in measurements:
        fs = []
        for a, b in m["pairs"]:
            if a in model_pos and b in model_pos and a in exp_markers and b in exp_markers:
                de = np.nanmean(np.linalg.norm(exp_markers[a] - exp_markers[b], axis=1)) * 1e-3
                dm = np.linalg.norm(model_pos[a] - model_pos[b])
                fs.append(de / dm)
        out.append({"measurement": m["name"], "factor": float(np.mean(fs)) if fs else float("nan"),
                    "n_pairs": len(fs)})
    return out
