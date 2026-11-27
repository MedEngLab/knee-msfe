"""Setup-file generators for OpenSim 4.x tools.

Files are written as plain XML so they can be inspected, versioned and re-run in the
OpenSim GUI. Paths are written relative to the setup file directory to avoid
OpenSim path resolution issues. The element names follow the OpenSim 4 setup-file
schema; if a tool rejects a file, open it in the GUI and save it again to see
the expected structure for the installed version.
"""
from __future__ import annotations

import os
import xml.etree.ElementTree as ET
from pathlib import Path

_VERSION = "40000"


def _relpath(from_file: str | Path, to_file: str | Path) -> str:
    """Return relative path from setup file to the target file."""
    from_file = Path(from_file).resolve()
    to_file = Path(to_file).resolve()
    return os.path.relpath(str(to_file), str(from_file.parent))


def _doc(root_tag: str, name: str):
    doc = ET.Element("OpenSimDocument", Version=_VERSION)
    root = ET.SubElement(doc, root_tag, name=name)
    return doc, root


def _sub(parent, tag, text=None, **attrib):
    el = ET.SubElement(parent, tag, **attrib)
    if text is not None:
        el.text = str(text)
    return el


def _write(doc, path: str | Path) -> Path:
    path = Path(path)
    tree = ET.ElementTree(doc)
    ET.indent(tree, space="\t")
    tree.write(path, encoding="UTF-8", xml_declaration=True)
    return path


def _range(t):
    return f" {t[0]:.6f} {t[1]:.6f}"


def _ik_task_set(parent, tasks: dict[str, float], coordinate_tasks: dict[str, float] | None = None):
    """Marker tasks {marker: weight} and coordinate tasks {coordinate: weight} that hold a coordinate
    at its default value (OpenSim reference scale setups do this for subtalar and mtp angles)."""
    ts = _sub(parent, "IKTaskSet")
    objs = _sub(ts, "objects")
    for name, w in tasks.items():
        task = _sub(objs, "IKMarkerTask", name=name)
        _sub(task, "apply", "true" if w > 0 else "false")
        _sub(task, "weight", w)
    for name, w in (coordinate_tasks or {}).items():
        task = _sub(objs, "IKCoordinateTask", name=name)
        _sub(task, "apply", "true" if w > 0 else "false")
        _sub(task, "weight", w)
        _sub(task, "value_type", "default_value")
        _sub(task, "value", 0)
    _sub(ts, "groups")


def scale_setup(path, *, generic_model, mass_kg, static_trc, time_range, measurements, ik_tasks,
                out_model, out_scaled_only, height_mm=-1, name="subject", apply_scaler=True, apply_placer=True,
                coordinate_tasks: dict[str, float] | None = None):
    """measurements: [{"name": str, "pairs": [[m1, m2], ...], "bodies": {body: "X Y Z"}}].
    apply_scaler / apply_placer: run the ModelScaler and/or the MarkerPlacer (two-stage scaling when
    the scaled model is modified between the two, e.g. knee personalization)."""
    path = Path(path).resolve()
    doc, root = _doc("ScaleTool", name)
    _sub(root, "mass", mass_kg)
    _sub(root, "height", height_mm)
    _sub(root, "age", -1)
    gmm = _sub(root, "GenericModelMaker")
    _sub(gmm, "model_file", _relpath(path, generic_model))
    _sub(gmm, "marker_set_file", "Unassigned")
    ms = _sub(root, "ModelScaler")
    _sub(ms, "apply", "true" if apply_scaler else "false")
    _sub(ms, "scaling_order", " measurements")
    mset = _sub(ms, "MeasurementSet")
    mobjs = _sub(mset, "objects")
    for m in measurements:
        me = _sub(mobjs, "Measurement", name=m["name"])
        _sub(me, "apply", "true")
        mps = _sub(me, "MarkerPairSet")
        mpo = _sub(mps, "objects")
        for a, b in m["pairs"]:
            mp = _sub(mpo, "MarkerPair")
            _sub(mp, "markers", f" {a} {b}")
        _sub(mps, "groups")
        bss = _sub(me, "BodyScaleSet")
        bso = _sub(bss, "objects")
        for body, axes in m["bodies"].items():
            bs = _sub(bso, "BodyScale", name=body)
            _sub(bs, "axes", f" {axes}")
        _sub(bss, "groups")
    _sub(mset, "groups")
    _sub(ms, "marker_file", _relpath(path, static_trc))
    _sub(ms, "time_range", _range(time_range))
    _sub(ms, "preserve_mass_distribution", "true")
    _sub(ms, "output_model_file", _relpath(path, out_scaled_only))
    _sub(ms, "output_scale_file", _relpath(path, Path(out_scaled_only).with_suffix(".scale.xml")))
    mp = _sub(root, "MarkerPlacer")
    _sub(mp, "apply", "true" if apply_placer else "false")
    _ik_task_set(mp, ik_tasks, coordinate_tasks)
    _sub(mp, "marker_file", _relpath(path, static_trc))
    _sub(mp, "coordinate_file", "Unassigned")
    _sub(mp, "time_range", _range(time_range))
    _sub(mp, "output_motion_file", _relpath(path, Path(out_model).with_suffix(".static.mot")))
    _sub(mp, "output_model_file", _relpath(path, out_model))
    _sub(mp, "max_marker_movement", -1)
    return _write(doc, path)


