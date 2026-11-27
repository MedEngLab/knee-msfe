"""Ground reaction forces: plate assignment (feet, seat), per-body combination, events.

Labels: "left" and "right" for the feet; "seat" for a stool or chair standing on a force
plate (CAMS-Knee Sit Down and Stand Up). A seat plate is either fixed in the configuration
or detected as the plate whose centre of pressure lies closest to a pelvis marker.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .signal import lowpass


def load_id(label: str) -> str:
    """Identifier used in .mot columns and ExternalLoads: left -> l, right -> r, others unchanged."""
    return {"left": "l", "right": "r"}.get(label, label)


def tare_plate(p: dict, fs: float, window_s: float = 0.2) -> tuple[dict, dict]:
    """Remove a constant offset (e.g. stool weight) from one plate.

    The offset is the mean force and origin moment over the window with the lowest mean
    vertical force. Returns the corrected plate {"F", "COP", "Tz"} and the offset
    {"F_N": (3,), "window_s": (t0_index, t1_index)}. Use only if the plate was not zeroed
    with the stool on it; check the offset against the stool weight.
    """
    F = np.nan_to_num(np.asarray(p["F"], float))
    P = np.nan_to_num(np.asarray(p["COP"], float))
    Tz = np.nan_to_num(np.asarray(p["Tz"], float)) * 1e3
    M = np.cross(P, F)
    M[:, 2] += Tz
    w = max(1, int(round(window_s * fs)))
    c = np.convolve(F[:, 2], np.ones(w) / w, mode="valid")
    i = int(np.argmin(c))
    F0, M0 = F[i:i + w].mean(axis=0), M[i:i + w].mean(axis=0)
    F, M = F - F0, M - M0
    z0 = float(np.median(P[:, 2]))
    with np.errstate(divide="ignore", invalid="ignore"):
        cop = np.column_stack([(z0 * F[:, 0] - M[:, 1]) / F[:, 2], (M[:, 0] + z0 * F[:, 1]) / F[:, 2],
                               np.full(len(F), z0)])
    cop[~np.isfinite(cop)] = 0.0
    tz = (M[:, 2] - (cop[:, 0] * F[:, 1] - cop[:, 1] * F[:, 0])) * 1e-3
    return {"F": F, "COP": cop, "Tz": tz}, {"F_N": F0.tolist(), "window_index": (i, i + w)}


def contact_intervals(fz: np.ndarray, threshold: float, min_len: int = 1) -> list[tuple[int, int]]:
    """(start, stop) indices where fz > threshold (stop exclusive)."""
    on = np.nan_to_num(np.asarray(fz, float)) > threshold
    d = np.diff(np.r_[0, on.astype(int), 0])
    return [(s, e) for s, e in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)) if e - s >= min_len]


@dataclass
class PlateContact:
    plate: int
    start: int
    stop: int
    foot: str            # "left" | "right" | "seat"
    distance_mm: float   # horizontal COP-to-marker distance used for the assignment (nan if fixed)


def assign_contacts(plates: dict[int, dict], t_analog: np.ndarray, foot_markers: dict[str, np.ndarray],
                    t_markers: np.ndarray, threshold: float = 20.0, min_len: int = 40,
                    fixed: dict[int, str] | None = None) -> list[PlateContact]:
    """Assign each plate-contact interval to the body whose marker is closest to the COP.

    plates: {k: {"F": (N,3), "COP": (N,3)}} at the analog rate (CSLAB, mm).
    foot_markers: {"left": (M,3), "right": (M,3)} e.g. heel or mid-foot marker, CSLAB mm.
        Add {"seat": pelvis_marker} to let a seat plate be detected automatically
        (only for trials with a seat; during walking the pelvis can lie over the stance foot).
    fixed: {plate: label} assigns every interval of that plate without a distance test
        (e.g. {2: "seat"} when the stool position is documented).
    """
    fixed = fixed or {}
    out = []
    for k, p in plates.items():
        for s, e in contact_intervals(p["F"][:, 2], threshold, min_len):
            if k in fixed:
                out.append(PlateContact(k, s, e, fixed[k], float("nan")))
                continue
            cop = np.nanmean(p["COP"][s:e, :2], axis=0)
            tm = 0.5 * (t_analog[s] + t_analog[e - 1])
            dist = {}
            for foot, m in foot_markers.items():
                xy = np.array([np.interp(tm, t_markers, m[:, i]) for i in (0, 1)])
                dist[foot] = float(np.hypot(*(xy - cop)))
            foot = min(dist, key=dist.get)
            out.append(PlateContact(k, s, e, foot, dist[foot]))
    return out


def combine_foot_grf(plates: dict[int, dict], contacts: list[PlateContact], n: int, fs: float,
                     fc: float | None = 15.0, threshold: float = 20.0, z0_mm: float | dict[str, float] = 0.0):
    """Per-body resultant force, centre of pressure and free moment (CSLAB).

    Always returns "left" and "right"; "seat" (or any other label) only if a contact carries it.
    z0_mm: plane of the reported centre of pressure, one value or {label: value}. For a seat,
    the seat height places the point on the seat surface; the wrench (point + free moment)
    is statically equivalent for any plane, so this choice does not change inverse dynamics.

    Plates assigned to a foot are summed through their moments about the lab origin,
    then the resultant is reduced to a centre of pressure on the plane z = z0_mm.
    Force and origin moment are low-pass filtered (fc, Hz) before the COP is computed,
    which avoids filtering the ill-conditioned COP near touch-down. Below ``threshold``
    the force, COP and torque are set to zero.

    Returns {foot: {"F": (n,3) N, "P": (n,3) mm, "T": (n,3) N mm about P (z only)}}.
    """
    out = {}
    labels = ["left", "right"] + sorted({c.foot for c in contacts} - {"left", "right"})
    for foot in labels:
        z0 = z0_mm.get(foot, 0.0) if isinstance(z0_mm, dict) else z0_mm
        F = np.zeros((n, 3))
        M = np.zeros((n, 3))  # N mm about lab origin
        for c in contacts:
            if c.foot != foot:
                continue
            p = plates[c.plate]
            sl = slice(c.start, c.stop)
            Fi = np.nan_to_num(p["F"][sl])
            Pi = np.nan_to_num(p["COP"][sl])
            Ti = np.zeros_like(Fi)
            Ti[:, 2] = np.nan_to_num(p["Tz"][sl]) * 1e3  # N m -> N mm
            F[sl] += Fi
            M[sl] += np.cross(Pi, Fi) + Ti
        if fc:
            F = lowpass(F, fs, fc)
            M = lowpass(M, fs, fc)
        Fz = F[:, 2]
        on = Fz > threshold
        P = np.zeros((n, 3))
        T = np.zeros((n, 3))
        P[on, 0] = (z0 * F[on, 0] - M[on, 1]) / Fz[on]
        P[on, 1] = (M[on, 0] + z0 * F[on, 1]) / Fz[on]
        P[on, 2] = z0
        T[on, 2] = M[on, 2] - (P[on, 0] * F[on, 1] - P[on, 1] * F[on, 0])
        F[~on] = 0.0
        out[foot] = {"F": F, "P": P, "T": T}
    return out


def gait_events(fz: np.ndarray, t: np.ndarray, threshold: float = 20.0, min_len: int = 40):
    """Heel strikes and toe offs (s) from one foot's vertical force."""
    iv = contact_intervals(fz, threshold, min_len)
    hs = [float(t[s]) for s, e in iv if s > 0]
    to = [float(t[e - 1]) for s, e in iv if e < len(fz)]
    return {"heel_strike": hs, "toe_off": to, "stance_intervals": [(float(t[s]), float(t[e - 1])) for s, e in iv]}


def seat_events(fz: np.ndarray, t: np.ndarray, threshold: float = 20.0, min_len: int = 40):
    """Seat-off (rising) and seat-on (sitting down) times (s) from the seat vertical force.

    Seat-off is the end of a seat-contact interval, seat-on its start; an interval that
    touches the start or end of the record yields only the event inside the record.
    """
    iv = contact_intervals(fz, threshold, min_len)
    return {"seat_on": [float(t[s]) for s, e in iv if s > 0],
            "seat_off": [float(t[e - 1]) for s, e in iv if e < len(fz)],
            "seated_intervals": [(float(t[s]), float(t[e - 1])) for s, e in iv]}


def split_load(d: dict, weights: dict[str, float]) -> dict[str, dict]:
    """Split one resultant (F, P, T) over several bodies by fixed fractions at the same point.

    Fractions must sum to 1. The total wrench is unchanged; only its distribution between
    the bodies (e.g. pelvis and both femurs for a seat load) follows the fractions.
    """
    tot = sum(weights.values())
    if not np.isclose(tot, 1.0):
        raise ValueError(f"load fractions sum to {tot}, not 1")
    return {b: {"F": w * d["F"], "P": d["P"].copy(), "T": w * d["T"]} for b, w in weights.items()}
