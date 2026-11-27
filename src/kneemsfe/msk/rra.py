"""Residual Reduction Algorithm (RRA) for the Lerner et al. (2015) model, as a sensitivity analysis.

RRA tracks the IK kinematics with joint actuators plus six pelvis residual actuators, adjusts the
torso centre of mass to reduce the mean residual moments, and reports mass changes that would
reduce the mean vertical residual force (OpenSim RRATool). Two passes are run:

  pass 1  torso COM adjustment (adjust_com_to_reduce_residuals = true)
  pass 2  on the pass-1 model with all segment masses scaled by (m + dm) / m, where dm is the
          total mass change recommended in pass 1; its kinematics are the RRA result

RRA needs every external load, so it runs only over a window in which every foot on the ground is
on a force plate (gait_coverage "both").

Model variant for RRA: the lateral-condyle WeldConstraint of the Lerner knee closes a kinematic loop
that CMC/RRA does not need (the condyle ad/abduction coordinates are fixed at 0 by it). The variant
disables that constraint and locks both condyle coordinates at 0, which leaves the tibiofemoral
kinematics unchanged. Muscles are replaced by the actuator set (replace_force_set = true).

Task weights, actuator optimal forces, control bounds, the regular (not fast) optimization target
and cmc_time_window = 0.001 s follow the OpenSim reference RRA setup for gait2354
(opensim-models/Pipelines/Gait2354_Simbody: gait2354_RRA_Tasks.xml, gait2354_RRA_Actuators.xml,
gait2354_RRA_ControlConstraints.xml, subject01_Setup_RRA.xml); the Lerner model has the same
non-knee coordinates. With the regular target the tracking accuracy depends on the task weights
(uniform weights of 1 let the kinematics drift by tens of degrees).

The adjusted masses and torso COM are copied back to the full Lerner model (constraints and muscles
intact), on which static optimization and joint reaction analysis are rerun with the RRA kinematics.
"""
from __future__ import annotations

import re
from pathlib import Path

import xml.etree.ElementTree as ET

from .runner import require_opensim

RESIDUALS = ("FX", "FY", "FZ", "MX", "MY", "MZ")


def rra_model(scaled_model: Path, out_path: Path) -> Path:
    """Copy of the scaled Lerner model for RRA: condyle weld constraints off, condyle coordinates locked."""
    osim = require_opensim()
    m = osim.Model(str(scaled_model))
    cs = m.getConstraintSet()
    for i in range(cs.getSize()):
        c = cs.get(i)
        if c.getConcreteClassName() == "WeldConstraint":
            c.set_isEnforced(False)
    coords = m.getCoordinateSet()
    for i in range(coords.getSize()):
        c = coords.get(i)
        if re.match(r"(med|lat)_cond_adduction_[rl]$", c.getName()):
            c.set_default_value(0.0)
            c.set_locked(True)
    m.finalizeConnections()
    m.printToXML(str(out_path))
    return out_path


def tracked_coordinates(model_path: Path) -> list[str]:
    """Independent, unlocked coordinates (the ones RRA tracks and actuates)."""
    osim = require_opensim()
    m = osim.Model(str(model_path))
    s = m.initSystem()
    out = []
    cs = m.getCoordinateSet()
    for i in range(cs.getSize()):
        c = cs.get(i)
        if not c.getLocked(s) and not c.isConstrained(s):
            out.append(c.getName())
    return out


# OpenSim gait2354 RRA reference: coordinate -> (task weight, actuator optimal force)
REFERENCE = {
    "pelvis_tx": (20, None), "pelvis_ty": (20, None), "pelvis_tz": (20, None),
    "pelvis_tilt": (1000, None), "pelvis_list": (500, None), "pelvis_rotation": (100, None),
    "hip_flexion": (20, 300), "hip_adduction": (20, 200), "hip_rotation": (20, 100), "knee_angle": (20, 300),
    "ankle_angle": (20, 300), "subtalar_angle": (20, 100), "mtp_angle": (20, 100),
    "lumbar_extension": (50, 200), "lumbar_bending": (50, 200), "lumbar_rotation": (10, 200),
}
RESIDUAL_OPTIMAL = {"FX": 4.0, "FY": 8.0, "FZ": 4.0, "MX": 2.0, "MY": 2.0, "MZ": 2.0}
RESIDUAL_CONTROL = {"FX": 20.0, "FY": 20.0, "FZ": 20.0, "MX": 50.0, "MY": 50.0, "MZ": 50.0}


def _ref(coord: str) -> tuple[float, float | None]:
    key = re.sub(r"_[rl]$", "", coord)
    if key not in REFERENCE:
        raise KeyError(f"no RRA reference weight/optimal force for coordinate {coord}")
    return REFERENCE[key]


