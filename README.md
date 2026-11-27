# knee-msfe: OpenSim to FEniCSx knee pipeline

> **Paper release.** For the Grand Challenge analysis (Journal of Biomechanics submission), see
> [PAPER.md](PAPER.md): data sources, environment, run order, and where each result comes from.
> Licence: MIT (`LICENSE`); citation: `CITATION.cff`.

Musculoskeletal (OpenSim) to finite element (FEniCSx) workflow for tibiofemoral contact
mechanics, validated against CAMS-Knee in vivo implant data (Taylor et al., J Biomech
2017). This first version is built on the free CAMS-Knee sample (subject K8L, level
walking and squat) and is ready to take the full dataset once access is granted.

## Grand Challenge validation (current primary route)

CAMS-Knee access is pending; the musculoskeletal stage is validated against the Grand
Challenge instrumented-implant data (four subjects: JW, SC, DM, PS). See
`../../Data/README_data_map.md` for the data inventory and the assumptions marked "check".

1. `python scripts/01_gc_to_opensim.py --config config/gc_jw.toml` (any environment): extracts
   the competition zip once to `<work_dir>/gc_raw`, writes `<work_dir>/opensim_inputs/`
   (TRC, per-foot GRF `.mot`, implant loads `.sto`, `static.trc`, `conversion_meta.json`,
   `conversion_summary.csv`). Work directories: `Paper2_SimFE/work/gc_<subject>/`.
2. `python scripts/06_build_lerner_gc_model.py` (once): extracts the Lerner et al. (2015)
   model from `models/Med-LatKneeModel-latest.zip`, renames the duplicated left knee joint to
   `knee_l`, adds the 50 Grand Challenge markers (bony landmarks from the model's own bone
   meshes plus 10 mm; cluster markers as initial guesses for the MarkerPlacer), and prints the
   implied scale factors per subject. `[model]` in `config/gc_*.toml` is filled for this model
   (total = `knee_r`/`knee_l`, medial = `med_cond_joint_*`, lateral = `lat_cond_joint_*`).
3. `python scripts/02_run_opensim.py --config config/gc_jw.toml --trial jw_ngait_og1` (knee-msk).
   Check in `qc.json` and the OpenSim log, in this order: scale factors, static marker errors
   (bony landmarks below 2 cm), IK RMS below 2 cm, pelvis residuals, and medial + lateral = total.
   Gait: first implanted stance fully on force plates. Chair rise: first window without
   estimated seat load (the chair is not instrumented).
4. `python scripts/04_gc_compare_contact_force.py --config config/gc_jw.toml --trial jw_ngait_og1`:
   total (axial), resultant (eTibia subjects), medial and lateral (if compartment joints are set).

Analysis windows come from the data: only stances in which the implanted foot is on a
force plate whenever it touches the ground (marker-based check) are used, because the
implanted-leg joint loads depend only on loads distal to each joint.

## Provenance and solution checks

Every step (conversion, scale, IK, ID, SO, JRA, comparison) writes
`<work_dir>/provenance/<step>__<trial>.json` with the SHA-256 of each file it read and wrote,
the software versions and, for code that shapes results without being a file input, a
fingerprint of the source. A step is *current* only if its inputs and outputs are unchanged
and everything upstream is current. Scripts 02, 04, 07 and 08 stop with the reason when they
would build on a stale or missing result (`--allow-stale` for debugging only); metrics files
carry the short hashes of the scaled model, IK, SO and JRA outputs they derive from.

- `python scripts/09_provenance_status.py --config <cfg> --why`: current / stale / missing per
  trial and step; exit code 1 if anything is not current.
- `python scripts/08_gc_solution_checks.py --config <cfg>`: static-optimization convergence
  (from `opensim/logs/so_<trial>.log`), saturated muscles and reserves of the implanted leg,
  pelvis residuals where every foot on the ground is on a force plate (residual thresholds of
  Hicks et al. 2015, Sec. 3.1.3).
- `qc.json` is an index rebuilt from `qc_<trial>.json` and is never read by the pipeline.

## Marker check

