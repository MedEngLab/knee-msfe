"""Reusable OpenSim analysis chain for one model (used by uncertainty propagation)."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from ..osimio import setups
from ..osimio.tables import read_trc
from . import runner


def run_chain(model: Path, inp: Path, out: Path, *, trial: str, t_window: tuple[float, float], knee_joint: str,
              feet_bodies: dict, cutoff_hz: float = 6.0, reserve_force: float = 1.0, residual_force: float = 1.0,
              marker_weights: dict | None = None, extra_joints: tuple[str, ...] = (),
              extra_bodies: dict | None = None, no_reserve: tuple[str, ...] = ()) -> dict:
    """IK -> SO -> JRA for one (possibly perturbed) model. Returns paths and IK marker error.

    ID is not repeated: SO/JRA use the same external loads and IK coordinates.
    """
    out.mkdir(parents=True, exist_ok=True)
    t_tr, mk_tr, _ = read_trc(inp / f"{trial}.trc")
    model_markers = set(runner.model_marker_names(model))
    weights = marker_weights or {m: 1.0 for m in mk_tr if m in model_markers}
    ik_mot = out / f"{trial}_ik.mot"
    ik_res = out / "ik"
    ik_res.mkdir(exist_ok=True)
    runner.run_tool("ik", setups.ik_setup(out / "setup_ik.xml", model=model, trc=inp / f"{trial}.trc",
                                          time_range=(max(t_window[0] - 0.1, t_tr[0]), min(t_window[1] + 0.1, t_tr[-1])),
                                          tasks=weights, out_mot=ik_mot, results_dir=ik_res, name=trial))
    ik_err = runner.ik_error_summary(runner.find_one(ik_res, "*marker_errors*.sto"))
    ext = setups.external_loads(out / "external_loads.xml", datafile=inp / f"{trial}_grf.mot", feet_bodies=feet_bodies,
                                 extra_bodies=extra_bodies)
    reserves = setups.reserve_actuators(out / "reserves.xml", runner.reserve_list(
        [c for c in runner.model_coordinates(model) if c["name"] not in set(no_reserve)], reserve_force=reserve_force, residual_force=residual_force))
    so_res = out / "so"
    so_res.mkdir(exist_ok=True)
    runner.run_tool("analyze", setups.so_setup(out / "setup_so.xml", model=model, coordinates=ik_mot, ext_loads=ext,
                                               time_range=t_window, results_dir=so_res, force_set=reserves,
                                               cutoff_hz=cutoff_hz, name=trial))
    jr_res = out / "jra"
    jr_res.mkdir(exist_ok=True)
    runner.run_tool("analyze", setups.jra_setup(out / "setup_jra.xml", model=model, coordinates=ik_mot, ext_loads=ext,
                                                time_range=t_window, results_dir=jr_res,
                                                forces_file=runner.find_one(so_res, "*StaticOptimization_force.sto"),
                                                joints=[knee_joint, *extra_joints], force_set=reserves,
                                                cutoff_hz=cutoff_hz, name=trial))
    return {"jra": runner.find_one(jr_res, "*JointReaction*ReactionLoads*.sto"), "ik_error": ik_err}


def knee_resultant_on_grid(jra_sto: Path, joint: str, t0: float, t1: float, n: int = 101) -> np.ndarray:
    """Resultant tibiofemoral force over [t0, t1] resampled to n points (N)."""
    df = runner.jra_columns(jra_sto, joint)
    F = np.linalg.norm(df[["fx", "fy", "fz"]].to_numpy(), axis=1)
    return np.interp(np.linspace(t0, t1, n), df["time"].to_numpy(), F)
