Third-party models are not redistributed here.

Grand Challenge analysis: download the medial-lateral knee model of Lerner et al. (2015)
(J Biomech 48:644-650) from its SimTK project as Med-LatKneeModel-latest.zip, place it in this
folder, and run
    python scripts/06_build_lerner_gc_model.py
which extracts it to models/MedLat_Knee_Model_Lerner_et_al/ and writes MedLat_Knee_Lerner_GC.osim
(the model with the 50 Grand Challenge markers) used by config/gc_*.toml.
