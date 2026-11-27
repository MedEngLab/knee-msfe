"""Reader for CAMS-Knee ``export_proc`` CSV files.

Column naming follows the dataset descriptions (full v1.1 and sample v1.1):
  Time, frame_a, frame_v
  <marker>_X/_Y/_Z                                   mm, CSLAB, 100 Hz
  Ref_[XYZ]_lab, F[xyz]_lab, COP[xyz]_lab, Tz_lab,
  COP[xyz]_lab_IfB, Tz_lab_IfB  (+ "_<plate>" suffix)  2000 Hz, CSLAB
  Fx Fy Fz Fres Mx My Mz Mres                          implant loads, CSJWI_TIB, ~100 Hz
  T11_tib-lab ... T44_tib-lab, T11_fem-lab ...         CSLMB -> CSLAB, 25 Hz (fluoroscopy)
  SYNC_fluoro, 16 EMG columns, gait events (s)
Everything is resampled onto a 2000 Hz grid; rows without a sample of a lower-rate
system are NaN. The exact headers of the files were not available when this was
written, so classification is pattern-based and ``scripts/00_inspect_cams.py`` reports
what was recognised. Check that report on the first file before trusting downstream steps.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

IMPLANT_COLS = ["Fx", "Fy", "Fz", "Fres", "Mx", "My", "Mz", "Mres"]
_PLATE_RE = re.compile(r"^(Ref_[XYZ]_lab|F[xyz]_lab|COP[xyz]_lab(?:_IfB)?|Tz_lab(?:_IfB)?)_(\d+)$")
_T_RE = re.compile(r"^T([1-4])([1-4])_(tib|fem)-lab$")
_MARKER_RE = re.compile(r"^(?P<name>.+)_(?P<ax>[XYZ])$")
_EVENT_RE = re.compile(r"(strike|toe.?off|\bHS\b|\bTO\b|^HS_|^TO_|event)", re.IGNORECASE)
_EMG_RE = re.compile(r"(emg|^EMG)", re.IGNORECASE)
_RESERVED = {"Time", "time", "frame_a", "frame_v", "SYNC_fluoro"}


@dataclass
class ColumnMap:
    time: str | None = None
    frame_a: str | None = None
    frame_v: str | None = None
    markers: dict[str, list[str]] = field(default_factory=dict)      # name -> [X, Y, Z] cols
    plates: dict[int, dict[str, str]] = field(default_factory=dict)  # plate -> quantity -> col
    implant: dict[str, str] = field(default_factory=dict)
    poses: dict[str, dict[tuple[int, int], str]] = field(default_factory=dict)
    sync_fluoro: str | None = None
    emg: list[str] = field(default_factory=list)
    events: list[str] = field(default_factory=list)
    unclassified: list[str] = field(default_factory=list)


def classify_columns(columns: list[str]) -> ColumnMap:
    cm = ColumnMap()
    marker_parts: dict[str, dict[str, str]] = {}
    for c in columns:
        cs = c.strip()
        if cs.lower() == "time":
            cm.time = c
        elif cs == "frame_a":
            cm.frame_a = c
        elif cs == "frame_v":
            cm.frame_v = c
        elif cs == "SYNC_fluoro":
            cm.sync_fluoro = c
        elif cs in IMPLANT_COLS:
            cm.implant[cs] = c
        elif (m := _PLATE_RE.match(cs)):
            cm.plates.setdefault(int(m.group(2)), {})[m.group(1)] = c
        elif (m := _T_RE.match(cs)):
            cm.poses.setdefault(m.group(3), {})[(int(m.group(1)), int(m.group(2)))] = c
        elif _EVENT_RE.search(cs):
            cm.events.append(c)
        elif _EMG_RE.search(cs):
            cm.emg.append(c)
        elif (m := _MARKER_RE.match(cs)):
            marker_parts.setdefault(m.group("name"), {})[m.group("ax")] = c
        else:
            cm.unclassified.append(c)
    for name, parts in marker_parts.items():
        if set(parts) == {"X", "Y", "Z"}:
            cm.markers[name] = [parts["X"], parts["Y"], parts["Z"]]
        else:
            cm.unclassified.extend(parts.values())
    return cm


def _sniff(path: Path, max_lines: int = 60):
    """Return (delimiter, header_line_index, preamble_lines).

    The header is the first line that, split by a candidate delimiter, has more than five
    cells and a cell named 'Time'. Candidates are tried in the order , ; tab.
    """
    with open(path, "r", encoding="utf-8-sig", errors="replace") as fh:
        head = [next(fh, "") for _ in range(max_lines)]
    for delim in (",", ";", "\t"):
        for i, line in enumerate(head):
            cells = [c.strip().strip('"') for c in line.rstrip("\n").split(delim)]
            if len(cells) > 5 and any(c.lower() == "time" for c in cells):
                return delim, i, head[:i]
    raise ValueError(f"No header line containing a 'Time' column in the first {max_lines} lines of {path}")


@dataclass
class CamsTrial:
    path: Path
    data: pd.DataFrame
    columns: ColumnMap
    preamble: list[str]

    @property
    def time(self) -> np.ndarray:
        return self.data[self.columns.time].to_numpy(float)

    @property
    def analog_rate(self) -> float:
        dt = np.nanmedian(np.diff(self.time))
        return float(round(1.0 / dt))

    def marker_frames(self) -> np.ndarray:
        """Row indices of video (marker) frames: first row of each frame_v value."""
        if self.columns.frame_v is not None:
            fv = self.data[self.columns.frame_v].to_numpy()
            ok = np.isfinite(fv)
            idx = np.flatnonzero(ok)
            first = idx[np.r_[True, np.diff(fv[idx]) != 0]]
            return first
        # fall back: rows where any marker coordinate is present
        cols = [c for xyz in self.columns.markers.values() for c in xyz]
        return np.flatnonzero(self.data[cols].notna().any(axis=1).to_numpy())

    def markers(self, names: list[str] | None = None):
        """(time [s], {name: (N, 3) array in mm, CSLAB}) at the video rate."""
        rows = self.marker_frames()
        names = names or list(self.columns.markers)
        out = {n: self.data.iloc[rows][self.columns.markers[n]].to_numpy(float) for n in names}
        return self.time[rows], out

    def plate(self, k: int, corrected_cop: bool = True) -> dict[str, np.ndarray]:
        """Force-plate k at the analog rate: F (N,3) N, COP (N,3) mm, Tz (N,) N m, all CSLAB."""
        q = self.columns.plates[k]
        sfx = "_IfB" if corrected_cop and f"COPx_lab_IfB" in q else ""
        F = self.data[[q["Fx_lab"], q["Fy_lab"], q["Fz_lab"]]].to_numpy(float)
        COP = self.data[[q[f"COPx_lab{sfx}"], q[f"COPy_lab{sfx}"], q[f"COPz_lab{sfx}"]]].to_numpy(float)
        Tz = self.data[q[f"Tz_lab{sfx}"]].to_numpy(float)
        return {"F": F, "COP": COP, "Tz": Tz}

    def used_plates(self, threshold_N: float = 20.0) -> list[int]:
        out = []
        for k, q in sorted(self.columns.plates.items()):
            fz = self.data[q["Fz_lab"]].to_numpy(float)
            if np.nanmax(np.abs(np.nan_to_num(fz))) > threshold_N:
                out.append(k)
        return out

    def implant_loads(self) -> pd.DataFrame:
        """Rows with implant samples: time, Fx..Mres (CSJWI_TIB; N, N m)."""
        cols = [self.columns.implant[c] for c in IMPLANT_COLS if c in self.columns.implant]
        sub = self.data[[self.columns.time] + cols].dropna(subset=cols, how="all")
        sub.columns = ["time"] + [c for c in IMPLANT_COLS if c in self.columns.implant]
        return sub.reset_index(drop=True)

    def poses(self, component: str):
        """(time, (N,4,4)) CSLMB->CSLAB transforms of 'tib' or 'fem' (translation mm)."""
        m = self.columns.poses[component]
        cols = [m[(i, j)] for i in range(1, 5) for j in range(1, 5)]
        sub = self.data[[self.columns.time] + cols].dropna(subset=cols, how="any")
        T = sub[cols].to_numpy(float).reshape(-1, 4, 4)
        return sub[self.columns.time].to_numpy(float), T

    def emg(self) -> pd.DataFrame:
        return self.data[[self.columns.time] + self.columns.emg]


def read_cams_csv(path: str | Path) -> CamsTrial:
    path = Path(path)
    delim, hdr, preamble = _sniff(path)
    df = pd.read_csv(path, sep=delim, skiprows=hdr, header=0, low_memory=False)
    df.columns = [str(c).strip().strip('"') for c in df.columns]
    # drop a units row if present (first row non-numeric in the Time column)
    tcol = next(c for c in df.columns if c.lower() == "time")
    if pd.to_numeric(df[tcol].iloc[:1], errors="coerce").isna().all():
        df = df.iloc[1:].reset_index(drop=True)
    df = df.apply(pd.to_numeric, errors="coerce")
    df = df.dropna(axis=1, how="all")
    cm = classify_columns(list(df.columns))
    return CamsTrial(path=path, data=df, columns=cm, preamble=preamble)


def summarize(trial: CamsTrial) -> dict:
    cm = trial.columns
    t = trial.time
    s = {
        "file": str(trial.path),
        "n_rows": int(len(trial.data)),
        "duration_s": float(t[-1] - t[0]) if len(t) else 0.0,
        "analog_rate_Hz": trial.analog_rate if len(t) > 1 else None,
        "n_markers": len(cm.markers),
        "markers": sorted(cm.markers),
        "plates_present": sorted(cm.plates),
        "plates_loaded": trial.used_plates() if cm.plates else [],
        "implant_columns": sorted(cm.implant),
        "pose_components": sorted(cm.poses),
        "emg_columns": cm.emg,
        "event_columns": cm.events,
        "unclassified_columns": cm.unclassified,
        "preamble_lines": [ln.rstrip("\n") for ln in trial.preamble],
    }
    if cm.markers:
        tm, _ = trial.markers(names=[next(iter(cm.markers))])
        s["marker_rate_Hz"] = float(round(1.0 / np.median(np.diff(tm)))) if len(tm) > 1 else None
    if cm.implant:
        il = trial.implant_loads()
        s["implant_samples"] = int(len(il))
        if len(il) > 1:
            s["implant_rate_Hz"] = float(round(1.0 / np.median(np.diff(il["time"]))))
    for comp in cm.poses:
        tp, _ = trial.poses(comp)
        s[f"pose_{comp}_samples"] = int(len(tp))
    return s