Conversion (script 01) compares, in every dynamic trial, the distances between the pelvis, thigh,
shank and foot markers of each segment with the static trial (`kneemsfe.gc.marker_qc`); markers off
by more than 50 mm are removed for those frames, or for the whole trial if that happens in more than
20 % of frames, and `[data] exclude_markers` removes markers for a subject. What was removed is in
`<trial>_meta.json` ("marker_qc") and `conversion_summary.csv`. Subject-level exclusions and their
evidence are documented in the configs (SC_chairrise2 excluded; DM R.Thigh.Lateral removed).

## Filtering

Ground reaction forces are low-pass filtered in the conversion (script 01) at the cutoff of the generalized
coordinates in ID, SO and JRA (`[opensim] coordinate_cutoff_hz`, 6 Hz), so forces and kinematics are filtered
alike (Kristianslund et al. 2012); `[data] grf_cutoff_hz` overrides. Matched since 2026-11-19; before, 15 Hz
forces with 6 Hz coordinates. Container check (`work/_container_checks/2026-11-19/filter/FILTER_CHECK.md`):
residual force peak 9.8-15.2 % -> 7.5-9.0 %, residual moment unchanged, knee total RMSE -0.01 to -0.09 BW.
Sensitivity variant: `gc_<id>_grf15.toml` (15 Hz forces), report `work/GC_FILTER_SENSITIVITY.md`.

## Ground reaction force check

Conversion also checks the direction of the mediolateral ground reaction force
(`kneemsfe.gc.grf.ml_consistency`): in single support on one plate (that plate > 200 N, every other plate
< 20 N), the fraction of samples in which the lab Fy points from the centre of pressure towards the
pelvis-marker centroid, per plate and pooled (`<trial>_meta.json` "grf_ml_consistency",
`conversion_summary.csv` "grf_ml_towards_pelvis"). Gait trials below 0.5 print a warning. Uncorrected
values: JW 0.90-0.97, PS 0.90-0.96, DM 0.97-1.00, SC 0.17 (raw). Not meaningful without single support
(static, chair rise).

`[data] grf_sign = [sx, sy, sz]` (with the required `grf_sign_source`) multiplies the lab-frame plate forces
of every trial before the per-foot loads are formed; COP is kept and the moments are recomputed. SC
(`gc_sc.toml`, `gc_sc_l1.toml` and every config based on them): Fy reversed (2026-11-17). Evidence:
mediolateral force away from the body in single support on all plates and trials, anticorrelated with the
pelvis mediolateral acceleration; with Fy reversed the pelvis frontal residual falls from 94/36 to 28/10 N m
(peak/RMS) and the predicted medial share equals the measured one
(`work/_container_checks/2026-11-17/sc_frontal/SC_FRONTAL_CHECK.md`). After the correction SC's gait trials
score 0.74-0.88.

## Knee personalization (Level 1)

`[model.personalization]` (configs `gc_<id>_l1.toml`, work folders `work/gc_<ID>_L1`) sets the
implanted knee's frontal-plane alignment (femoral and tibial parts, varus +) and the medial/lateral
compartment contact locations of the Lerner et al. (2015) mechanism (`kneemsfe.msk.personalize`).
Scaling: a body-scaling-only ScaleTool run gives the knee-region scale factor; the generic model is
personalized with contact offsets divided by that factor (angles are not scaled); one ordinary ScaleTool
run (scaling and marker placement) then follows, as at Level 0. A first implementation that placed
markers on an already scaled, personalized model (two ScaleTool stages) gave placements that depended
on the path and the OpenSim version (JW: up to 0.45 BW at the second peak); it was replaced on
2026-11-13. `opensim/personalization.json` records the scale factor and a geometric check (the run
stops if the scaled contact offsets differ from the targets by more than 0.1 mm).
`[model] static_coordinate_tasks = {coordinate = weight}` holds coordinates at their default value
during marker placement, as OpenSim reference scale setups do for the subtalar and mtp angles. All GC
configs use it since 2026-11-13: without it the fitted standing pose had mtp 16-37 deg and subtalar down
to -40 deg (heel and toe are the only weighted foot markers; the toe medial/lateral markers lie on the
toe axis), and these offsets carried into gait. `[model] locked_coordinates = [...]` locks coordinates at
0 in the generic model (tested, not used: higher marker error, no lower sensitivity to the static fit).
Static optimization: when OpenSim's initial muscle equilibrium (Thelen2003Muscle) fails at the first
frame, `02` and `10` move the start one sample earlier (up to 3; `runner.run_so`) and record
`start_shift_samples` in the QC. `run_gc_subject.sh` without `--rra` moves RRA results of an earlier
run to `<work_dir>/_superseded/rra_<date-time>/`, because they are stale after the rerun.
Sources, fixed before any Level 1 result was seen: DM from Lerner et al. (2015) (standing radiograph);
JW and SC from the competitions' CT/implant OpenSim models (`scripts/14_gc_knee_geometry.py`,
`kneemsfe.gc.implant_geometry`; medial side identified from the models' markers); PS has none.
Level 0 (generic, `gc_<id>.toml`) remains the primary analysis.

