"""Marker plausibility check against the static trial (segment rigidity).

Mislabeled or swapped markers occur in some Grand Challenge trials (e.g. SC_chairrise2: after
seat-off, L.ToeLateral reads about 1.3 m above the floor and L.Shank.Lateral about 0.8 m). Inverse
kinematics with such a marker drives the model into a wrong configuration (marker RMS above 0.2 m).

For the pelvis, thigh, shank, foot (calcaneus and toes as one segment) and torso markers (torso with a
wider tolerance, GROUP_TOL_MM, because spinal flexion changes its inter-marker distances),
the distance of each marker to every other marker of the segment is compared with the static
trial. A marker sample is rejected (set to NaN) when the median absolute change of these distances
exceeds `tol_mm`; with at least three partners, one corrupted marker does not raise the median for
the correct ones. Skin-mounted markers move relative to bone, so the tolerance is set well above
soft-tissue artifact (default 50 mm) and targets labeling errors, not soft-tissue motion. A marker
rejected in more than `whole_fraction` of the frames (default 0.2) is removed from the whole trial,
because intermittent gaps make inverse kinematics jump between solutions; this also covers a marker
re-attached at a different place after the static trial.
"""
from __future__ import annotations

import re
from itertools import combinations
from pathlib import Path

import numpy as np

MERGE = {"toes_r": "calcn_r", "toes_l": "calcn_l"}
CHECKED = ("pelvis", "femur_r", "femur_l", "tibia_r", "tibia_l", "calcn_r", "calcn_l", "torso")
# torso: spinal flexion and shoulder motion change inter-marker distances by several centimetres (chair
# rise), so a wider tolerance is used there; it still catches label swaps (DM: Sternum and Neck swapped,
# about 180 mm).
GROUP_TOL_MM = {"torso": 100.0}


def marker_groups(model_file: str | Path, min_size: int = 3) -> dict[str, list[str]]:
    """{segment: [marker names]} from the model's MarkerSet (OpenSim 4 XML, <body> or socket)."""
    text = Path(model_file).read_text()
    pairs = re.findall(r'<Marker name="([^"]+)">\s*<(?:body|socket_parent_frame)>\s*(?:/bodyset/)?(\S+?)\s*</', text)
    groups: dict[str, list[str]] = {}
    for name, body in pairs:
        groups.setdefault(MERGE.get(body, body), []).append(name)
    return {b: m for b, m in groups.items() if len(m) >= min_size and b in CHECKED}


def rigidity_outliers(static: dict[str, np.ndarray], trial: dict[str, np.ndarray], groups: dict[str, list[str]],
                      tol_mm: float = 50.0, min_partners: int = 2) -> dict[str, np.ndarray]:
    """{marker: boolean mask of rejected frames}. Positions in mm, arrays (N, 3) with NaN for gaps."""
    out = {}
    for seg, names in groups.items():
        tol = max(tol_mm, GROUP_TOL_MM.get(seg, tol_mm))
        names = [n for n in names if n in static and n in trial]
        if len(names) < min_partners + 1:
            continue
        d0 = {}
        for a, b in combinations(names, 2):
            v = np.nanmedian(np.linalg.norm(static[a] - static[b], axis=1))
            if np.isfinite(v):
                d0[(a, b)] = d0[(b, a)] = v
        for a in names:
            dev = []
            for b in names:
                if b == a or (a, b) not in d0:
                    continue
                dev.append(np.abs(np.linalg.norm(trial[a] - trial[b], axis=1) - d0[(a, b)]))
            if len(dev) < min_partners:
                continue
            dev = np.vstack(dev)                                  # partners x frames
            ok = np.isfinite(dev).sum(0) >= min_partners
            med = np.full(dev.shape[1], np.nan)
            med[ok] = np.nanmedian(dev[:, ok], axis=0)
            bad = ok & (med > tol)
            if bad.any():
                out[a] = bad
    return out


def fix_swaps(static: dict[str, np.ndarray], trial: dict[str, np.ndarray], groups: dict[str, list[str]],
              margin_mm: float = 50.0) -> tuple[dict[str, np.ndarray], dict]:
    """Undo pairwise label swaps within a segment. For markers a, b and the other markers p of the
    segment, a frame is swapped back when sum_p |d(a,p) - d0(b,p)| + |d(b,p) - d0(a,p)| is smaller
    than sum_p |d(a,p) - d0(a,p)| + |d(b,p) - d0(b,p)| by more than margin_mm and by at least half
    (d0 from the static trial). A swap keeps |a - b| unchanged, so the rigidity check alone can miss it
    (DM: Sternum and Neck)."""
    out = {k: v.copy() for k, v in trial.items()}
    report = {}
    for _, names in groups.items():
        names = [n for n in names if n in static and n in out]
        d0 = {(a, b): np.nanmedian(np.linalg.norm(static[a] - static[b], axis=1)) for a in names for b in names if a != b}
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                others = [p for p in names if p not in (a, b)]
                if len(others) < 2:
                    continue
                da = np.vstack([np.linalg.norm(out[a] - out[p], axis=1) for p in others])
                db = np.vstack([np.linalg.norm(out[b] - out[p], axis=1) for p in others])
                ra = np.array([d0[(a, p)] for p in others])[:, None]
                rb = np.array([d0[(b, p)] for p in others])[:, None]
                keep = np.nansum(np.abs(da - ra) + np.abs(db - rb), axis=0)
                swap = np.nansum(np.abs(da - rb) + np.abs(db - ra), axis=0)
                ok = np.isfinite(da).all(0) & np.isfinite(db).all(0)
                sel = ok & (swap < keep - margin_mm) & (swap < 0.5 * keep)
                if sel.any():
                    out[a][sel], out[b][sel] = trial[b][sel].copy(), trial[a][sel].copy()
                    report[f"{a}<->{b}"] = round(float(sel.mean()), 4)
    return out, report


def apply(static: dict[str, np.ndarray], trial: dict[str, np.ndarray], groups: dict[str, list[str]],
          tol_mm: float = 50.0, whole_fraction: float = 0.2) -> tuple[dict[str, np.ndarray], dict]:
    """Label swaps corrected (fix_swaps), then rejected samples set to NaN. Returns the cleaned markers and
    {marker or "a<->b": {"fraction": f, "removed": "whole trial" | "frames" | "swap corrected"}}."""
    trial, swaps = fix_swaps(static, trial, groups)
    bad = rigidity_outliers(static, trial, groups, tol_mm)
    cleaned = {k: v.copy() for k, v in trial.items()}
    n = len(next(iter(trial.values())))
    summary = {}
    for m, mask in sorted(bad.items()):
        frac = float(mask.sum()) / n
        whole = frac > whole_fraction
        cleaned[m][np.ones(n, bool) if whole else mask] = np.nan
        summary[m] = {"fraction": round(frac, 4), "removed": "whole trial" if whole else "frames"}
    for pair, frac in swaps.items():
        summary[pair] = {"fraction": frac, "removed": "swap corrected"}
    return cleaned, summary
