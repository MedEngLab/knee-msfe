"""OpenSim tool runners and quality-control summaries (requires the knee-msk environment)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from ..osimio.tables import read_storage


def require_opensim():
    try:
        import opensim as osim  # noqa: F401
    except ImportError as exc:  # pragma: no cover - depends on environment
        raise ImportError(
            "OpenSim Python API not found. Create and activate the knee-msk environment "
            "(environments/env-msk.yml)."
        ) from exc
    return osim


def run_tool(kind: str, setup_xml: str | Path, log_path: str | Path | None = None) -> None:
    """Run an OpenSim tool from a setup file: kind in {scale, ik, id, analyze, rra}.

    log_path: file that receives the OpenSim log of this run only (replaced on each run). The
    static-optimization log carries the per-frame constraint violation and optimizer warnings
    that msk.solution_checks reads; without it convergence cannot be audited afterwards.
    """
    import os
    osim = require_opensim()
    cls = {
        "scale": osim.ScaleTool,
        "ik": osim.InverseKinematicsTool,
        "id": osim.InverseDynamicsTool,
        "analyze": osim.AnalyzeTool,
        "rra": osim.RRATool,
    }[kind]
    setup_xml = Path(setup_xml).resolve()
    if log_path is not None:
        log_path = Path(log_path).resolve()
        log_path.parent.mkdir(parents=True, exist_ok=True)
        if log_path.exists():
            log_path.unlink()
        osim.Logger.setLevelString("info")
        osim.Logger.removeFileSink()            # OpenSim keeps one file sink (default: ./opensim.log)
        osim.Logger.addFileSink(str(log_path))
    # Change to the setup file's directory to ensure relative paths in the XML are resolved correctly
    cwd = os.getcwd()
    try:
        os.chdir(setup_xml.parent)
        tool = cls(setup_xml.name)
        ok = tool.run()
        if ok is False:
            raise RuntimeError(f"OpenSim {kind} tool reported failure for {setup_xml}")
    finally:
        os.chdir(cwd)
        if log_path is not None:
            osim.Logger.removeFileSink()


def run_so(make_setup, t0: float, dt: float, data_start: float, log_path, max_shift: int = 3):
    """Run a static optimization AnalyzeTool, retrying with a shifted start when OpenSim's initial
    muscle equilibrium fails.

    Static optimization starts with Model::equilibrateMuscles at the first state. The Thelen2003Muscle
    equilibrium solver (Newton, 20 iterations) occasionally fails at an unremarkable state (SC_ngait_og8:
    peri_r at 1.01 optimal fiber length and 0.07 vmax; states 4 ms earlier or later converge). The
    equilibrium only initializes the state: static optimization assumes an inextensible tendon and solves
    each frame separately. On that failure the start is moved by one coordinate sample `dt`, earlier if
    the data allow (`data_start`), otherwise later, up to `max_shift` samples. Frames inside the original
    window are unchanged (SC_ngait_og8, passing case: max muscle-force difference 0.53 N, from the
    optimizer warm start).

    make_setup(start_time) writes the setup and returns its path. Returns (setup path, signed shift in
    samples; negative = earlier)."""
    sgn = -1 if t0 - max_shift * dt >= data_start else 1
    shift = 0
    while True:
        xml = make_setup(t0 + sgn * shift * dt)
        try:
            run_tool("analyze", xml, log_path=log_path)
            return xml, sgn * shift
        except RuntimeError as e:
            if "Unable to compute equilibrium" not in str(e) or shift >= max_shift:
                raise
            shift += 1
            print(f"SO: muscle equilibrium failed at the first state; start moved {shift} sample(s) "
                  f"{'earlier' if sgn < 0 else 'later'}")


def scale_log_summary(log_path: str | Path) -> dict:
    """Scale factors and static marker error parsed from the ScaleTool log."""
    import re
    text = Path(log_path).read_text(errors="replace")
    fac = dict(re.findall(r"Measurement '([^']+)'(?:\n[^\n]*pair[^\n]*)*\n[^\n]*overall scale factor = ([\d.eE+-]+)", text))
    m = re.search(r"marker error: RMS = ([\d.eE+-]+), max = ([\d.eE+-]+) \(([^)]+)\)", text)
    out = {"scale_factors": {k: float(v) for k, v in fac.items()}}
    if m:
        out.update({"static_marker_rms_m": float(m.group(1)), "static_marker_max_m": float(m.group(2)),
                    "static_marker_max_name": m.group(3)})
    return out


def model_coordinates(model_path: str | Path) -> list[dict]:
    """Coordinates of a model with lock/constraint status (for reserve actuators)."""
    osim = require_opensim()
    model = osim.Model(str(model_path))
    state = model.initSystem()
    cs = model.getCoordinateSet()
    out = []
    for i in range(cs.getSize()):
        c = cs.get(i)
        out.append({
            "name": c.getName(),
            "locked": bool(c.getLocked(state)),
            "constrained": bool(c.isConstrained(state)),
            "motion_type": int(c.getMotionType()),
        })
    return out


def model_marker_names(model_path: str | Path) -> list[str]:
    osim = require_opensim()
    model = osim.Model(str(model_path))
    ms = model.getMarkerSet()
    return [ms.get(i).getName() for i in range(ms.getSize())]


def reserve_list(coords: list[dict], *, residual_prefix: str = "pelvis_", reserve_force: float = 1.0,
                 residual_force: float = 1.0) -> list[tuple[str, float]]:
    out = []
    for c in coords:
        if c["locked"] or c["constrained"]:
            continue
        f = residual_force if c["name"].startswith(residual_prefix) else reserve_force
        out.append((c["name"], f))
    return out


# --------------------------------------------------------------------------- QC
def find_one(folder: str | Path, pattern: str) -> Path:
    hits = sorted(Path(folder).glob(pattern))
    if not hits:
        raise FileNotFoundError(f"No file matching {pattern} in {folder}")
    return hits[-1]


def ik_error_summary(errors_sto: str | Path) -> dict:
    """Marker error summary from the IK *_marker_errors.sto file (metres)."""
    df = read_storage(errors_sto)
    return {
        "rms_mean_m": float(df["marker_error_RMS"].mean()),
        "rms_max_m": float(df["marker_error_RMS"].max()),
        "max_marker_error_m": float(df["marker_error_max"].max()),
    }


def residual_summary(id_sto: str | Path, grf_mot: str | Path, residual_prefix: str = "pelvis_") -> dict:
    """Pelvis residual forces/moments from ID, relative to the peak resultant GRF.

    Thresholds are not applied here; compare against the guidance adopted in the protocol.
    """
    idf = read_storage(id_sto)
    grf = read_storage(grf_mot)
    vcols = [c for c in grf.columns if "_v" in c and c.startswith("ground_force")]
    total = np.zeros((len(grf), 3))
    for s in {c.split("_")[2] for c in vcols}:
        total += grf[[f"ground_force_{s}_vx", f"ground_force_{s}_vy", f"ground_force_{s}_vz"]].to_numpy()
    peak_grf = float(np.linalg.norm(total, axis=1).max())
    res = {}
    for c in idf.columns:
        if c.startswith(residual_prefix):
            v = idf[c].to_numpy()
            res[c] = {"max_abs": float(np.abs(v).max()), "rms": float(np.sqrt(np.mean(v ** 2)))}
            if c.endswith("_force"):
                res[c]["max_abs_pct_peak_grf"] = 100.0 * res[c]["max_abs"] / peak_grf
    return {"peak_resultant_grf_N": peak_grf, "residuals": res}


def jra_columns(jra_sto: str | Path, joint: str) -> pd.DataFrame:
    """Columns of a JointReaction ReactionLoads file for one joint, renamed to fx..mz, px..pz."""
    df = read_storage(jra_sto)
    sel = {"time": df["time"]}
    prefix = f"{joint}_on_"
    for c in df.columns:
        if c.startswith(prefix):
            sel[c.rsplit("_", 1)[-1]] = df[c]
    if len(sel) == 1:
        raise KeyError(f"No JointReaction columns for joint '{joint}' in {jra_sto}")
    return pd.DataFrame(sel)