def ik_setup(path, *, model, trc, time_range, tasks, out_mot, results_dir, name="ik"):
    path = Path(path).resolve()
    doc, root = _doc("InverseKinematicsTool", name)
    _sub(root, "results_directory", _relpath(path, results_dir))
    _sub(root, "model_file", _relpath(path, model))
    _sub(root, "constraint_weight", "Inf")
    _sub(root, "accuracy", 1e-5)
    _ik_task_set(root, tasks)
    _sub(root, "marker_file", _relpath(path, trc))
    _sub(root, "coordinate_file", "Unassigned")
    _sub(root, "time_range", _range(time_range))
    _sub(root, "report_errors", "true")
    _sub(root, "output_motion_file", _relpath(path, out_mot))
    _sub(root, "report_marker_locations", "false")
    return _write(doc, path)


def external_loads(path, *, datafile, feet_bodies: dict[str, str], extra_bodies: dict[str, str] | None = None,
                   name="grf"):
    """feet_bodies: {"left": "calcn_l", "right": "calcn_r"}; extra_bodies: other loads in the
    same .mot, e.g. {"seat_pelvis": "pelvis"} from convert_trial's meta["load_bodies"].
    Column identifiers follow grf.load_id (grf_table)."""
    from ..grf import load_id
    path = Path(path).resolve()
    doc, root = _doc("ExternalLoads", name)
    objs = _sub(root, "objects")
    for foot, body in {**feet_bodies, **(extra_bodies or {})}.items():
        s = load_id(foot)
        ef = _sub(objs, "ExternalForce", name=f"{foot}_grf")
        _sub(ef, "applied_to_body", body)
        _sub(ef, "force_expressed_in_body", "ground")
        _sub(ef, "point_expressed_in_body", "ground")
        _sub(ef, "force_identifier", f"ground_force_{s}_v")
        _sub(ef, "point_identifier", f"ground_force_{s}_p")
        _sub(ef, "torque_identifier", f"ground_torque_{s}_")
        _sub(ef, "data_source_name", "Unassigned")
    _sub(root, "groups")
    _sub(root, "datafile", _relpath(path, datafile))
    return _write(doc, path)


def id_setup(path, *, model, coordinates, ext_loads, time_range, out_sto, results_dir, cutoff_hz=6.0, name="id"):
    path = Path(path).resolve()
    doc, root = _doc("InverseDynamicsTool", name)
    _sub(root, "results_directory", _relpath(path, results_dir))
    _sub(root, "model_file", _relpath(path, model))
    _sub(root, "time_range", _range(time_range))
    _sub(root, "forces_to_exclude", " Muscles")
    _sub(root, "external_loads_file", _relpath(path, ext_loads))
    _sub(root, "coordinates_file", _relpath(path, coordinates))
    _sub(root, "lowpass_cutoff_frequency_for_coordinates", cutoff_hz)
    _sub(root, "output_gen_force_file", Path(out_sto).name)
    return _write(doc, path)


def reserve_actuators(path, coords: list[tuple[str, float]], name="reserves"):
    """CoordinateActuators: [(coordinate_name, optimal_force), ...]."""
    doc, root = _doc("ForceSet", name)
    objs = _sub(root, "objects")
    for c, fopt in coords:
        a = _sub(objs, "CoordinateActuator", name=f"reserve_{c}")
        _sub(a, "coordinate", c)
        _sub(a, "optimal_force", fopt)
        _sub(a, "min_control", "-Inf")
        _sub(a, "max_control", "Inf")
    _sub(root, "groups")
    return _write(doc, path)


