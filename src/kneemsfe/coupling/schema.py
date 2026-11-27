"""Interface between the musculoskeletal (OpenSim) and finite element (FEniCSx) stages.

The two stages run in separate environments (and possibly on different machines, e.g.
FE on HPC), so they exchange JSON files with an explicit schema rather than Python objects.

Tibial anatomical frame "TIB" used in all files (side-independent):
    x anterior, y proximal, z lateral; origin at the tibial reference point of the source
    model (OpenSim tibia frame origin, or CSJWI_TIB origin for CAMS-Knee measurements).
Left knees are mirrored into this frame; moments are negated under the mirror.
Forces are those acting ON the tibia; units N, N m, mm.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from ..cams.frames import transform_force_moment

SCHEMA_LOADS = "kneemsfe/loadcases/0.1"
SCHEMA_FE = "kneemsfe/feresults/0.1"

# OpenSim tibia frame (x anterior, y superior, z to the subject's right) -> TIB
_OS_TO_TIB = {"right": np.diag([1.0, 1.0, 1.0]), "left": np.diag([1.0, 1.0, -1.0])}
# CSJWI_TIB anatomical components (x lateral, y anterior, z superior) -> TIB (cyclic permutation)
_JWI_TO_TIB = np.array([[0.0, 1.0, 0.0], [0.0, 0.0, 1.0], [1.0, 0.0, 0.0]])


@dataclass
class Compartment:
    force_N: list[float]                  # 3-vector in TIB
    contact_point_mm: list[float]         # point of application in TIB


@dataclass
class KneeLoadCase:
    case_id: str
    subject: str
    side: str
    trial: str
    source: str                           # "opensim-jra" | "cams-measured" | ...
    time_s: float
    force_N: list[float]                  # total tibiofemoral force on the tibia, TIB
    moment_Nm: list[float]                # about moment_ref_mm, TIB
    moment_ref_mm: list[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    flexion_deg: float | None = None
    stance_pct: float | None = None
    compartments: dict[str, Compartment] = field(default_factory=dict)
    notes: str = ""


@dataclass
class CompartmentResult:
    cop_mm: list[float]                   # FE centre of pressure in TIB
    force_N: float                        # FE contact force magnitude in the compartment
    peak_pressure_MPa: float | None = None
    contact_area_mm2: float | None = None


@dataclass
class FEResult:
    case_id: str
    compartments: dict[str, CompartmentResult]
    converged: bool = True
    solver: dict = field(default_factory=dict)


def opensim_to_tib(F, M, side: str):
    T = np.eye(4)
    T[:3, :3] = _OS_TO_TIB[side.lower()]
    return transform_force_moment(T, F, M)


def jwi_to_tib(F, M):
    T = np.eye(4)
    T[:3, :3] = _JWI_TO_TIB
    return transform_force_moment(T, F, M)


def _to_jsonable(obj):
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, (np.floating, np.integer)):
        return obj.item()
    raise TypeError(type(obj))


def save_load_cases(path: str | Path, cases: list[KneeLoadCase], meta: dict | None = None) -> Path:
    path = Path(path)
    payload = {"schema": SCHEMA_LOADS, "meta": meta or {}, "cases": [asdict(c) for c in cases]}
    path.write_text(json.dumps(payload, indent=2, default=_to_jsonable))
    return path


def load_load_cases(path: str | Path) -> tuple[list[KneeLoadCase], dict]:
    payload = json.loads(Path(path).read_text())
    if payload.get("schema") != SCHEMA_LOADS:
        raise ValueError(f"unexpected schema {payload.get('schema')!r}")
    cases = []
    for d in payload["cases"]:
        d["compartments"] = {k: Compartment(**v) for k, v in d.get("compartments", {}).items()}
        cases.append(KneeLoadCase(**d))
    return cases, payload.get("meta", {})


def save_fe_results(path: str | Path, results: list[FEResult], meta: dict | None = None) -> Path:
    path = Path(path)
    payload = {"schema": SCHEMA_FE, "meta": meta or {}, "results": [asdict(r) for r in results]}
    path.write_text(json.dumps(payload, indent=2, default=_to_jsonable))
    return path


def load_fe_results(path: str | Path) -> tuple[list[FEResult], dict]:
    payload = json.loads(Path(path).read_text())
    if payload.get("schema") != SCHEMA_FE:
        raise ValueError(f"unexpected schema {payload.get('schema')!r}")
    out = []
    for d in payload["results"]:
        d["compartments"] = {k: CompartmentResult(**v) for k, v in d["compartments"].items()}
        out.append(FEResult(**d))
    return out, payload.get("meta", {})
