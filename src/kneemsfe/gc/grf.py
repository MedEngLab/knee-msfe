"""Force plates to per-foot loads (lab frame).

Each contact interval of a plate is assigned to the foot whose mid-foot point (mean of heel
and toe markers) is closest to the centre of pressure, sample by sample; the interval takes
the majority foot and the agreement fraction is reported (below 0.9 suggests both feet on
one plate). Plates assigned to a foot are summed through their moments about the lab origin;
force and moment are low-pass filtered before the centre of pressure is computed.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
from scipy.signal import butter, sosfiltfilt


def lowpass(x: np.ndarray, fs: float, fc: float, order: int = 4) -> np.ndarray:
    sos = butter(order, fc / (0.5 * fs), output="sos")
    return sosfiltfilt(sos, x, axis=0)


def contact_intervals(fz: np.ndarray, threshold: float, min_len: int = 1) -> list[tuple[int, int]]:
    on = np.nan_to_num(np.asarray(fz, float)) > threshold
    d = np.diff(np.r_[0, on.astype(int), 0])
    return [(s, e) for s, e in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)) if e - s >= min_len]


@dataclass
class Contact:
    plate: int
    start: int
    stop: int
    foot: str
    agreement: float     # fraction of samples whose nearest foot equals the assigned foot
    t_start: float
    t_stop: float

    def as_dict(self):
        return asdict(self)


def midfoot(markers: dict[str, np.ndarray], side: str) -> np.ndarray:
    s = "R" if side == "right" else "L"
    return 0.5 * (markers[f"{s}.Heel"] + markers[f"{s}.Toe"])


def assign_contacts(t_grf, plates, t_mk, markers, threshold=20.0, min_len_s=0.05) -> list[Contact]:
    fs = 1.0 / float(np.median(np.diff(t_grf)))
    feet = {f: midfoot(markers, f) for f in ("left", "right")}
    feet_g = {f: np.column_stack([np.interp(t_grf, t_mk, m[:, i], left=np.nan, right=np.nan) for i in (0, 1)])
              for f, m in feet.items()}
    out = []
    for k, p in plates.items():
        for s, e in contact_intervals(p["F"][:, 2], threshold, int(min_len_s * fs)):
            cop = p["COP"][s:e, :2]
            d = np.column_stack([np.hypot(*(feet_g[f][s:e] - cop).T) for f in ("left", "right")])
            ok = np.all(np.isfinite(d), axis=1)
            if not ok.any():
                continue
            near = np.where(d[ok, 0] <= d[ok, 1], "left", "right")
            foot = "left" if (near == "left").mean() >= 0.5 else "right"
            out.append(Contact(k, s, e, foot, float((near == foot).mean()), float(t_grf[s]), float(t_grf[e - 1])))
    return out


def combine(t_grf, plates, contacts, fc: float | None = 15.0, threshold: float = 20.0):
    """{foot: {"F": N, "P": mm (z=0), "T": N mm (z only)}} at the plate rate, lab frame."""
    n = len(t_grf)
    fs = 1.0 / float(np.median(np.diff(t_grf)))
    out = {}
    for foot in ("left", "right"):
        F = np.zeros((n, 3))
        M = np.zeros((n, 3))
        for c in contacts:
            if c.foot != foot:
                continue
            p = plates[c.plate]
            sl = slice(c.start, c.stop)
            Fi, Pi = np.nan_to_num(p["F"][sl]), np.nan_to_num(p["COP"][sl])
            Ti = np.zeros_like(Fi)
            Ti[:, 2] = np.nan_to_num(p["Tz"][sl]) * 1e3
            F[sl] += Fi
            M[sl] += np.cross(Pi, Fi) + Ti
        if fc:
            F, M = lowpass(F, fs, fc), lowpass(M, fs, fc)
        on = F[:, 2] > threshold
        P = np.zeros((n, 3))
        T = np.zeros((n, 3))
        P[on, 0] = -M[on, 1] / F[on, 2]
        P[on, 1] = M[on, 0] / F[on, 2]
        T[on, 2] = M[on, 2] - (P[on, 0] * F[on, 1] - P[on, 1] * F[on, 0])
        F[~on] = 0.0
        out[foot] = {"F": F, "P": P, "T": T}
    return out


def foot_events(fz: np.ndarray, t: np.ndarray, threshold: float = 20.0, min_len_s: float = 0.05):
    """Heel strikes / toe offs (s) of one foot from its combined vertical force.

    Events at the first or last sample (contact already on, or still on) are not reported.
    """
    fs = 1.0 / float(np.median(np.diff(t)))
    iv = contact_intervals(fz, threshold, int(min_len_s * fs))
    return {"heel_strike": [float(t[s]) for s, e in iv if s > 0],
            "toe_off": [float(t[e - 1]) for s, e in iv if e < len(fz)],
            "stance": [(float(t[s]), float(t[e - 1])) for s, e in iv]}


def kinematic_contact(t_mk, markers, side: str, dz_mm: float = 25.0, v_mm_s: float = 400.0) -> np.ndarray:
    """Foot on the ground from markers: heel or toe within dz_mm of its trial floor level
    (5th percentile of its height) and moving slower than v_mm_s horizontally."""
    s = "R" if side == "right" else "L"
    on = np.zeros(len(t_mk), bool)
    for m in (f"{s}.Heel", f"{s}.Toe"):
        x = markers[m]
        z = x[:, 2]
        v = np.hypot(*np.gradient(x[:, :2], t_mk, axis=0).T)
        on |= (z < np.nanpercentile(z, 5) + dz_mm) & (v < v_mm_s)
    return on


def coverage_windows(t_mk, markers, t_grf, feet, threshold=20.0, min_len_s=0.1, tol_s=0.05):
    """Per foot: time windows in which that foot is either off the ground or on a force plate.

    Joint moments of one leg depend only on the loads applied distal to each joint (tree-
    structured model), so knee loads of the implanted leg need complete data for the
    implanted foot only; a contralateral foot off the plates affects the pelvis residuals and
    the contralateral leg. Plate contact is dilated by tol_s to absorb the timing difference
    between marker-based and force-based contact detection.
    Returns {"left": [...], "right": [...], "both": [...], "fraction_uncovered": {...}}.
    """
    fs = 1.0 / float(np.median(np.diff(t_mk)))
    w = max(1, int(round(tol_s * fs)))
    out, frac, bad_all = {}, {}, np.zeros(len(t_mk), bool)
    for f in ("left", "right"):
        plate_on = np.interp(t_mk, t_grf, (feet[f]["F"][:, 2] > threshold).astype(float)) > 0.5
        plate_on = np.convolve(plate_on.astype(float), np.ones(2 * w + 1), mode="same") > 0
        u = kinematic_contact(t_mk, markers, f) & ~plate_on
        frac[f] = float(u.mean())
        bad_all |= u
        iv = contact_intervals((~u).astype(float), 0.5, int(min_len_s * fs))
        out[f] = [(float(t_mk[s]), float(t_mk[e - 1])) for s, e in iv]
    iv = contact_intervals((~bad_all).astype(float), 0.5, int(min_len_s * fs))
    out["both"] = [(float(t_mk[s]), float(t_mk[e - 1])) for s, e in iv]
    out["fraction_uncovered"] = frac
    return out


def ml_consistency(t_grf, plates, t_mk, markers, min_fz: float = 200.0, other_max: float = 20.0,
                   min_samples: int = 30) -> dict:
    """Mediolateral force direction check, lab frame (Y horizontal-lateral), per plate.

    In single support on one plate (that plate's vertical force > min_fz N, every other plate
    < other_max N), the mediolateral reaction force in walking points from the centre of pressure
    towards the body (here the centroid of the pelvis markers) in most samples. Returns, per plate,
    the number of such samples and the fraction in which Fy has the sign of (pelvis Y - COP Y);
    "fraction_all" pools the plates. A fraction well below 0.5 indicates a reversed Fy channel.
    Not meaningful for tasks without single support (e.g., chair rise, two-leg stance).
    """
    names = [n for n in ("R.Asis", "L.Asis", "R.Psis", "L.Psis") if n in markers]
    if not names:
        return {}
    pel = np.nanmean(np.stack([markers[n] for n in names]), axis=0)[:, 1]
    ok = np.isfinite(pel)
    if ok.sum() < 2:
        return {}
    py = np.interp(t_grf, t_mk[ok], pel[ok])
    fz = {k: np.abs(np.nan_to_num(p["F"][:, 2])) for k, p in plates.items()}
    out, hit, tot = {}, 0, 0
    for k, p in plates.items():
        only = (fz[k] > min_fz) & np.all([fz[j] < other_max for j in plates if j != k], axis=0)
        if only.sum() < min_samples:
            continue
        towards = np.sign(np.nan_to_num(p["F"][only, 1])) == np.sign(py[only] - np.nan_to_num(p["COP"][only, 1]))
        out[str(k)] = {"n": int(only.sum()), "fraction_towards_pelvis": round(float(towards.mean()), 3)}
        hit += int(towards.sum()); tot += int(only.sum())
    if tot:
        out["fraction_all"] = round(hit / tot, 3)
        out["n_all"] = tot
    return out