def actuators(model_path: Path, out_path: Path) -> Path:
    """Pelvis residuals FX..MZ (at the pelvis COM, ground-fixed directions) and one coordinate
    actuator per tracked non-pelvis coordinate, optimal forces as in the OpenSim reference."""
    osim = require_opensim()
    m = osim.Model(str(model_path))
    m.initSystem()
    com = m.getBodySet().get("pelvis").getMassCenter()
    fs = osim.ForceSet()
    for i, name in enumerate(("FX", "FY", "FZ")):
        a = osim.PointActuator()
        a.setName(name)
        a.set_body("pelvis")
        a.set_point(com)
        a.set_point_is_global(False)
        d = [0.0, 0.0, 0.0]
        d[i] = 1.0
        a.set_direction(osim.Vec3(*d))
        a.set_force_is_global(True)
        a.setOptimalForce(RESIDUAL_OPTIMAL[name])
        a.setMinControl(-float("inf"))
        a.setMaxControl(float("inf"))
        fs.cloneAndAppend(a)
    for i, name in enumerate(("MX", "MY", "MZ")):
        a = osim.TorqueActuator()
        a.setName(name)
        a.set_bodyA("pelvis")
        a.set_bodyB("ground")
        d = [0.0, 0.0, 0.0]
        d[i] = 1.0
        a.set_axis(osim.Vec3(*d))
        a.set_torque_is_global(True)
        a.setOptimalForce(RESIDUAL_OPTIMAL[name])
        a.setMinControl(-float("inf"))
        a.setMaxControl(float("inf"))
        fs.cloneAndAppend(a)
    for c in tracked_coordinates(model_path):
        if c.startswith("pelvis_"):
            continue
        a = osim.CoordinateActuator(c)
        a.setName(f"{c}_reserve")
        a.setOptimalForce(_ref(c)[1])
        a.setMinControl(-float("inf"))
        a.setMaxControl(float("inf"))
        fs.cloneAndAppend(a)
    fs.printToXML(str(out_path))
    return out_path


def control_constraints(model_path: Path, out_path: Path) -> Path:
    """ControlSet bounding residual excitations (+-20 forces, +-50 moments) and joint actuators (+-1)."""
    doc = ET.Element("OpenSimDocument", Version="40000")
    cs = ET.SubElement(doc, "ControlSet", name="rra_control_constraints")
    objs = ET.SubElement(cs, "objects")
    names = [(n, RESIDUAL_CONTROL[n]) for n in RESIDUALS] + \
            [(f"{c}_reserve", 1.0) for c in tracked_coordinates(model_path) if not c.startswith("pelvis_")]
    for n, b in names:
        cl = ET.SubElement(objs, "ControlLinear", name=f"{n}.excitation")
        for tag, val in (("is_model_control", "true"), ("extrapolate", "true"), ("default_min", f"{-b}"),
                         ("default_max", f"{b}"), ("filter_on", "false"), ("use_steps", "false")):
            ET.SubElement(cl, tag).text = val
        for tag in ("x_nodes", "min_nodes", "max_nodes"):
            ET.SubElement(cl, tag)
        ET.SubElement(cl, "kp").text = "100"
        ET.SubElement(cl, "kv").text = "20"
    ET.SubElement(cs, "groups")
    ET.ElementTree(doc).write(out_path, encoding="UTF-8", xml_declaration=True)
    return out_path


def tasks(model_path: Path, out_path: Path, kp: float = 100.0, kv: float = 20.0) -> Path:
    """CMC_TaskSet tracking every tracked coordinate; weights from the OpenSim reference, kp = 100,
    kv = 20 (critically damped)."""
    doc = ET.Element("OpenSimDocument", Version="40000")
    ts = ET.SubElement(doc, "CMC_TaskSet", name="rra_tasks")
    objs = ET.SubElement(ts, "objects")
    for c in tracked_coordinates(model_path):
        w = _ref(c)[0]
        j = ET.SubElement(objs, "CMC_Joint", name=c)
        for tag, val in (("on", "true"), ("weight", f"{w} 1 1"), ("active", "true false false"),
                         ("kp", f"{kp} 1 1"), ("kv", f"{kv} 1 1"), ("ka", "1 1 1"), ("coordinate", c), ("limit", "0")):
            ET.SubElement(j, tag).text = val
    ET.SubElement(ts, "groups")
    ET.ElementTree(doc).write(out_path, encoding="UTF-8", xml_declaration=True)
    return out_path


