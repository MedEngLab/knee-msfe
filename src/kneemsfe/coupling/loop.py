"""Two-way MS <-> FE coupling through compartment contact-point locations.

Rationale: in compartment-resolved MS knee models (e.g. Lerner et al. 2015) the medial
and lateral tibiofemoral forces depend on the assumed mediolateral contact-point
locations (about 41 N of first-peak medial force per mm of shift in that model). The FE
model predicts where contact actually occurs for the given loads. Iterating

    contact points -> MS joint reaction (compartment forces) -> FE contact
    -> force-weighted compartment centres of pressure -> updated contact points

until the contact points stop moving makes the MS and FE stages mutually consistent.
The MS and FE steps are injected as callables so that each can run in its own
environment (e.g. via subprocess or a job scheduler) and so the loop can be unit-tested.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from .schema import FEResult, KneeLoadCase


@dataclass
class ContactPoints:
    """Mediolateral (TIB z, lateral positive) contact-point positions in mm."""
    medial_z_mm: float
    lateral_z_mm: float

    def as_array(self) -> np.ndarray:
        return np.array([self.medial_z_mm, self.lateral_z_mm])


@dataclass
class CouplingHistory:
    points: list[ContactPoints] = field(default_factory=list)
    fe_points: list[ContactPoints] = field(default_factory=list)
    medial_share: list[float] = field(default_factory=list)
    converged: bool = False
    iterations: int = 0


def fe_weighted_points(cases: list[KneeLoadCase], results: list[FEResult]) -> ContactPoints:
    """Force-weighted mean FE centre-of-pressure z per compartment across load cases."""
    by_id = {r.case_id: r for r in results}
    acc = {"medial": [0.0, 0.0], "lateral": [0.0, 0.0]}
    for c in cases:
        r = by_id.get(c.case_id)
        if r is None or not r.converged:
            continue
        for comp in ("medial", "lateral"):
            cr = r.compartments.get(comp)
            if cr is None or not np.isfinite(cr.cop_mm[2]) or cr.force_N <= 0:
                continue
            acc[comp][0] += cr.force_N * cr.cop_mm[2]
            acc[comp][1] += cr.force_N
    if acc["medial"][1] == 0 or acc["lateral"][1] == 0:
        raise ValueError("no converged FE contact in one compartment; cannot update contact points")
    return ContactPoints(acc["medial"][0] / acc["medial"][1], acc["lateral"][0] / acc["lateral"][1])


def medial_share(cases: list[KneeLoadCase]) -> float:
    """Mean medial fraction of the axial (TIB y) compartment forces across cases."""
    shares = []
    for c in cases:
        if "medial" in c.compartments and "lateral" in c.compartments:
            fm = abs(c.compartments["medial"].force_N[1])
            fl = abs(c.compartments["lateral"].force_N[1])
            if fm + fl > 0:
                shares.append(fm / (fm + fl))
    return float(np.mean(shares)) if shares else float("nan")


def run_coupling(initial: ContactPoints,
                 ms_step: Callable[[ContactPoints], list[KneeLoadCase]],
                 fe_step: Callable[[list[KneeLoadCase]], list[FEResult]],
                 *, relaxation: float = 0.5, tol_mm: float = 0.25, max_iter: int = 10) -> CouplingHistory:
    """Fixed-point iteration on the compartment contact points (under-relaxed)."""
    if not 0 < relaxation <= 1:
        raise ValueError("relaxation must be in (0, 1]")
    hist = CouplingHistory()
    p = initial
    for k in range(1, max_iter + 1):
        cases = ms_step(p)
        results = fe_step(cases)
        p_fe = fe_weighted_points(cases, results)
        hist.points.append(p)
        hist.fe_points.append(p_fe)
        hist.medial_share.append(medial_share(cases))
        hist.iterations = k
        delta = p_fe.as_array() - p.as_array()
        if np.max(np.abs(delta)) < tol_mm:
            hist.converged = True
            break
        new = p.as_array() + relaxation * delta
        p = ContactPoints(float(new[0]), float(new[1]))
    return hist
