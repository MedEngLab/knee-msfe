"""OpenSim to FEniCSx knee pipeline.

Subpackages
-----------
gc        Grand Challenge (SimTK kneeloads) reader, implant loads, OpenSim conversion
cams      CAMS-Knee export_proc reader, coordinate systems, implant-load processing
osimio    OpenSim file writers/readers (TRC, MOT/STO, ExternalLoads, setup XML)
msk       OpenSim workflow runner (scale, IK, ID, SO, JRA), QC and EMG processing
coupling  MS-to-FE load-case interface and the two-way contact-point coupling loop
fe        FEniCSx models (Hertz verification), meshing, contact laws, Open Knee(s) import
uq        sampling designs, uncertainty bounds, Sobol and rank sensitivity
shape     statistical shape models, partial-data fitting, RBF mesh morphing
materials tissue parameters with sources; calibration, denver, viz modules

OpenSim and DOLFINx are imported lazily inside the functions that need them.
"""

__version__ = "0.4.0"