def rra_setup(path: Path, *, model: Path, actuator_file: Path, task_file: Path, constraints_file: Path,
              kinematics: Path, ext_loads: Path,
              time_range: tuple[float, float], results_dir: Path, out_model: Path | None, adjust_com: bool,
              name: str, cutoff_hz: float = 6.0) -> Path:
    import os
    path = Path(path).resolve()
    rel = lambda p: os.path.relpath(Path(p).resolve(), path.parent)  # noqa: E731
    doc = ET.Element("OpenSimDocument", Version="40000")
    t = ET.SubElement(doc, "RRATool", name=name)
    vals = [("model_file", rel(model)), ("replace_force_set", "true"), ("force_set_files", rel(actuator_file)),
            ("results_directory", rel(results_dir)), ("output_precision", "8"),
            ("initial_time", f"{time_range[0]:.6f}"), ("final_time", f"{time_range[1]:.6f}"),
            ("solve_for_equilibrium_for_auxiliary_states", "false"),
            ("maximum_number_of_integrator_steps", "20000"), ("maximum_integrator_step_size", "1"),
            ("minimum_integrator_step_size", "1e-10"), ("integrator_error_tolerance", "1e-05"),
            ("external_loads_file", rel(ext_loads)), ("desired_kinematics_file", rel(kinematics)),
            ("task_set_file", rel(task_file)), ("constraints_file", rel(constraints_file)),
            ("lowpass_cutoff_frequency", str(cutoff_hz)), ("cmc_time_window", "0.001"),
            ("use_curvature_filter", "false"), ("use_fast_optimization_target", "false"),
            ("optimizer_algorithm", "ipopt"), ("numerical_derivative_step_size", "0.0001"),
            ("optimization_convergence_tolerance", "1e-05"),
            ("adjust_com_to_reduce_residuals", "true" if adjust_com else "false"),
            ("initial_time_for_com_adjustment", f"{time_range[0]:.6f}"),
            ("final_time_for_com_adjustment", f"{time_range[1]:.6f}"),
            ("adjusted_com_body", "torso" if adjust_com else ""),
            ("output_model_file", rel(out_model) if out_model else ""), ("use_verbose_printing", "false")]
    for k, v in vals:
        ET.SubElement(t, k).text = v
    ET.ElementTree(doc).write(path, encoding="UTF-8", xml_declaration=True)
    return path


def recommended_mass_change(log_text: str) -> float | None:
    """Total mass change (kg) recommended by RRA, from its log ('Recommended mass adjustments')."""
    m = re.search(r"[Tt]otal mass change:?\s*([-\d.eE+]+)", log_text)
    return float(m.group(1)) if m else None


def resample_kinematics(rra_q: Path, reference: Path, out_path: Path) -> Path:
    """RRA writes kinematics at integrator steps (irregular, ~1 kHz). Resample them by linear
    interpolation onto the time grid of the IK file (`reference`) inside the RRA time span, so that
    static optimization runs on the same frames as the baseline."""
    import numpy as np
    from ..osimio.tables import read_storage, write_storage
    q = read_storage(rra_q).drop_duplicates("time").sort_values("time")
    t_ref = read_storage(reference)["time"].to_numpy()
    t = t_ref[(t_ref >= q.time.iloc[0] - 1e-9) & (t_ref <= q.time.iloc[-1] + 1e-9)]
    out = {"time": t}
    for c in q.columns:
        if c != "time":
            out[c] = np.interp(t, q.time.to_numpy(), q[c].to_numpy())
    import pandas as pd
    return write_storage(out_path, pd.DataFrame(out), name="rra_kinematics", in_degrees=True)


def total_mass(model_path: Path) -> float:
    osim = require_opensim()
    m = osim.Model(str(model_path))
    bs = m.getBodySet()
    return float(sum(bs.get(i).getMass() for i in range(bs.getSize())))


def scale_masses(model_path: Path, out_path: Path, factor: float) -> Path:
    """All segment masses and inertias times `factor` (COM locations unchanged)."""
    osim = require_opensim()
    m = osim.Model(str(model_path))
    bs = m.getBodySet()
    for i in range(bs.getSize()):
        b = bs.get(i)
        if b.getMass() <= 0:
            continue
        mo, pr = b.getInertia().getMoments(), b.getInertia().getProducts()
        b.setMass(b.getMass() * factor)
        b.setInertia(osim.Inertia(*(factor * mo.get(k) for k in range(3)), *(factor * pr.get(k) for k in range(3))))
    m.finalizeConnections()
    m.printToXML(str(out_path))
    return out_path


def transfer_inertial(src_model: Path, dst_model: Path, out_path: Path) -> dict:
    """Copy mass, COM and inertia of every body from the RRA-adjusted model to the full Lerner model."""
    osim = require_opensim()
    a, b = osim.Model(str(src_model)), osim.Model(str(dst_model))
    changes = {}
    for i in range(a.getBodySet().getSize()):
        sa = a.getBodySet().get(i)
        if not b.getBodySet().contains(sa.getName()):
            continue
        sb = b.getBodySet().get(sa.getName())
        dm = sa.getMass() - sb.getMass()
        dc = [sa.getMassCenter().get(k) - sb.getMassCenter().get(k) for k in range(3)]
        if abs(dm) > 1e-9 or max(abs(x) for x in dc) > 1e-9:
            changes[sa.getName()] = {"mass_kg": [sb.getMass(), sa.getMass()],
                                     "com_shift_m": [round(x, 5) for x in dc]}
        sb.setMass(sa.getMass())
        sb.setMassCenter(sa.getMassCenter())
        sb.setInertia(sa.getInertia())
    b.finalizeConnections()
    b.printToXML(str(out_path))
    return changes
