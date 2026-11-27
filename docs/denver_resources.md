# University of Denver knee resources: assessment and adoption

Status: 2 October 2026. Sources listed at the end; items marked *not verified* could not
be read in full and should be checked before citing.

## 1. What each resource provides

| Resource | Content | Format / software | Terms | Use in this pipeline |
| --- | --- | --- | --- | --- |
| [Specimen-Specific Models of the Healthy Knee](https://simtk.org/projects/knee_model) (SimTK `knee_model`) | CT and MR images of 7 specimens; solid reconstructions with probed ligament origins/insertions; quadriceps-driven knee-extension data (3 specimens, intact and cruciate-sectioned); sample FE models (laxity, extension) for one specimen | Images, STL, Abaqus input | SimTK licence per package | Geometry and ligament attachments; FE cross-code check against the Abaqus models |
| [Natural Knee Data](https://digitalcommons.du.edu/natural_knee_data/) | Same programme: 7 knees from 5 donors; per knee (e.g. [DU01](https://digitalcommons.du.edu/natural_knee_data/1/): 50 y M, BMI 41.4) CT (0.6 mm), MR (0.6 mm), STL bones and cartilage, ligament and cartilage points, laxity and extension kinematics/loads (CSV/Excel), Abaqus models | CSV, Excel, STL, TXT, Abaqus | Non-commercial; cite Harris et al. 2016 and Ali et al. 2016; DU co-authorship where applicable | **Ligament calibration and FE validation (native tissue)** |
| [Living Kinematics of the Knee](https://digitalcommons.du.edu/living_kinematics_knee/) | 8 knees (4 F, 4 M), 56-81 y; high-speed stereo radiography during seated knee extension, lunge, chair rise; 18 kinematic quantities (TF, PF, PT 6-DOF) versus flexion | CSV | CC BY-NC 4.0 | **6-DOF kinematic envelopes of older adults** for plausibility checks of secondary knee kinematics; no loads, no geometry |
| [Statistical Shape Model of the Knee](https://simtk.org/projects/ssm_knee) (`ssm_knee`) | SSM of femur, tibia, patella, cartilage and soft-tissue structures from MR images of 50 subjects; ICP correspondence; PCA of nodal coordinates and transformation matrices (shape and alignment) | Executable (formats not stated on the project page) | "SSM Knee Executable" licence | Prior for patient-specific geometry; method template for our `shape` module |
| [Probabilistic Tool](https://simtk.org/projects/prob_tool) (`prob_tool`) | Monte Carlo and advanced mean value methods for OpenSim; 5-95 % bounds and sensitivity factors | MATLAB | Not stated | Method template for our `uq` module (Python, no MATLAB dependency) |
| [KneeHub](https://simtk.org/projects/kneehub) | Five teams model the same specimens independently (development, calibration, benchmarking); specifications per team | Specifications (PDF), models, results | NIBIB R01EB024573 | DU oks003 calibration specification (ligament bounds, objective); benchmark results to compare our oks003 model against |
| [ReadySim](https://simtk.org/projects/readysim) | Software to scale a single-framework MS-FE lower-limb model from markers, estimate kinematics and muscle forces in Abaqus/Explicit; template model; example older-adult data (Kefala subject 5: F, 78 y) | MATLAB, Python 2.7, Abaqus/Explicit 2019; data DOI 10.18735/X6JK-9N41 | Open (licence to check on SimTK) | Example chair-rise and gait data of an older adult with published TF forces for cross-framework comparison |

## 2. Methods adopted, and where

| Topic | Denver practice (source) | Adopted as | Module |
| --- | --- | --- | --- |
| Uncertainty propagation | Monte Carlo through IK, ID, muscle forces; marker placement, soft-tissue artefact, segment and muscle parameters; movement artefact the largest source (1.8x any other) (Myers et al. 2015) | Parameter objects with sourced distributions; MC, LHS, Saltelli; 5-95 % bounds; rank correlation; Sobol S1/ST; model perturbation of markers, muscles, contact frames | `uq/`, `coupling/osim_xml.perturb`, `scripts/30_ms_uncertainty.py` |
| Shape variability | SSM of shape and alignment from MR (Rao et al. 2013, 20 specimens; ssm_knee, 50 subjects); FE of virtual subjects; up to 17 deg and 8 mm differences in joint mechanics across the population | Procrustes, PCA, MAP fit to partial data with prediction of unobserved structures and their SD (e.g. cartilage from CT bone); ICP surface fit; RBF morphing of template FE meshes | `shape/ssm.py`, `shape/morph.py` |
| Cartilage mesh | Hexahedral C3D8R, 0.5-1 mm (Andreassen et al. 2025) | Layered prisms split into conforming tetrahedra (DOLFINx); quality metrics; gmsh STL-to-volume route | `fe/meshing.py` |
| Contact | Pressure-overclosure based on elastic-foundation theory, verified against deformable contact (Hume et al. 2019; ReadySim: linear; Andreassen et al. 2025: tri-linear); friction 0.03 | Elastic-foundation law; monotone piecewise-linear pressure-overclosure fitted to deformable FE results; deformable Nitsche contact remains the reference | `fe/contact_models.py` |
| Ligaments | Bundles of point-to-point tension-only non-linear springs, calibrated to specimen laxity (Hume et al. 2019); DU oks003 bounds on stiffness and reference strain | Blankevoort law (toe strain 0.03 / transition 0.06); DU bounds stored for calibration and UQ (units to confirm) | `materials.py` |
| Calibration | Laxity RMSE per activity, sum of squared RMSE, 2 mm/deg criterion (DU spec); particle swarm then Nelder-Mead, 26 design variables (Andreassen et al. 2025) | Same objective; differential evolution then bounded Nelder-Mead | `calibration.py` |
| Materials (alternatives with source) | Cartilage E 15 MPa, nu 0.475; menisci transversely isotropic 140/20/20 MPa, nu 0.2/0.3; horn springs 10 x 200 N/mm; ligament toe strain 0.03 (Haut Donahue et al. 2002) | Stored with units and sources; Open Knee(s) parameters read from the .feb files are the default | `materials.py`, `fe/febio_import.read_feb_materials` |
| Kinematic validation | HSSR 6-DOF kinematics of older adults (Kefala et al. 2017) | Across-subject envelopes per flexion bin; fraction of predictions inside mean +/- 2 SD | `denver.py`, `scripts/21_denver_kinematics_envelope.py` |
| Visualisation | - | Uncertainty bands, Sobol bars, kinematic envelopes, plateau pressure maps | `viz.py` |

## 3. What is not adopted, and why

- **Single-framework MS-FE in Abaqus/Explicit (ReadySim; Hume et al. 2019).** It resolves
  muscle forces with deformable joints in one model, but the reported cost is 40 h for
  kinematics and 60 h for static optimisation of 13 time points on 16 to 32 cores. That
  rules out cohort studies and uncertainty propagation. Our route keeps OpenSim and FEniCSx
  in series and closes the loop through compartment contact points (`coupling/loop.py`).
  Critical point: the series approach omits the contribution of contact forces to joint
  torques that Hume et al. cite as a reason for single-framework models; state this in P1.
- **Advanced mean value method.** Sampling is simpler to verify; a surrogate is the planned
  route when single FE runs are expensive.
- **Commercial solvers.** Denver models run in Abaqus/Explicit; we use their published
  choices, not their input files, except as cross-code references.

## 4. Updated validation route

| Stage | Data | Quantity | Status |
| --- | --- | --- | --- |
| MS force | CAMS-Knee (requested), Grand Challenge | TF contact force, total and medial/lateral | Planned (P1) |
| MS force, older adult, chair rise | ReadySim example (78 y F) | TF force vs published 359 % BW (chair rise) and 265/254 % BW (gait peaks) | New; cross-framework comparison, not validation |
| Ligament calibration | Natural Knee Data laxity (DU01-DU04) | AP, VV, IE laxity; RMSE criterion 2 mm/deg | New (P3) |
| FE cross-code | DU Abaqus laxity/extension models; Open Knee(s) FEBio models | Kinematics, contact | New |
| FE native tissue | Open Knee(s) PF pressure; DU knee-extension data | Contact area, PF kinematics | Planned (P3) |
| 6-DOF kinematics, older adults | Living Kinematics (lunge, chair rise, extension) | Secondary TF/PF kinematics within envelopes | New (Tier B) |
| Reproducibility | KneeHub oks003 benchmark | Our oks003 predictions vs five teams | New |

Chair rise and lunge in older adults are also the activities closest to the
fear-of-falling downstream studies, so this route serves those studies directly.

## 5. Licence obligations

- Natural Knee Data: non-commercial; cite Harris et al. 2016 and Ali et al. 2016; include
  DU personnel as co-authors where applicable; commercial use requires DU permission.
- Living Kinematics: CC BY-NC 4.0; commercial use requires DU permission.
- SimTK packages: check each package's licence before redistribution.
- None of these data or derived files go into an industrial project without permission.

## Sources

- [Natural Knee Data](https://digitalcommons.du.edu/natural_knee_data/); [DU01](https://digitalcommons.du.edu/natural_knee_data/1/)
- [Living Kinematics of the Knee](https://digitalcommons.du.edu/living_kinematics_knee/); [subject page](https://digitalcommons.du.edu/living_kinematics_knee/1/)
- [SimTK knee_model downloads](https://simtk.org/frs/?group_id=310); [ssm_knee](https://simtk.org/projects/ssm_knee); [prob_tool](https://simtk.org/projects/prob_tool); [kneehub](https://simtk.org/projects/kneehub); [readysim](https://simtk.org/projects/readysim)
- [DU KneeHub calibration specification, oks003](https://simtk.org/docman/view.php/1061/11930/DU_ModelCalibrationSpec_OKS03.pdf)
- Hume DR et al. A lower extremity model for muscle-driven simulation of activity using explicit finite element modeling. J Biomech 2019;84:153-160. doi:10.1016/j.jbiomech.2018.12.040 (author manuscript provided)
- Hume DR et al. ReadySim: a computational framework for building explicit finite element musculoskeletal simulations directly from motion laboratory data. Int J Numer Method Biomed Eng 2020;36(11):e3396. doi:10.1002/cnm.3396 (author manuscript provided)
- [Myers CA et al. Ann Biomed Eng 2015, doi:10.1007/s10439-014-1181-7](https://link.springer.com/article/10.1007/s10439-014-1181-7)
- [Rao C et al. Med Eng Phys 2013;35(10):1450-1456, doi:10.1016/j.medengphy.2013.03.021](https://www.sciencedirect.com/science/article/abs/pii/S1350453313000842)
- [Andreassen TE et al. Front Bioeng Biotechnol 2025;13:1554836](https://www.frontiersin.org/journals/bioengineering-and-biotechnology/articles/10.3389/fbioe.2025.1554836/full)
- [Haut Donahue TL et al. J Biomech Eng 2002;124(3):273-280](https://hull.bme.ucdavis.edu/files/2011/07/Donahue_JBiomech_2002.pdf)
- [OpenSim Blankevoort1991Ligament documentation](https://opensim-org.github.io/opensim-moco-site/docs/1.3.0/html_user/classOpenSim_1_1Blankevoort1991Ligament.html)
- Harris MD et al. J Biomech Eng 2016;138(8):081004 ([abstract](https://asmedigitalcollection.asme.org/biomechanical/article-abstract/138/8/081004/370903/A-Combined-Experimental-and-Computational-Approach)); full text *not verified*
- Kefala V et al. Med Sci Sports Exerc 2017 (cited on the Living Kinematics page); full text *not verified*
