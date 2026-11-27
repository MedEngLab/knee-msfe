"""Tissue material and connector definitions with sources, for MS and FE models.

Each entry stores value, unit and source. ``range`` gives a documented interval for
calibration or uncertainty analysis where a source provides one; otherwise it is None and
any interval used must be declared as an assumption in the study protocol.

Preferred practice: take parameters from the source model files themselves
(Open Knee(s) .feb via ``fe.febio_import.read_feb_materials``; OpenSim .osim) so that
cross-code comparisons share one parameter set, and use this table for documented
alternatives and ranges.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

DONAHUE_2002 = ("Haut Donahue TL, Hull ML, Rashid MM, Jacobs CR. A finite element model of the human knee "
                "joint for the study of tibio-femoral contact. J Biomech Eng 2002;124(3):273-280")
DU_KNEEHUB_OKS003 = ("University of Denver KneeHub model calibration specification for oks003 "
                     "(SimTK docman 1061/11930), Table 3 design-variable bounds")
ANDREASSEN_2025 = ("Andreassen TE et al. Validating subject-specific knee models from in vivo measurements. "
                   "Front Bioeng Biotechnol 2025;13:1554836")
HUME_2019 = ("Hume DR et al. A lower extremity model for muscle-driven simulation of activity using explicit "
             "finite element modeling. J Biomech 2019;84:153-160")
OPENSIM_BLANKEVOORT = "OpenSim Blankevoort1991Ligament API documentation (Blankevoort et al. 1991; Smith et al. 2016)"


@dataclass(frozen=True)
class Value:
    value: float | None
    unit: str
    source: str
    range: tuple[float, float] | None = None
    note: str = ""


# ----------------------------------------------------------------------------- FE tissues
CARTILAGE_LINEAR_ELASTIC = {
    "E": Value(15.0, "MPa", DONAHUE_2002),
    "nu": Value(0.475, "-", DONAHUE_2002),
}

MENISCUS_TRANSVERSELY_ISOTROPIC = {
    "E_circumferential": Value(140.0, "MPa", DONAHUE_2002),
    "E_radial": Value(20.0, "MPa", DONAHUE_2002),
    "E_axial": Value(20.0, "MPa", DONAHUE_2002),
    "nu_in_plane": Value(0.2, "-", DONAHUE_2002),
    "nu_out_of_plane": Value(0.3, "-", DONAHUE_2002),
    "G_out_of_plane": Value(None, "MPa", DONAHUE_2002, note="not transcribed; take from the paper"),
}

MENISCAL_ATTACHMENTS = {
    "horn_spring_each": Value(200.0, "N/mm", DONAHUE_2002, note="10 linear springs per horn (2000 N/mm per horn)"),
    "transverse_ligament": Value(200.0, "N/mm", DONAHUE_2002, note="single linear spring"),
}

TRABECULAR_BONE = {
    "E": Value(400.0, "MPa", DONAHUE_2002, note="only if bone is deformable; bones are usually rigid"),
    "nu": Value(0.3, "-", DONAHUE_2002),
}

CONTACT = {
    "cartilage_friction_denver": Value(0.03, "-", ANDREASSEN_2025, note="femoral-tibial cartilage, Abaqus/Explicit"),
    "cartilage_friction_frictionless": Value(0.0, "-", DONAHUE_2002, note="hard, frictionless contact"),
}

# ----------------------------------------------------------------------------- ligaments
LIGAMENT_LAW = {
    "toe_strain_eps_l": Value(0.03, "-", DONAHUE_2002, note="linear region for strain >= 2*eps_l"),
    "transition_strain": Value(0.06, "-", OPENSIM_BLANKEVOORT, note="= 2*eps_l; OpenSim default"),
    "damping": Value(0.003, "N s/strain", OPENSIM_BLANKEVOORT, note="OpenSim default"),
}

# Bounds used by the Denver team to calibrate oks003 (Table 3). Units are not stated in
# the specification (stiffness presumably per bundle); reference strain is given as a
# ratio of reference to slack length. Use as calibration/UQ bounds only after confirming units.
DU_LIGAMENT_BOUNDS = {
    "ACLam": ((50, 150), (0.85, 1.15)), "ACLpl": ((50, 150), (0.85, 1.15)),
    "PCLpm": ((30, 100), (0.85, 1.15)), "PCLal": ((30, 100), (0.85, 1.15)),
    "LCL": ((60, 200), (0.85, 1.15)), "MCLa/m/p": ((60, 180), (0.85, 1.15)),
    "dMCL": ((50, 180), (0.85, 1.15)), "PCAPm/l": ((50, 110), (0.75, 1.25)),
    "POL": ((30, 90), (0.75, 1.25)), "ALS": ((20, 140), (0.75, 1.25)), "PFL": ((10, 90), (0.75, 1.25)),
}


def blankevoort_force(strain, stiffness: float, transition_strain: float = 0.06):
    """Tension-only ligament force with quadratic toe region and linear region.

    f = k e^2 / (2 e_t) for 0 <= e <= e_t, f = k (e - e_t/2) for e > e_t, f = 0 for e < 0,
    with e_t = 2 eps_l. This is the form with continuous force and slope at e_t
    (equivalently f = k (e - eps_l) for e >= 2 eps_l, as in Haut Donahue et al. 2002).
    stiffness k in force/strain (N).
    """
    e = np.asarray(strain, float)
    et = transition_strain
    return np.where(e <= 0, 0.0, np.where(e <= et, stiffness * e ** 2 / (2.0 * et), stiffness * (e - 0.5 * et)))


def strain_from_lengths(length, slack_length):
    return np.asarray(length, float) / slack_length - 1.0


# ----------------------------------------------------------------------------- modelling choices (Denver)
DENVER_MODELLING_CHOICES = {
    "cartilage_elements": Value(None, "", ANDREASSEN_2025, note="hexahedral C3D8R, 0.5-1 mm target length"),
    "cartilage_contact": Value(None, "", HUME_2019,
                               note="pressure-overclosure based on elastic foundation theory, verified against deformable contact (Fitzpatrick et al. 2010)"),
    "ligaments": Value(None, "", HUME_2019,
                       note="bundles of point-to-point tension-only non-linear springs, calibrated to specimen laxity"),
    "tendons": Value(None, "", HUME_2019, note="patellar and quadriceps tendon as 2-D reinforced membranes wrapping cartilage and bone"),
    "muscles": Value(None, "", HUME_2019, note="20 three-element Hill-type musculotendon units (15 muscles)"),
    "calibration": Value(None, "", ANDREASSEN_2025, note="particle swarm (~750 iterations) then Nelder-Mead (~500); stiffness and reference strain"),
}