## Calibration sensitivity (static fit)

Pre-specified sensitivity of the Level 0 results to the static fit. `config/gc_<id>_cal.toml` extends
`gc_<id>.toml` (`base_config_file`; `kneemsfe.config.load_config` merges tables key by key, other values
replaced) and changes only the heel and toe static marker weights (1 instead of 10); work folder
`work/gc_<ID>_cal`. Heel and toe are the only weighted foot markers in the static fit, so they set foot
orientation at marker placement; the ankle angle then shifts the gastrocnemius-soleus partition of the
plantarflexor moment in late stance. Run each variant in full, then compare:

    for s in jw sc ps dm; do bash scripts/run_gc_subject.sh config/gc_${s}_cal.toml || break; done
    python scripts/15_calibration_sensitivity.py --configs config/gc_{jw,sc,ps,dm}_cal.toml

Level 1: `config/gc_<id>_l1_cal.toml` (JW, SC, DM) extends `gc_<id>_l1.toml` with the same change
(`work/gc_<ID>_L1_cal`):

    for s in jw sc dm; do bash scripts/run_gc_subject.sh config/gc_${s}_l1_cal.toml || break; done
    python scripts/15_calibration_sensitivity.py --configs config/gc_{jw,sc,dm}_l1_cal.toml \
        --out ../../work/GC_CALIBRATION_SENSITIVITY_L1.md

`15` refuses to run unless both runs are current, and writes `work/GC_CALIBRATION_SENSITIVITY.md|csv`
(or `--out`):
per trial and quantity, the RMS and maximum of the predicted-force difference (BW) on the comparison
interval and the change in bias and peak errors, plus the static pose change and the gait marker error.
Scratch tests (2026-11-13, OpenSim 4.6): static pose up to 2.4 deg (ankle) and 10.6 deg (hip rotation);
second-peak error changed by up to 0.67 BW per trial (PS), chair rise by up to 0.35 BW.

## Body mass and EMG checks

- Body mass: `python scripts/16_gc_body_mass.py --configs config/gc_{jw,sc,ps,dm}.toml` writes
  `work/GC_BODY_MASS.md|csv`: mean total vertical ground reaction force over complete steps (foot strike to
  the next foot strike of the other foot, both feet on force plates) / g. JW 66.2 kg (documented 66.7),
  SC 78.8 (78.4), DM 70.5 (70.0), PS 82.7 ± 0.5 (documented 75; pelvis vertical residual -0.10 BW in every
  trial; RRA asked +7.5 kg). `[subject] body_mass_kg` with `body_mass_source` overrides the documented mass
  everywhere (scaling, BW normalization, seat detection, residual checks); PS uses 82.7 kg since 2026-11-15,
  with `config/gc_ps_mass75.toml` as the 75 kg sensitivity variant
  (`python scripts/15_calibration_sensitivity.py --configs config/gc_ps_mass75.toml --title "body mass"
  --out ../../work/GC_MASS_SENSITIVITY.md`).
- EMG: `python scripts/17_gc_emg_compare.py --configs config/gc_{jw,sc,ps,dm}.toml` writes
  `work/GC_EMG_SO.md|csv` and `validation/emg_vs_so.csv`: EMG envelopes (20-450 Hz band-pass, rectified,
  6 Hz low-pass) normalized to each channel's largest envelope over all of the subject's trials in the zip
  (maximum-contraction trials exist only for some muscles; PS has none in the released data), against
  static-optimization activation over implanted stance (r, early and late stance means). `--pattern chairrise`
  does the same over the chair-rise seat-unloaded window (first/last 40 %: rise/sit-down) and writes
  `work/GC_EMG_SO_chairrise.md|csv`.

