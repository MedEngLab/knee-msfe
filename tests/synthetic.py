"""Synthetic CAMS-Knee export_proc file with known ground truth (for tests and dry runs).

Mimics the documented layout: 2000 Hz rows; markers at 100 Hz (every 20th row, NaN
otherwise); implant loads at 100 Hz; fluoroscopy poses at 25 Hz; six force plates.
Subject walks toward -Y_lab (left implant).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

TRUE_COP_MM = (-5.0, 3.0)        # plateau CoP (x lateral+, y anterior+) in CSJWI_TIB
MARKERS = ["SACR", "LASI", "RASI", "LHEE", "RHEE", "LTOE", "RTOE", "LKNE", "RKNE"]


def make_csv(path: Path, duration: float = 2.0, gap_marker: str = "LKNE") -> Path:
    fs = 2000
    n = int(duration * fs)
    t = np.arange(n) / fs
    frame_a = np.arange(n)
    df = {"Time": t, "frame_a": frame_a}
    vid = frame_a % 20 == 0
    df["frame_v"] = np.where(vid, frame_a // 20, np.nan)
    v = 1.2  # m/s along -Y
    y_pel = 1500.0 - v * 1e3 * t
    offsets = {"SACR": (0, -100, 1000), "LASI": (120, 50, 1000), "RASI": (-120, 50, 1000),
               "LHEE": (90, -60, 60), "RHEE": (-90, -60, 60), "LTOE": (100, 150, 40), "RTOE": (-100, 150, 40),
               "LKNE": (110, 0, 500), "RKNE": (-110, 0, 500)}
    # walking toward -Y with Z up: subject's right = (-Y) x Z = -X, so left markers sit at +X
    for m, (dx, dy, dz) in offsets.items():
        x = dx * np.ones(n)
        y = y_pel - dy
        z = dz + 5 * np.sin(2 * np.pi * 1.0 * t)
        for ax, val in zip("XYZ", (x, y, z)):
            df[f"{m}_{ax}"] = np.where(vid, val, np.nan)
    gap = vid & (t > 0.50) & (t < 0.55)
    for ax in "XYZ":
        df[f"{gap_marker}_{ax}"] = np.where(gap, np.nan, df[f"{gap_marker}_{ax}"])

    # plates: left foot on FP2 (0.3-0.9 s), right foot on FP3 (0.8-1.4 s)
    stance = {2: ("LHEE", 0.3, 0.9), 3: ("RHEE", 0.8, 1.4)}
    for k in range(1, 7):
        fz = np.zeros(n)
        cop = np.zeros((n, 3))
        if k in stance:
            mk, a, b = stance[k]
            on = (t >= a) & (t <= b)
            s = (t[on] - a) / (b - a)
            fz[on] = 750.0 * np.sin(np.pi * s)
            dx, dy, _ = offsets[mk]
            cop[on, 0] = dx
            cop[on, 1] = np.interp(a + 0.1, t, y_pel) - dy
        fx = 0.1 * fz
        df.update({f"Ref_X_lab_{k}": np.zeros(n), f"Ref_Y_lab_{k}": np.zeros(n), f"Ref_Z_lab_{k}": np.zeros(n),
                   f"Fx_lab_{k}": fx, f"Fy_lab_{k}": np.zeros(n), f"Fz_lab_{k}": fz,
                   f"COPx_lab_{k}": cop[:, 0], f"COPy_lab_{k}": cop[:, 1], f"COPz_lab_{k}": cop[:, 2],
                   f"Tz_lab_{k}": np.zeros(n),
                   f"COPx_lab_IfB_{k}": cop[:, 0], f"COPy_lab_IfB_{k}": cop[:, 1], f"COPz_lab_IfB_{k}": cop[:, 2],
                   f"Tz_lab_IfB_{k}": np.zeros(n)})

    # implant loads at 100 Hz (offset by 7 rows from the video frames), CSJWI_TIB
    imp = (frame_a % 20 == 7)
    Fz = -(2000.0 * np.sin(np.pi * np.clip((t - 0.3) / 0.6, 0, 1)) + 50.0)
    Fx, Fy = 0.05 * Fz, -0.1 * Fz
    x, y = TRUE_COP_MM
    Mx, My, Mz = y * Fz / 1e3, -x * Fz / 1e3, 0.5 * np.ones(n)
    for c, val in (("Fx", Fx), ("Fy", Fy), ("Fz", Fz), ("Mx", Mx), ("My", My), ("Mz", Mz)):
        df[c] = np.where(imp, val, np.nan)
    df["Fres"] = np.where(imp, np.sqrt(Fx ** 2 + Fy ** 2 + Fz ** 2), np.nan)
    df["Mres"] = np.where(imp, np.sqrt(Mx ** 2 + My ** 2 + Mz ** 2), np.nan)

    # fluoroscopy poses at 25 Hz: identity rotation, translating with the pelvis
    flu = frame_a % 80 == 0
    for comp, z0 in (("tib", 400.0), ("fem", 480.0)):
        for i in range(1, 5):
            for j in range(1, 5):
                val = np.full(n, 1.0 if i == j else 0.0)
                if (i, j) == (2, 4):
                    val = y_pel
                if (i, j) == (3, 4):
                    val = np.full(n, z0)
                df[f"T{i}{j}_{comp}-lab"] = np.where(flu, val, np.nan)
    df["SYNC_fluoro"] = flu.astype(float)
    rng = np.random.default_rng(0)
    act = 0.2 + np.clip(np.sin(2 * np.pi * t), 0, None)
    df["EMG_1"] = rng.normal(0, 1, n) * act * 1e-4
    df["EMG_2"] = rng.normal(0, 1, n) * (1.2 - act) * 1e-4
    pd.DataFrame(df).to_csv(path, index=False)
    return path


SIT_STAND = {"seat_plate": 1, "feet_plates": {"left": 2, "right": 3}, "weight_N": 750.0,
             "seat_off": 1.2, "seat_on": 2.6, "seat_xy": (0.0, 30.0)}


def make_sit_stand_csv(path: Path, stool_weight_N: float = 50.0) -> Path:
    """Sit-to-stand-to-sit at 2000 Hz, subject facing -Y_lab (left implant), stool on FP1.

    Seated 0-1.0 s (75 % of body weight on the seat), rising 1.0-1.6 s (seat-off 1.2 s),
    standing 1.6-2.4 s, sitting down 2.4-3.0 s (seat-on 2.6 s), seated to 3.5 s.
    The stool weight is added to FP1 throughout (plate not zeroed with the stool on it).
    """
    fs, dur = 2000, 3.5
    n = int(dur * fs)
    t = np.arange(n) / fs
    frame_a = np.arange(n)
    vid = frame_a % 20 == 0
    df = {"Time": t, "frame_a": frame_a, "frame_v": np.where(vid, frame_a // 20, np.nan)}
    W = SIT_STAND["weight_N"]
    # seat fraction of body weight: 0.75 seated, ramps to 0 at seat-off, back from seat-on
    seat = np.interp(t, [0, 1.0, SIT_STAND["seat_off"], SIT_STAND["seat_on"], 3.0, dur],
                     [0.75, 0.75, 0.0, 0.0, 0.75, 0.75]) * W
    feet = (W - seat) / 2
    # pelvis moves 150 mm forward (-Y) and 450 mm up while rising
    up = np.interp(t, [0, 1.0, 1.6, 2.4, 3.0, dur], [0, 0, 1, 1, 0, 0])
    y_pel, z_pel = 0.0 - 150.0 * up, 550.0 + 450.0 * up
    off = {"SACR": (0, -100, 0), "LASI": (120, 50, 0), "RASI": (-120, 50, 0),
           "LHEE": (90, 450, None), "RHEE": (-90, 450, None), "LTOE": (100, 650, None), "RTOE": (-100, 650, None)}
    for m, (dx, dy, dz) in off.items():
        x = dx * np.ones(n)
        y = (y_pel if dz is not None else 0.0) - dy * np.ones(n)
        z = z_pel + dz if dz is not None else np.full(n, 60.0)
        for ax, val in zip("XYZ", (x, y, z)):
            df[f"{m}_{ax}"] = np.where(vid, val, np.nan)
    sx, sy = SIT_STAND["seat_xy"]
    loads = {SIT_STAND["seat_plate"]: (seat + stool_weight_N, (sx, sy)),
             SIT_STAND["feet_plates"]["left"]: (feet, (90.0, -450.0)),
             SIT_STAND["feet_plates"]["right"]: (feet, (-90.0, -450.0))}
    for k in range(1, 7):
        fz, (cx, cy) = loads.get(k, (np.zeros(n), (0.0, 0.0)))
        cop = np.column_stack([np.full(n, cx), np.full(n, cy), np.zeros(n)]) * (fz > 0)[:, None]
        df.update({f"Fx_lab_{k}": np.zeros(n), f"Fy_lab_{k}": np.zeros(n), f"Fz_lab_{k}": fz,
                   f"COPx_lab_{k}": cop[:, 0], f"COPy_lab_{k}": cop[:, 1], f"COPz_lab_{k}": cop[:, 2],
                   f"Tz_lab_{k}": np.zeros(n),
                   f"COPx_lab_IfB_{k}": cop[:, 0], f"COPy_lab_IfB_{k}": cop[:, 1], f"COPz_lab_IfB_{k}": cop[:, 2],
                   f"Tz_lab_IfB_{k}": np.zeros(n)})
    imp = frame_a % 20 == 7
    Fz = -(0.5 * feet + 300.0)
    for c, val in (("Fx", 0 * Fz), ("Fy", 0 * Fz), ("Fz", Fz), ("Mx", 0 * Fz), ("My", 0 * Fz), ("Mz", 0 * Fz)):
        df[c] = np.where(imp, val, np.nan)
    pd.DataFrame(df).to_csv(path, index=False)
    return path
