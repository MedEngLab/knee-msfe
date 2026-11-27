"""Grand Challenge Competition to Predict In Vivo Knee Loads (SimTK `kneeloads`).

Readers and OpenSim conversion for the synchronized motion data of the third to sixth
competitions (subjects SC, JW, PS, DM). Self-contained: depends on numpy, pandas, scipy.

Modules
-------
subjects   subject table (mass, height, side, implant type) with the source of each value
io         robust CSV / TRC readers for the competition files (CR line ends, trailing commas)
implant    unit conversion and medial/lateral contact force from the documented regressions
lab        lab frame (X walkway, Y lateral, Z up) to OpenSim ground; facing direction
grf        per-sample foot assignment, per-foot resultant, COP and free moment
chair      seat-load estimate and seat-off/seat-on for chair-rise trials (chair not instrumented)
convert    one trial -> <trial>.trc, <trial>_grf.mot, <trial>_implant.sto, metadata
"""