## EMG-bounded static optimization

`[opensim] so_method = "python"` replaces OpenSim's StaticOptimization analysis in `02` with
`kneemsfe.msk.emg_so`: the same formulation (minimum sum of squared activations; muscle force =
activation x active fiber force with an inextensible tendon; actuator control bounds; accelerations of the
unconstrained coordinates equal to the spline accelerations of the 6 Hz filtered IK), with A and the
passive accelerations from forward dynamics of the full model (constraints, external loads) one actuator
at a time, solved per IK frame with SLSQP. It writes the same force/activation files and log format, so JRA,
04, 07, 08, 12 and 13 run unchanged. Check (PS gait, OpenSim 4.6): knee force within 0.024 BW of OpenSim
SO, agreement metrics within 0.007 BW (chair rise within 0.03 BW in the metrics; flat optimum with large
lumbar reserves). `config/gc_jw_pyso.toml` repeats the check on the Mac.

`[opensim] emg_upper_bound` (`"all"` or a list of channels, `kneemsfe.msk.gc_emg.EMG2MODEL`) bounds the
activation of the implanted-side muscles by their normalized EMG envelopes (`emg_bound_floor`, default
0.02); normalization cached in `opensim_inputs/emg_normalization.json`. Variants: `gc_<id>_emg.toml`
(rectus femoris, gastrocnemii and, since 2026-11-16, hamstrings; Level 1: `gc_<id>_l1_emg.toml`) and `gc_<id>_emgall.toml` (all 15
channels; infeasible with the generic strengths in scratch tests: ankle reserves 39-93 N m). Compare a
variant with its reference:

    python scripts/15_calibration_sensitivity.py --configs config/gc_{jw,sc,ps,dm}_emg.toml \
        --title "EMG-bounded static optimization" --out ../../work/GC_EMG_SO_EFFECT.md

### Implant-blind selection of the bounded muscles

`emg_upper_bound = "rule"` chooses the bounded channels per task (gait, chair rise) without the implant force
(`kneemsfe.msk.gc_emg.rule_selection`): a channel is bounded if the standard-SO activation of a reference run
(`emg_rule_reference_dir`, same strength and inputs) exceeds its normalized EMG envelope (floor 0.02) by more than
`emg_rule_delta` (0.10) in at least `emg_rule_fraction` (10 %) of the frames, in at least `emg_rule_trial_share`
(half) of the task's trials. `emg_rule_candidates = "knee"` restricts the candidates to channels whose model
muscles cross the knee (moment arm > 1 mm about the knee flexion coordinate). The selection, the per-trial shares
and the reference activation files are written to `opensim/emg_rule_selection_<task>.json` and recorded in
provenance. Variants: `gc_<id>_emgknee_f15.toml` (knee-crossing candidates, x1.5; the recommended EMG-bounded
model), `gc_<id>_emgrule_f15.toml` (all 15 channels as candidates; reported as infeasible: reserves up to 103 %),
`gc_<id>_emgknee.toml` (generic strength), `gc_<id>_emgknee_d05_f15.toml` and `gc_<id>_emgknee_d20_f15.toml`
(threshold sensitivity). Run the reference (`gc_<id>_f15.toml` or `gc_<id>.toml`) first.

    for s in jw sc ps dm; do bash scripts/run_gc_subject.sh config/gc_${s}_emgknee_f15.toml || break; done
    python scripts/15_calibration_sensitivity.py --configs config/gc_{jw,sc,ps,dm}_emgknee_f15.toml \
        --title "EMG-bounded static optimization, implant-blind selection (knee-crossing), strength x1.5" \
        --out ../../work/GC_EMG_RULE_EFFECT_F15.md
    python scripts/13_gc_cross_subject.py --configs config/gc_{jw,sc,ps,dm}_emgknee_f15.toml --out ../../work/GC_SUMMARY_EMGKNEE_F15.md

## Muscle strength

