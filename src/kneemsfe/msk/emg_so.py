"""Static optimization in Python with optional time-varying activation bounds (EMG-bounded SO).

Formulation as in OpenSim's StaticOptimization analysis (use_muscle_physiology = true): at each frame,
minimize sum_i a_i^p (p = activation exponent, all actuators) subject to the model accelerations equal to
the desired (spline) accelerations of the unconstrained coordinates, and min_control <= a_i <= max_control.
Muscle force F_i = a_i * F_active,i(a=1) with an inextensible tendon
(Muscle::calcInextensibleTendonActiveFiberForce); passive fiber force is not applied; other actuators
(reserves, residuals) give a_i * optimal_force. The accelerations are linear in the actuator forces at a
given state, A a = qdd_des - qdd_0, with A and qdd_0 from forward dynamics of the full model (constraints,
external loads, gravity, inertia), one actuator at a time (actuation override). Kinematics: coordinates
low-pass filtered (IIR, as AnalyzeTool) and fitted with quintic GCV splines; q, qdot and qddot from the
splines.

Extra upper bounds ub_i(t) (e.g. EMG envelopes) replace max_control for the given actuators.
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize


def _osim():
    import opensim as osim
    return osim


class SOProblem:
    def __init__(self, opensim_dir: str | Path, trial: str, reserves: str = "reserve_actuators.xml",
                 model: str = "scaled.osim", cutoff_hz: float = 6.0):
        osim = _osim()
        self.dir = Path(opensim_dir).resolve()
        cwd = os.getcwd()
        os.chdir(self.dir)
        try:
            m = osim.Model(model)
            fs = osim.ForceSet(reserves)
            for i in range(fs.getSize()):
                m.addForce(fs.get(i).clone())
            el = osim.ExternalLoads(f"{trial}_external_loads.xml", True)
            data = osim.Storage(el.getDataFileName())
            self._grf_data = data          # ExternalForce keeps a pointer: the storage must outlive the model
            self._loads = el
            for i in range(el.getSize()):
                ef = el.get(i).clone()
                ef.setDataSource(data)
                m.addForce(ef)
            self.state = m.initSystem()
            st = osim.Storage(f"{trial}_ik.mot")
        finally:
            os.chdir(cwd)
        self.model = m
        if st.isInDegrees():
            m.getSimbodyEngine().convertDegreesToRadians(st)
        st.pad(st.getSize() // 2)
        if cutoff_hz > 0:
            st.lowpassIIR(cutoff_hz)
        self.spl = osim.GCVSplineSet(5, st)
        cs = m.getCoordinateSet()
        s = self.state
        self.coords = [cs.get(i) for i in range(cs.getSize())]
        self.free = [c for c in self.coords if not c.isConstrained(s)]
        acts = m.getActuators()
        self.acts = [osim.ScalarActuator.safeDownCast(acts.get(i)) for i in range(acts.getSize())]
        self.names = [a.getName() for a in self.acts]
        self.is_muscle = np.array([osim.Muscle.safeDownCast(a) is not None for a in self.acts])
        self.lb = np.array([a.get_min_control() for a in self.acts], float)
        self.ub = np.array([a.get_max_control() for a in self.acts], float)
        self.opt = np.array([1.0 if mu else a.getOptimalForce()
                             for a, mu in zip(self.acts, self.is_muscle)])
        for a in self.acts:
            a.overrideActuation(s, True)

    def _set_kinematics(self, t: float):
        osim = _osim()
        s = self.state
        s.setTime(t)                       # external loads are looked up at the state time
        tv = osim.Vector(1, t)
        for c in self.coords:
            n = c.getName()
            if c.isConstrained(s) or not self.spl.contains(n):
                continue
            f = self.spl.get(n)
            c.setValue(s, f.calcValue(tv), False)
            c.setSpeedValue(s, f.calcDerivative(osim.StdVectorInt([0]), tv))
        self.model.assemble(s)
        self.model.realizeVelocity(s)
        qdd = []
        for c in self.free:
            n = c.getName()
            qdd.append(self.spl.get(n).calcDerivative(osim.StdVectorInt([0, 0]), tv) if self.spl.contains(n) else 0.0)
        return np.array(qdd)

    def _accel(self) -> np.ndarray:
        s = self.state
        self.model.realizeAcceleration(s)
        return np.array([c.getAccelerationValue(s) for c in self.free])

    def linearize(self, t: float):
        """Return (A, b, unit_force): accelerations of the free coordinates are qdd_0 + A a; b = qdd_des - qdd_0."""
        osim = _osim()
        s = self.state
        qdd_des = self._set_kinematics(t)
        unit = np.array([osim.Muscle.safeDownCast(a).calcInextensibleTendonActiveFiberForce(s, 1.0) if mu
                         else self.opt[j] for j, (a, mu) in enumerate(zip(self.acts, self.is_muscle))])
        for a in self.acts:
            a.setOverrideActuation(s, 0.0)
        qdd0 = self._accel()
        A = np.empty((len(self.free), len(self.acts)))
        for j, a in enumerate(self.acts):
            a.setOverrideActuation(s, float(unit[j]))
            A[:, j] = self._accel() - qdd0
            a.setOverrideActuation(s, 0.0)
        return A, qdd_des - qdd0, unit


def solve_frame(A, b, lb, ub, p: float = 2.0, x0=None, tol: float = 1e-10):
    """min sum |a|^p s.t. A a = b, lb <= a <= ub (SLSQP). Rows of A that are numerically zero are dropped."""
    keep = np.abs(A).max(axis=1) > 1e-9
    A, b = A[keep], b[keep]
    n = A.shape[1]
    if x0 is None:
        x0 = np.clip(np.zeros(n), lb, ub)
    f = (lambda x: (np.sum(x * x), 2 * x)) if p == 2 else (lambda x: (np.sum(np.abs(x) ** p), p * np.sign(x) * np.abs(x) ** (p - 1)))
    r = minimize(f, x0, jac=True, method="SLSQP", bounds=list(zip(lb, ub)),
                 constraints=[{"type": "eq", "fun": lambda x: A @ x - b, "jac": lambda x: A}],
                 options={"maxiter": 500, "ftol": tol})
    viol = float(np.max(np.abs(A @ r.x - b))) if len(b) else 0.0
    return r.x, r.success, viol


def run(problem: SOProblem, times, upper: dict[str, np.ndarray] | None = None, p: float = 2.0):
    """Solve every frame. upper: {actuator name: array over times} replacing max_control.
    Returns (forces DataFrame, activations DataFrame, info dict)."""
    lb0, ub0 = problem.lb.copy(), problem.ub.copy()
    lb0[np.isinf(lb0)] = -1e6
    ub0[np.isinf(ub0)] = 1e6
    idx = {n: i for i, n in enumerate(problem.names)}
    F, X, fails, viols, perf, msgs, bound_active = [], [], [], [], [], [], {}
    x = None
    for k, t in enumerate(times):
        A, b, unit = problem.linearize(float(t))
        ub = ub0.copy()
        for n, v in (upper or {}).items():
            ub[idx[n]] = max(min(ub0[idx[n]], float(v[k])), lb0[idx[n]])
        x, ok, viol = solve_frame(A, b, lb0, ub, p, x0=None if x is None else np.clip(x, lb0, ub))
        if not ok or viol > 1e-4:
            fails.append(float(t))
        viols.append(viol)
        perf.append(float(np.sum(np.abs(x) ** p)))
        msgs.append(None if ok else "SLSQP did not converge")
        for n in (upper or {}):
            j = idx[n]
            if x[j] >= ub[j] - 1e-4:
                bound_active[n] = bound_active.get(n, 0) + 1
        X.append(x.copy())
        F.append(x * unit)
    cols = problem.names
    forces = pd.DataFrame(F, columns=cols)
    forces.insert(0, "time", np.asarray(times, float))
    acts = pd.DataFrame(X, columns=cols)
    acts.insert(0, "time", np.asarray(times, float))
    return forces, acts, {"frames": len(times), "failed_frames": fails, "max_constraint_violation": float(max(viols)),
                          "upper_bound_active_frames": bound_active, "per_frame": list(zip(map(float, times), perf, viols, msgs))}


def write_outputs(forces: pd.DataFrame, acts: pd.DataFrame, info: dict, results_dir: str | Path, name: str,
                  log_path: str | Path, header: str = "") -> tuple[Path, Path]:
    """OpenSim-format force/activation files (as the StaticOptimization analysis names them) and a log
    with one 'time = .. Performance = .. Constraint violation = ..' line per frame (parse_so_log format)."""
    from kneemsfe.osimio.tables import write_storage
    d = Path(results_dir)
    d.mkdir(parents=True, exist_ok=True)
    f = write_storage(d / f"{name}_StaticOptimization_force.sto", forces, name=f"{name}_StaticOptimization_force")
    a = write_storage(d / f"{name}_StaticOptimization_activation.sto", acts, name=f"{name}_StaticOptimization_activation")
    lines = [header] if header else []
    for t, pf, v, msg in info["per_frame"]:
        if msg:
            lines.append(f"[warning] Optimizer failed: {msg} at time {t}")
        lines.append(f"[info] time = {t} Performance = {pf} Constraint violation = {v}")
    Path(log_path).write_text("\n".join(lines) + "\n")
    return f, a
