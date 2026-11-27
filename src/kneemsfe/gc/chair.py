"""Chair-rise trials: the chair is not on a force plate in the competition data.

Seat load is estimated from the vertical equation of motion with the pelvis marker centroid
as a proxy for the centre of mass:  F_seat,z = m (g + a_z) - sum(F_z,plates).
The proxy ignores trunk and arm motion relative to the pelvis, so the estimate is used only
to locate seat contact (seat-off, seat-on), not as an applied load. Inverse dynamics and
joint loads are valid only where the estimated seat load is near zero.
"""
from __future__ import annotations

import numpy as np

from .grf import contact_intervals, lowpass

G = 9.81
PELVIS = ("R.Asis", "L.Asis", "R.Psis", "L.Psis")


def seat_load(t_mk, markers, t_grf, plates, mass_kg: float, fc: float = 6.0):
    """(t_mk, estimated vertical seat load in N) at the marker rate."""
    fs = 1.0 / float(np.median(np.diff(t_mk)))
    z = np.nanmean([markers[m][:, 2] for m in PELVIS], axis=0) * 1e-3
    ok = np.isfinite(z)
    z = np.interp(t_mk, t_mk[ok], z[ok])
    az = np.gradient(np.gradient(lowpass(z, fs, fc), t_mk), t_mk)
    fz = sum(np.nan_to_num(p["F"][:, 2]) for p in plates.values())
    fz_mk = np.interp(t_mk, t_grf, lowpass(fz, 1.0 / float(np.median(np.diff(t_grf))), fc))
    return mass_kg * (G + az) - fz_mk


def seat_events(t, f_seat, mass_kg: float, frac: float = 0.05, min_len_s: float = 0.2):
    """Seated intervals where the estimated seat load exceeds frac * body weight."""
    fs = 1.0 / float(np.median(np.diff(t)))
    iv = contact_intervals(f_seat, frac * mass_kg * G, int(min_len_s * fs))
    seated = [(float(t[s]), float(t[e - 1])) for s, e in iv]
    off = [float(t[e - 1]) for s, e in iv if e < len(t)]
    on = [float(t[s]) for s, e in iv if s > 0]
    unloaded = []
    edges = [float(t[0])] + [x for se in seated for x in se] + [float(t[-1])]
    for a, b in zip(edges[::2], edges[1::2]):
        if b - a > min_len_s:
            unloaded.append((a, b))
    return {"seat_off": off, "seat_on": on, "seated": seated, "seat_unloaded": unloaded,
            "threshold_N": frac * mass_kg * G}