ScaleTool does not change `max_isometric_force`, so every scaled model keeps the generic strengths.
`[model] max_isometric_force_scale` (with the required `max_isometric_force_source`) multiplies every
muscle's maximum isometric force in a copy of the scaled model (`opensim/scaled_strength.osim`) used for SO
and JRA only; scaling, IK and ID are unaffected. Active and passive fiber force both scale with it.

With the generic strengths the EMG variants failed the reserve criterion (reserve >= 5 % of the net joint
moment, `solution_checks`) in 8 of 25 gait trials (JW, SC, PS), with hip and ankle muscles saturated in late
stance. At x1.5 every gait trial passes, in both the standard and the EMG run. Variants:
`gc_<id>_f15.toml` (standard SO, x1.5) and `gc_<id>_emg_f15.toml` (EMG bounds, x1.5; its reference is
`gc_<id>_f15.toml`, so script 15 gives the EMG effect at equal strength); Level 1: `gc_<id>_l1_f15.toml` and
`gc_<id>_l1_emg_f15.toml` (JW, SC, DM). 1.5 is a sensitivity value, not a
calibrated subject strength. Strength is not neutral for standard SO (x1.5: SC gait peak 2 error
1.44 -> 0.79 BW).

    for s in jw sc ps dm; do bash scripts/run_gc_subject.sh config/gc_${s}_f15.toml || break; done
    for s in jw sc ps dm; do bash scripts/run_gc_subject.sh config/gc_${s}_emg_f15.toml || break; done
    python scripts/15_calibration_sensitivity.py --configs config/gc_{jw,sc,ps,dm}_f15.toml \
        --title "maximum isometric force x1.5 (standard static optimization)" --out ../../work/GC_STRENGTH_F15.md
    python scripts/15_calibration_sensitivity.py --configs config/gc_{jw,sc,ps,dm}_emg_f15.toml \
        --title "EMG-bounded static optimization at muscle strength x1.5" --out ../../work/GC_EMG_SO_EFFECT_F15.md
    python scripts/13_gc_cross_subject.py --configs config/gc_{jw,sc,ps,dm}_f15.toml --out ../../work/GC_SUMMARY_F15.md
    python scripts/13_gc_cross_subject.py --configs config/gc_{jw,sc,ps,dm}_emg_f15.toml --out ../../work/GC_SUMMARY_EMG_F15.md
    for s in jw sc dm; do bash scripts/run_gc_subject.sh config/gc_${s}_l1_f15.toml || break; done
    for s in jw sc dm; do bash scripts/run_gc_subject.sh config/gc_${s}_l1_emg_f15.toml || break; done
    python scripts/15_calibration_sensitivity.py --configs config/gc_{jw,sc,dm}_l1_emg_f15.toml \
        --title "EMG-bounded static optimization at muscle strength x1.5, Level 1" --out ../../work/GC_EMG_SO_EFFECT_L1_F15.md
    python scripts/13_gc_cross_subject.py --configs config/gc_{jw,sc,dm}_l1_f15.toml --out ../../work/GC_SUMMARY_L1_F15.md
    python scripts/13_gc_cross_subject.py --configs config/gc_{jw,sc,dm}_l1_emg_f15.toml --out ../../work/GC_SUMMARY_L1_EMG_F15.md

## Knee-force decomposition and extensor lever arm

- `python scripts/18_gc_knee_force_decomposition.py --configs <cfgs>`: axial contributions of the
  knee-crossing muscle groups to the predicted contact force at both peaks of every trial
  (`kneemsfe.msk.decompose`; muscle sum + remainder = JRA compression), knee flexion, ID knee moment,
  vasti moment arm and muscle forces; `validation/knee_force_decomposition.csv`, `work/GC_DECOMPOSITION.md|csv`.
- `python scripts/19_gc_lever_arm.py --configs config/gc_{jw,sc,ps,dm}.toml`: model effective extensor lever
  arm (vasti moment arm / axial factor, hip 80 deg) against (A) the dynamometer trials (`[data]
  gc_strength_zip_file`; JW, SC, DM; extension torque / implant axial force, after aligning the two files on
  their common vastus lateralis channel and with pre-set acceptance rules, `kneemsfe.msk.lever_arm.ACCEPT`)
  and (B) the chair-rise peaks (needs 18). Writes `work/GC_LEVER_ARM.md|csv|png`. Scratch run (2026-11-16,
  OpenSim 4.6): model 27-28 mm at 90 deg; SC isometric 50 mm, SC isokinetic 50-65 mm (offset-corrected,
  25-75 deg); PS and DM chair rise 29-41 mm; JW (eKnee) implausibly high (63-69 mm), DM dynamometer
  implant data rejected (offsets, no force-torque coupling).

