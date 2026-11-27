"""Convert CAMS-Knee trials into OpenSim inputs (TRC, GRF MOT, ExternalLoads)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from ..cams.frames import lab_to_opensim
from ..cams.io import CamsTrial
from ..grf import assign_contacts, combine_foot_grf, gait_events, load_id, seat_events, split_load, tare_plate
from ..signal import fill_gaps, lowpass
from .tables import write_storage, write_trc


def progression_sign(t: np.ndarray, pelvis_marker: np.ndarray) -> int:
    """+1 if the pelvis marker moves toward +Y_lab over the trial, else -1."""
    y = pelvis_marker[:, 1]
    ok = np.isfinite(y)
    if ok.sum() < 2:
        raise ValueError("pelvis marker has fewer than two valid samples")
    return 1 if (y[ok][-1] - y[ok][0]) > 0 else -1


def markers_to_opensim(t, markers: dict[str, np.ndarray], R: np.ndarray, *, max_gap: int = 10,
                       fc: float | None = 6.0, rename: dict[str, str] | None = None):
    """Gap-fill, low-pass and rotate markers into the OpenSim ground frame (mm kept)."""
    fs = 1.0 / float(np.median(np.diff(t)))
    out = {}
    for name, xyz in markers.items():
        x = fill_gaps(xyz, t, max_gap)
        if fc:
            x = lowpass(x, fs, fc)
        out[(rename or {}).get(name, name)] = x @ R.T
    return out


def grf_table(t_analog: np.ndarray, feet: dict, R: np.ndarray, decimate: int = 1) -> pd.DataFrame:
    """Per-body load dict (CSLAB; N, mm, N mm) -> OpenSim MOT columns (N, m, N m).

    Column identifiers use load_id(label): ground_force_l_v*, ground_force_seat_pelvis_v*, ...
    """
    sl = slice(None, None, decimate)
    cols = {"time": t_analog[sl]}
    for foot, d in feet.items():
        s = load_id(foot)
        F = d["F"][sl] @ R.T
        P = d["P"][sl] @ R.T * 1e-3
        T = d["T"][sl] @ R.T * 1e-3
        for i, a in enumerate("xyz"):
            cols[f"ground_force_{s}_v{a}"] = F[:, i]
        for i, a in enumerate("xyz"):
            cols[f"ground_force_{s}_p{a}"] = P[:, i]
        for i, a in enumerate("xyz"):
            cols[f"ground_torque_{s}_{a}"] = T[:, i]
    return pd.DataFrame(cols)


def convert_trial(trial: CamsTrial, out_dir: str | Path, *, stem: str, pelvis_marker: str,
                  foot_markers: dict[str, str], progression: int | None = None,
                  marker_rename: dict[str, str] | None = None, marker_fc: float | None = 6.0,
                  grf_fc: float | None = 15.0, grf_threshold: float = 20.0, max_gap: int = 10,
                  grf_decimate: int = 2, seat: dict | None = None) -> dict:
    """Write <stem>.trc and <stem>_grf.mot; return metadata (events, progression, contacts).

    seat (sit-to-stand trials only), keys:
      plate      force plate under the stool (int); None -> detect with ``marker``
      marker     pelvis marker for automatic detection (used when plate is None)
      height_mm  seat height above the plate surface: plane of the reported seat COP
      bodies     {body: fraction} receiving the seat load, fractions summing to 1
                 (default {"pelvis": 1.0})
      tare       "none" | "min": subtract the stool's own weight (lowest-load window)
    Adds meta["load_bodies"] ({label: body} for the ExternalLoads file) and meta["seat"].
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tm, mk = trial.markers()
    if progression is None:
        progression = progression_sign(tm, mk[pelvis_marker])
    R = lab_to_opensim(progression)

    mk_os = markers_to_opensim(tm, mk, R, max_gap=max_gap, fc=marker_fc, rename=marker_rename)
    trc = write_trc(out_dir / f"{stem}.trc", tm, mk_os)

    meta = {"progression_sign": progression, "trc": str(trc), "R_lab_to_opensim": R.tolist()}
    plates = {k: trial.plate(k) for k in trial.used_plates(grf_threshold)}
    if plates:
        ta = trial.time
        fm = {foot: fill_gaps(mk[name], tm, max_gap) for foot, name in foot_markers.items()}
        fixed, z0, seat_meta = {}, 0.0, None
        if seat:
            sp = seat.get("plate")
            if sp is not None:
                sp = int(sp)
                if sp not in trial.columns.plates:
                    raise ValueError(f"seat plate {sp} not in the file (plates: {sorted(trial.columns.plates)})")
                if sp not in plates:
                    plates[sp] = trial.plate(sp)
                fixed[sp] = "seat"
            else:
                fm["seat"] = fill_gaps(mk[seat["marker"]], tm, max_gap)
            z0 = {"seat": float(seat.get("height_mm", 0.0))}
            seat_meta = {"plate": sp, "detected": sp is None, "tare": seat.get("tare", "none")}
            if sp is not None:
                fz_min = float(np.nanmin(plates[sp]["F"][:, 2]))
                seat_meta["min_vertical_force_N"] = fz_min
                if seat.get("tare", "none") == "min":
                    plates[sp], off = tare_plate(plates[sp], trial.analog_rate)
                    seat_meta["tare_offset_N"] = off["F_N"]
                elif fz_min > grf_threshold:
                    seat_meta["warning"] = (f"seat plate {sp} never unloads (min Fz {fz_min:.0f} N): the stool "
                                            "weight may be in the signal; set seat.tare = 'min' after checking")
        contacts = assign_contacts(plates, ta, fm, tm, threshold=grf_threshold, fixed=fixed)
        loads = combine_foot_grf(plates, contacts, len(ta), trial.analog_rate, fc=grf_fc,
                                 threshold=grf_threshold, z0_mm=z0)
        events = {f: gait_events(loads[f]["F"][:, 2], ta, grf_threshold) for f in ("left", "right")}
        load_bodies = {}
        if "seat" in loads:
            events["seat"] = seat_events(loads["seat"]["F"][:, 2], ta, grf_threshold)
            seat_meta["plates_assigned"] = sorted({c.plate for c in contacts if c.foot == "seat"})
            parts = split_load(loads.pop("seat"), dict(seat.get("bodies") or {"pelvis": 1.0}))
            for body, d in parts.items():
                loads[f"seat_{body}"] = d
                load_bodies[f"seat_{body}"] = body
        elif seat:
            seat_meta["warning"] = "no seat contact found; check seat.plate / seat.marker"
        df = grf_table(ta, loads, R, decimate=grf_decimate)
        mot = write_storage(out_dir / f"{stem}_grf.mot", df, name=f"{stem}_grf")
        meta.update({
            "grf_mot": str(mot),
            "contacts": [c.__dict__ for c in contacts],
            "events": events,
            "load_bodies": load_bodies,
        })
        if seat_meta is not None:
            meta["seat"] = seat_meta
    return meta


def stillest_window(t: np.ndarray, markers: dict[str, np.ndarray], duration_s: float = 0.5):
    """Start/end time of the window with the lowest mean marker speed (static-pose search)."""
    fs = 1.0 / float(np.median(np.diff(t)))
    w = max(2, int(round(duration_s * fs)))
    speed = np.nanmean([np.linalg.norm(np.gradient(m, axis=0), axis=1) * fs for m in markers.values()], axis=0)
    speed = np.nan_to_num(speed, nan=np.inf)
    c = np.convolve(speed, np.ones(w) / w, mode="valid")
    i = int(np.argmin(c))
    return float(t[i]), float(t[i + w - 1]), float(c[i])
