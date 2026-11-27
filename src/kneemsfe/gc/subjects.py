"""Grand Challenge subjects. Values from each competition's 'Competition Data Description.pdf'
and the README.txt files inside 'Synchronized Motion Data.zip' (read 2026-11-10).

Implant regressions (medial/lateral contact force) are copied verbatim from the README of the
listed competition. Units: forces N, moments N mm, after converting from lb and in-lb.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class GCSubject:
    sid: str
    competition: str            # folder prefix in the SimTK download
    zip_name: str
    side: str                   # implanted side
    mass_kg: float
    height_cm: float
    sex: str | None             # None where the description does not state it
    implant: str                # "eKnee4" (four uniaxial load cells) | "eTibia6" (6 components)
    implant_cols: tuple[str, ...]
    ml_regression: dict = field(default_factory=dict)
    regression_source: str = ""
    notes: str = ""


SUBJECTS = {
    "JW": GCSubject(
        "JW", "3.DataforFourthCompetition-latest", "Synchronized Motion Data.zip", "right", 66.7, 168.0, None,
        "eKnee4", ("PM", "AM", "AL", "PL"),
        # README (Fourth competition, eKnee Data): Zhao et al. 2007, J Orthop Res 25:593-602
        {"c1": 0.9871, "c2": 0.9683, "c3": 0.0387, "c4": 0.0211},
        "Fourth competition eKnee README (Zhao et al. 2007); validated for gait only",
        "Load cells in lb; F_medial = c1*AM + c2*PM + c3*AL + c4*PL.",
    ),
    "SC": GCSubject(
        "SC", "4.DataforThirdCompetition-latest", "Synchronized Motion Data.zip", "left", 78.4, 167.0, "female",
        "eTibia6", ("Fx", "Fy", "Fz", "Tx", "Ty", "Tz"),
        {"med": (0.942, 0.497, 0.0184), "lat": (-0.942, 0.503, -0.0184)},
        "Third competition Gait Trials eTibia README; 6 Hz Woltring-filtered data; validated for gait only",
    ),
    "PS": GCSubject(
        "PS", "2.DataforFifthCompetition-latest", "Synchronized Motion Data.zip", "left", 75.0, 180.0, "male",
        "eTibia6", ("Fx", "Fy", "Fz", "Tx", "Ty", "Tz"),
        {"med": (0.997, 0.494, 0.0179), "lat": (-0.997, 0.506, -0.0179),
         "med_id": (0.0, 0.510, 0.0213), "lat_id": (0.0, 0.490, -0.0213)},
        "Fifth competition Overground Gait eTibia README; '_id' variant omits Fx for comparison with "
        "inverse-dynamics-based predictions",
    ),
    "DM": GCSubject(
        "DM", "1.DataforSixthCompetition-latest", "Synchronized Motion Data.zip", "right", 70.0, 172.0, "male",
        "eTibia6", ("Fx", "Fy", "Fz", "Tx", "Ty", "Tz"),
        # The sixth-competition README gives no regression. The second-competition README (same
        # subject, same implant, 200 Hz data) gives one in terms of F_ML, F_SI, M_VV; mapped here to
        # Fx, Fz, Ty. ASSUMPTION: verify against published DM medial/lateral forces before use.
        {"med": (-0.876, 0.494, -0.0189), "lat": (0.876, 0.505, 0.0189)},
        "Second competition eTibia README (Meyer et al. 2011, SBC2011-53938), mapped to Fx, Fz, Ty; "
        "UNVERIFIED for the sixth-competition data",
        "Sixth-competition description: 70 kg; second competition: 67 kg (earlier visit).",
    ),
}

# x-axis of the eTibia frame points laterally for a left implant and medially for a right
# implant; y anterior; z inferior (+Fz = compression) ('eTibia Coordinate System.pdf').
LB_TO_N = 4.4482216152605
INLB_TO_NMM = 112.98482933333   # 1 in-lb = 0.112984829 N m