## RRA sensitivity (residual reduction)

- `python scripts/10_rra_sensitivity.py --config <cfg> --trial <trial>`: two RRA passes
  (torso COM adjustment, then all masses scaled by the recommended total mass change) on a copy of
  the scaled Lerner model with the condyle weld constraint disabled and condyle coordinates locked;
  RRA kinematics resampled to the IK frames; masses/COM copied to the full model; ID, SO and JRA
  rerun. Task weights, actuator optimal forces, control bounds, regular optimization target and
  `cmc_time_window` = 0.001 s follow the OpenSim gait2354 reference RRA setup
  (opensim-models/Pipelines/Gait2354_Simbody). RRA needs every external load, so it runs only where
  every foot on the ground is on a force plate (trimmed by 0.1 s); knee forces are compared on the
  overlap of that window with the implanted-leg analysis window. Output:
  `validation/<trial>_rra_sensitivity.json`, provenance step `rra`.
- `python scripts/11_rra_summary.py --config <cfg>`: table over trials
  (`validation/rra_sensitivity_<pattern>.csv`).

## Results note

`python scripts/12_results_note.py --config <cfg>` writes `<work_dir>/RESULTS.md` (tables and
definitions only) from the current result files; it refuses to write if any reported step is not
current. `scripts/run_gc_subject.sh <cfg> [--rra]` runs the whole chain and ends with this note.
`python scripts/13_gc_cross_subject.py --configs config/gc_jw.toml config/gc_sc.toml config/gc_ps.toml
config/gc_dm.toml` writes `work/GC_SUMMARY.md|csv` across subjects under the same rule.
Hand-written result reports are not kept next to the data; superseded ones are in
`Paper2_SimFE/_superseded/`.

## What is in place

| Stage | Module / script | Status |
| --- | --- | --- |
| CAMS-Knee CSV reader, column classification, rates | `cams/io.py`, `00_inspect_cams.py` | Unit-tested on synthetic files in the documented format; first check on the real sample pending |
| CAMS-Knee coordinate systems (Tables 1, 3, 4), left-knee mirroring | `cams/subjects.py`, `cams/frames.py` | Tested against the description's worked example and table handedness |
| Plateau centre of pressure, medial/lateral split | `cams/implant.py` | Tested |
| Lab to OpenSim frame, TRC, GRF MOT, ExternalLoads, gap filling, filtering | `osimio/*`, `grf.py`, `signal.py`, `01_cams_to_opensim.py` | Tested end to end on synthetic data |
| Sit-to-stand-to-sit: stool force plate (fixed or detected), stool-weight tare, seat-off/seat-on events, seat load on pelvis or split over pelvis and femurs, analysis window | `grf.py`, `osimio/convert.py`, `[seat]` in the config, `01`/`02` scripts | Tested on a synthetic sit-to-stand-to-sit trial (load balance, events, ExternalLoads) |
| Scale, IK, ID, SO, JRA setup files and runners, QC | `osimio/setups.py`, `msk/runner.py`, `02_run_opensim.py` | Written; first run on your machine (OpenSim not installable in the build environment) |
| EMG envelopes (48 ms delay correction, peak normalisation) | `msk/emg.py` | Tested |
| MS to FE load-case files, FE to MS results files | `coupling/schema.py`, `coupling/export.py`, `03_export_load_cases.py` | Tested |
| Two-way coupling loop (contact-point update) | `coupling/loop.py`, `coupling/osim_xml.py` | Tested with stub MS/FE steps; real steps need the model frame names |
| RQ1 agreement metrics | `validation.py`, `04_compare_contact_force.py` | Metrics tested; script runs after JRA |
| Hertz line-contact verification in DOLFINx (H1a, Gate K1) | `fe/hertz_dolfinx.py`, `10_fe_hertz_verification.py` | Written for DOLFINx 0.10; first run on your machine |
| Open Knee(s) / FEBio mesh import to XDMF | `fe/febio_import.py`, `11_feb_to_xdmf.py` | Parser tested on spec 2.0 and 2.5 snippets |
| Uncertainty and sensitivity (MC, LHS, Saltelli/Sobol, 5-95 % bounds, rank correlation) | `uq/`, `30_ms_uncertainty.py` | Estimators tested (Ishigami benchmark); MS propagation script runs after 02 |
| Model perturbation for UQ (markers, muscles, contact frames) | `coupling/osim_xml.perturb` | Tested |
| Statistical shape models, partial-data fit with prediction SD, RBF mesh morphing | `shape/` | Tested on synthetic shapes |
| Layered cartilage meshing, tet quality, gmsh STL-to-volume | `fe/meshing.py` | Extrusion and quality tested; gmsh route first run on your machine |
| Elastic-foundation and pressure-overclosure contact laws, calibration fit | `fe/contact_models.py` | Tested |
| Materials with sources (FE tissues, ligaments, Denver choices); .feb material reader | `materials.py`, `fe/febio_import.py` | Tested |
| Ligament calibration (DU objective, global + Nelder-Mead) | `calibration.py` | Tested on a toy laxity model |
| Denver data readers and older-adult kinematic envelopes | `denver.py`, `05_inspect_table.py`, `21_denver_kinematics_envelope.py` | Tested on synthetic tables |
| Figures (bands, Sobol bars, envelopes, pressure maps) | `viz.py` | Render test |
| Grand Challenge reader, implant loads (lb, in-lb to SI; README regressions), foot assignment, GRF coverage windows, chair-rise seat-load estimate, conversion | `gc/`, `01_gc_to_opensim.py`, `04_gc_compare_contact_force.py`, `config/gc_*.toml` | Run on all four subjects' gait and chair-rise trials; unit-tested |
| Knee FE model with two-body contact (dolfinx-contact) | - | Next step, after Gate K1 |

