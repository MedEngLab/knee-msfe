"""TRC (marker) and MOT/STO (storage) readers and writers."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def write_trc(path: str | Path, time: np.ndarray, markers: dict[str, np.ndarray], units: str = "mm") -> Path:
    """Write marker trajectories in OpenSim TRC format. NaN marks missing samples."""
    path = Path(path)
    names = list(markers)
    n = len(time)
    rate = 1.0 / float(np.median(np.diff(time))) if n > 1 else 0.0
    lines = [
        f"PathFileType\t4\t(X/Y/Z)\t{path.name}",
        "DataRate\tCameraRate\tNumFrames\tNumMarkers\tUnits\tOrigDataRate\tOrigDataStartFrame\tOrigNumFrames",
        f"{rate:.2f}\t{rate:.2f}\t{n}\t{len(names)}\t{units}\t{rate:.2f}\t1\t{n}",
        "Frame#\tTime\t" + "\t".join(f"{m}\t\t" for m in names).rstrip("\t"),
        "\t\t" + "\t".join(f"X{i}\tY{i}\tZ{i}" for i in range(1, len(names) + 1)),
        "",
    ]
    data = np.column_stack([markers[m] for m in names]) if names else np.empty((n, 0))
    with open(path, "w", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
        for i in range(n):
            vals = "\t".join("NaN" if not np.isfinite(v) else f"{v:.6f}" for v in data[i])
            fh.write(f"{i + 1}\t{time[i]:.6f}\t{vals}\n")
    return path


def read_trc(path: str | Path):
    """Return (time, {name: (N,3)}, units)."""
    with open(path) as fh:
        lines = fh.read().splitlines()
    units = lines[2].split("\t")[4]
    names = [c for c in lines[3].split("\t")[2:] if c.strip()]
    rows = [ln.split("\t") for ln in lines[5:] if ln.strip()]
    arr = np.array([[np.nan if v.strip() in ("", "NaN", "nan") else float(v) for v in r] for r in rows])
    t = arr[:, 1]
    return t, {m: arr[:, 2 + 3 * i: 5 + 3 * i] for i, m in enumerate(names)}, units


def write_storage(path: str | Path, df: pd.DataFrame, name: str | None = None, in_degrees: bool = False) -> Path:
    """Write a MOT/STO file (first column must be 'time')."""
    path = Path(path)
    if df.columns[0] != "time":
        raise ValueError("first column must be 'time'")
    header = [
        name or path.stem,
        "version=1",
        f"nRows={len(df)}",
        f"nColumns={df.shape[1]}",
        f"inDegrees={'yes' if in_degrees else 'no'}",
        "endheader",
    ]
    with open(path, "w", newline="\n") as fh:
        fh.write("\n".join(header) + "\n")
        fh.write("\t".join(df.columns) + "\n")
        np.savetxt(fh, df.to_numpy(float), delimiter="\t", fmt="%.8f")
    return path


def read_storage(path: str | Path) -> pd.DataFrame:
    """Read an OpenSim .sto/.mot file (header terminated by 'endheader')."""
    with open(path) as fh:
        lines = fh.read().splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.strip().lower() == "endheader")
    cols = lines[i + 1].split("\t") if "\t" in lines[i + 1] else lines[i + 1].split()
    data = [ln.split() for ln in lines[i + 2:] if ln.strip()]
    return pd.DataFrame(np.array(data, float), columns=[c.strip() for c in cols])
