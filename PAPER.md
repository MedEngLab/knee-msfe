# Reproducing the Grand Challenge analysis

This repository contains the code, configurations and derived results of

> Subburaj K. Agreement with instrumented knee implants does not validate the medial-lateral load
> split: data checks, error budget and internal loads in the Grand Challenge data. (Journal of
> Biomechanics Open, submitted; release v1.1.0.)

Release v1.0.0 is the state of an earlier version submitted to the Journal of Biomechanics (Subburaj K.
Sources of error in OpenSim predictions of knee contact force: data checks, muscle redundancy and the
knee-extensor lever arm in four instrumented knees). v1.1.0 adds the force decomposition of all model
variants (Fig. 4 of the Journal of Biomechanics Open version) and the revised workflow figure; no
earlier script, configuration or result was changed.

The release will be archived on Zenodo at the proof stage (DOI then added to `CITATION.cff`). Derived results of the paper
(cross-subject reports, figure data, figures) are in `results/`; their SHA-256 checksums are in
`results/MANIFEST.sha256`.

## What is not included, and where to get it

| Item | Source | Place it at |
|---|---|---|
| Grand Challenge data (third to sixth competitions: synchronized motion data, strength data, JW OpenSim model, SC geometry data) | SimTK project `kneeloads` (https://simtk.org/projects/kneeloads); terms of the data providers apply | `<root>/Data/grand_challenge/<n>.DataforXCompetition-latest/` with the original zip names |
| Medial-lateral knee model of Lerner et al. (2015), `Med-LatKneeModel-latest.zip` | SimTK (the model's project page, cited in Lerner et al., J Biomech 48:644-650) | `models/Med-LatKneeModel-latest.zip` |

`<root>` is the folder that contains `Code/knee-msfe` (this repository). Configurations resolve
data paths relative to `config/`, so the expected layout is

    <root>/Code/knee-msfe/      this repository
    <root>/Data/grand_challenge/ downloaded Grand Challenge zips
    <root>/work/                 all outputs (created by the scripts)

## Environment

    conda env create -f environments/env-msk.yml
    conda activate knee-msk
    pip install -e .
    python -m pytest -q          # unit tests (no data needed)

The paper's runs used OpenSim 4.5 (macOS, arm64); the reference runs and main variants were
repeated with OpenSim 4.6 (Linux) and agreed within 0.01 BW in RMSE and bias.

## Run

    python scripts/06_build_lerner_gc_model.py         # model with Grand Challenge markers
    bash scripts/rerun_all_gc.sh                       # all subjects, variants and reports (about 20 h)
    bash scripts/run_emg_rule_gc.sh                    # implant-blind EMG-bound variants and reports
    python scripts/20_manuscript_figures.py            # Figs. 2-4 into <root>/work/figures
    python scripts/22_overview_figure.py               # Fig. 1 (v1.0.0, Journal of Biomechanics version)
    bash scripts/run_decomposition_variants.sh         # force decomposition of all model variants (needs OpenSim)
    python scripts/24_overview_figure_jbo.py           # Fig. 1 (Journal of Biomechanics Open version)
    python scripts/25_mechanics_figure.py              # Fig. 4 (Journal of Biomechanics Open version)

Threshold sensitivity of the EMG rule (delta 0.05 and 0.20):
`bash scripts/run_gc_subject.sh config/gc_<id>_emgknee_d05_f15.toml` and `_d20_f15.toml`.

## Where each result of the paper comes from (Journal of Biomechanics Open version, v1.1.0)

| Manuscript item | Report (in `<root>/work/`, copied to `results/`) | Script |
|---|---|---|
| Section 3.1, data checks: body mass, mediolateral force direction | `GC_BODY_MASS.md`, `opensim_inputs/conversion_summary.csv` per run | 16, 01 |
| Table 2, Fig. 2 (reference model) | `GC_SUMMARY.md`, `figures/fig2_contact_force*` | 13, 20 |
| Fig. 3 (error budget) | `GC_CALIBRATION_SENSITIVITY`, `GC_FILTER_SENSITIVITY`, `GC_MASS_SENSITIVITY`, `GC_STRENGTH_F15`, `GC_EMG_RULE_EFFECT_F15`, `GC_SUMMARY_L1`, RRA section of `GC_SUMMARY` | 15, 13, 10-11, 20 |
| Implant-blind EMG rule | `GC_SUMMARY_EMGKNEE_F15.md`, `opensim/emg_rule_selection_<task>.json` per run | 13, 02 |
| Section 3.3, Fig. 4 (internal loads of seven variants) | `GC_SUMMARY{,_F15,_EMGKNEE_F15,_EMG_F15,_L1,_L1_F15,_L1_EMGKNEE_F15}`, `GC_DECOMPOSITION` with the same suffixes, `figures/fig4_agreement_mechanics_values.csv` | 13, 18, 25 |
| Fig. 1 (workflow) | `figures/fig1_overview_jbo*` | 24 |
| Decisions and their reasons, in date order | `docs/analysis_log.md` | |

The Journal of Biomechanics version (v1.0.0) also used `GC_LEVER_ARM.md` (script 19, Fig. 4 of that
version), `GC_EMG_SO.md` and `GC_EMG_SO_chairrise.md` (script 17); these remain in `results/`.

## Data corrections applied

* SC: lab mediolateral ground reaction force reversed on all plates (`[data] grf_sign` in
  `config/gc_sc*.toml`, with the evidence in the comment and `grf_sign_source`).
* PS: body mass 82.7 kg from the force plates (`kneemsfe.gc.subjects`; documented 75.0 kg).