def _analyze_common(root, path, *, model, results_dir, time_range, ext_loads, coordinates, force_set, cutoff_hz):
    _sub(root, "model_file", _relpath(path, model))
    _sub(root, "replace_force_set", "false")
    _sub(root, "force_set_files", f" {_relpath(path, force_set)}" if force_set else "")
    _sub(root, "results_directory", _relpath(path, results_dir))
    _sub(root, "output_precision", 8)
    _sub(root, "initial_time", time_range[0])
    _sub(root, "final_time", time_range[1])
    _sub(root, "solve_for_equilibrium_for_auxiliary_states", "false")
    _sub(root, "maximum_number_of_integrator_steps", 20000)
    _sub(root, "maximum_integrator_step_size", 1)
    _sub(root, "minimum_integrator_step_size", 1e-8)
    _sub(root, "integrator_error_tolerance", 1e-5)


def _analyze_tail(root, path, *, ext_loads, coordinates, cutoff_hz):
    cs = _sub(root, "ControllerSet", name="Controllers")
    _sub(cs, "objects")
    _sub(cs, "groups")
    _sub(root, "external_loads_file", _relpath(path, ext_loads))
    _sub(root, "states_file", "")
    _sub(root, "coordinates_file", _relpath(path, coordinates))
    _sub(root, "speeds_file", "")
    _sub(root, "lowpass_cutoff_frequency_for_coordinates", cutoff_hz)


def so_setup(path, *, model, coordinates, ext_loads, time_range, results_dir, force_set,
             cutoff_hz=6.0, activation_exponent=2, name="so"):
    path = Path(path).resolve()
    doc, root = _doc("AnalyzeTool", name)
    _analyze_common(root, path, model=model, results_dir=results_dir, time_range=time_range, ext_loads=ext_loads,
                    coordinates=coordinates, force_set=force_set, cutoff_hz=cutoff_hz)
    aset = _sub(root, "AnalysisSet", name="Analyses")
    objs = _sub(aset, "objects")
    so = _sub(objs, "StaticOptimization", name="StaticOptimization")
    _sub(so, "on", "true")
    _sub(so, "start_time", time_range[0])
    _sub(so, "end_time", time_range[1])
    _sub(so, "step_interval", 1)
    _sub(so, "in_degrees", "true")
    _sub(so, "use_model_force_set", "true")
    _sub(so, "activation_exponent", activation_exponent)
    _sub(so, "use_muscle_physiology", "true")
    _sub(so, "optimizer_convergence_criterion", 1e-4)
    _sub(so, "optimizer_max_iterations", 100)
    _sub(aset, "groups")
    _analyze_tail(root, path, ext_loads=ext_loads, coordinates=coordinates, cutoff_hz=cutoff_hz)
    return _write(doc, path)


def jra_setup(path, *, model, coordinates, ext_loads, time_range, results_dir, forces_file, joints,
              force_set=None, on_body="child", in_frame="child", cutoff_hz=6.0, name="jra"):
    """Joint reaction analysis using muscle forces from a previous SO run (forces_file)."""
    path = Path(path).resolve()
    doc, root = _doc("AnalyzeTool", name)
    _analyze_common(root, path, model=model, results_dir=results_dir, time_range=time_range, ext_loads=ext_loads,
                    coordinates=coordinates, force_set=force_set, cutoff_hz=cutoff_hz)
    aset = _sub(root, "AnalysisSet", name="Analyses")
    objs = _sub(aset, "objects")
    jr = _sub(objs, "JointReaction", name="JointReaction")
    _sub(jr, "on", "true")
    _sub(jr, "start_time", time_range[0])
    _sub(jr, "end_time", time_range[1])
    _sub(jr, "step_interval", 1)
    _sub(jr, "in_degrees", "true")
    _sub(jr, "forces_file", _relpath(path, forces_file))
    _sub(jr, "joint_names", " " + " ".join(joints))
    _sub(jr, "apply_on_bodies", " " + " ".join([on_body] * len(joints)))
    _sub(jr, "express_in_frame", " " + " ".join([in_frame] * len(joints)))
    _sub(aset, "groups")
    _analyze_tail(root, path, ext_loads=ext_loads, coordinates=coordinates, cutoff_hz=cutoff_hz)
    return _write(doc, path)