What was taken from the University of Denver models and data, and why, is in
`docs/denver_resources.md`.

Run the tests in either environment: `python -m unittest discover -s tests` (or `pytest`).

## Environments

Two environments, because OpenSim and DOLFINx have independent dependency stacks. They
exchange plain JSON/STO files, so the FE stage can also run on HPC.

```bash
# musculoskeletal stage
conda env create -f environments/env-msk.yml
conda activate knee-msk && pip install -e .
python -c "import opensim as osim; print(osim.GetVersion())"

# finite element stage (DOLFINx 0.10, enough for the Hertz verification)
conda env create -f environments/env-fe.yml
conda activate knee-fe && pip install -e .
python -c "import dolfinx; print(dolfinx.__version__)"

# finite element stage with dolfinx-contact (two-body Nitsche contact), container build
docker build -f environments/Dockerfile.fe -t knee-fe:0.10 .
```

## Run order on the sample

1. Unzip the sample into `data/` so that
   `data/CAMS_Knee_Sample/K8L/gait/export_proc/K8L_CAMS_Knee_gait_sample.csv` exists.
2. Inspect the files and send the report back if anything is unclassified:
   ```bash
   python scripts/00_inspect_cams.py data/CAMS_Knee_Sample/K8L/*/export_proc/*.csv --out work/inspect.json
   ```
   Check: marker names, loaded plates, rates (2000 / 100 / ~100 / 25 Hz), EMG columns,
   and `interpretation` of the axial implant force sign (sets `implant.force_sign`).
3. Fill the `TODO` entries in `config/k8l_sample.toml` (marker names, model file, JRA joint,
   scaling measurements).
4. `python scripts/01_cams_to_opensim.py --config config/k8l_sample.toml`
5. `python scripts/02_run_opensim.py --config config/k8l_sample.toml` (knee-msk). Read
   `work/K8L_sample/opensim/qc.json`: marker errors (OpenSim guidance: RMS below 2 cm,
   maximum 2 to 4 cm) and pelvis residuals relative to peak GRF.
6. `python scripts/03_export_load_cases.py --config config/k8l_sample.toml`
7. `python scripts/04_compare_contact_force.py --config config/k8l_sample.toml`
8. `python scripts/10_fe_hertz_verification.py` (knee-fe) - Gate K1.
9. Fill `[[uq.params]]` and run `python scripts/30_ms_uncertainty.py --config config/k8l_sample.toml`.

Full dataset, sit-to-stand-to-sit (RQ1b): add `sit_stand_csv_file` (and `static_csv_file`) under
`[data]`, set `[seat]` (plate under the stool, seat height, load bodies), then run 01 and
`python scripts/02_run_opensim.py --config <cfg> --trial sit_stand --steps ik,id,so,jra`.
Check the seat-off and seat-on times printed by 01, and the pelvis residuals in `qc.json`:
a seat load on the wrong body or plate shows up there first.

Denver data: `python scripts/05_inspect_table.py <files>` first, then
`scripts/21_denver_kinematics_envelope.py` for the Living Kinematics envelopes.

## Conventions

- **CSLAB** (data): origin at the centre of FP3, Y along the walkway (FP1 to FP5), Z up.
  Left-implant subjects walked toward -Y. **OpenSim ground**: X forward, Y up, Z right;
  the walking direction is detected from a pelvis marker and checked against the documented one.
- **CSJWI_TIB** (implant loads): X medial to lateral, Y posterior to anterior, Z inferior to
  superior; left-handed for left knees, with anatomically signed values on both sides.
- **TIB** (interface files): x anterior, y proximal, z lateral, forces acting on the tibia.
  Left knees are mirrored into TIB; moments are negated under a mirror.
- Units in interface files: N, N m, mm.

## Two-way MS-FE coupling

`coupling/loop.py` iterates: compartment contact points -> OpenSim JRA (medial and lateral
forces) -> FE contact -> force-weighted compartment centres of pressure -> updated contact
points (under-relaxed) until they move less than `tol_mm`. This targets the
contact-point sensitivity reported for the Lerner et al. (2015) model. The MS and FE steps
are passed in as functions, so each can run in its own environment or job.

## Known issues and checks

- **Sample has no static trial.** Scaling uses the stillest window of the squat trial; the
  script warns if no quiet period exists. The full request includes Two Legged Stance.
- **Seat load in sit-to-stand trials.** Which plate carries the stool, whether the plate was
  zeroed with the stool on it, and the seat height are taken from the configuration, not
  from the data; confirm them with `00_inspect_cams.py` and the trial documentation.
  01 warns if the seat plate never unloads (stool weight probably in the signal). Applying
  the seat load to the pelvis alone is a modelling choice; thigh-seat contact can be
  represented by splitting it over pelvis and femurs (`[seat] bodies`), which changes hip
  moments but not the total external wrench. Test both in the uncertainty analysis.
- **Both feet on one plate.** Plate contacts are assigned to one body per interval. If both
  feet stand on the same plate in a sit-to-stand trial, the plate load cannot be split
  between feet from plate data alone; 01 then assigns it to the nearer foot. Check the
  `contacts` list in `conversion_meta.json`.
- **Contact threshold.** A body carrying less than `threshold_N` (20 N) is set to zero, so
  near seat-off and seat-on up to 20 N of the seat load is dropped.
- **CAMS-Knee header names.** The reader classifies columns by pattern because exact headers
  were not available when this was written. Run `00_inspect_cams.py` before anything else.
- **Description Table 4, K3R tibial Z axis.** The printed y-component (-0.0130) is not
  orthogonal to the printed X and Y axes; orthogonality implies about -0.0156. The printed
  value is kept; `T_jwi_to_ct(..., orthonormalize=True)` absorbs it. Check the PDF shipped
  with the data.
- **Moment transfer to CSLMB.** The description's Ex. 4 uses r_z = -72.11 mm; a direct
  rigid-body transfer (M_B = M_A + (A - B) x F, with the CSLMB origin 72.11 mm below the
  CSJWI origin) gives the opposite sign for that term. The pipeline does not use this
  transfer (implant loads are used at the CSJWI_TIB origin). Confirm the convention on the
  CAMS-Knee forum before transferring moments.
- **Licence.** Licensed CAMS-Knee data, subject models and CAD-derived files stay on Aarhus
  University machines and are not committed to version control (`.gitignore`).
