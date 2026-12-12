# ALP-ttbar Toy MC v4.0 — Pre-Registration

**Two-Stage Discriminator at a 3% Loss Budget in a Simplified Run 3 LHCb VELO Upgrade I Material Geometry**

- DOI: [10.5281/zenodo.25037192](https://doi.org/10.5281/zenodo.25037192)
- Predecessor: v3.7 post-registration, [10.5281/zenodo.24999100](https://doi.org/10.5281/zenodo.24999100)
- Date: 2026-12-10
- Author: W. S. Paik (Independent Researcher, Auckland, New Zealand)

A toy Monte Carlo study (displaced ALP → e⁺e⁻ in tt̄), not a detector simulation.

## Why v4.0

v3.7 (verdict SUPPORTED) showed that in the CMS-like toy geometry the 3% stage-1 loss budget (ε* = 0.97) survives a stage-1 threshold set on an independent calibration seed: mean cost +0.0035%, mean retention 96.999%, f_fit = 0.110 (arm M, x = 0). In that geometry only about 4% of a flat signal overlaps a material band. In the LHCb VELO the material is packed far more closely (modules every 12.5 mm along the line of flight, the RF foil a few mm from the beam), and about 12% of a flat signal overlaps it. v4.0 asks whether the 3% operating point carries over.

**Only the material geometry changes; the response rules do not.** The band list along the toy's fixed-η line of flight (η = 2.0, unchanged) is replaced by the RF foil and the twelve VELO Upgrade I modules that the line crosses (13 bands, z = 10–180 mm; positions from LHCb-PUB-2019-008, thicknesses from the LHCb Upgrade I and module-construction papers). Generator, kinematics, resolutions, 3.8 T field, material scale f = 0.25, tag formula, overlay, scans, stage-1 rule and held-out calibration are the published v3.7 code, imported unchanged. `velo_geom_v40.py` replaces the band attributes at run time; no frozen or published file is edited.

**What "only the geometry changes" means.** The response formulas and parameters are fixed (pixel-quality z resolution 1.0 mm, strip quality 3.0 mm, 0.05 mm floor, kinematic term, angular and momentum resolution, 3.8 T, Δχ²_3D construction). But three frozen rules read the material list: a vertex gets pixel-quality resolution only within 50 mm of a generator band; Δχ²_L is the distance to the nearest generator band; the base selection and signal prior use the fiducial z range. So the **applied** resolution, the fit term and the selection range change with the layout: in R only 37% of the 200–2500 mm range is within 50 mm of one of the 9 generator disks, in V the whole 10–180 mm range is. v4.0 compares **two material layouts and selection ranges under the same toy response rules**, not two layouts with identical effective resolution.

**Worker processes.** The pool uses the `spawn` start method on every platform (the macOS default), so workers never inherit module state. Every task applies its geometry inside the worker, verifies the worker's module state exactly before and after the seed, and tags the result with the geometry; a mismatch writes `v40_geometry_failure.json` and stops the run (exit code 2). G0 and G1 check these worker-side states.

**Change of plan (disclosed):** the v3.7 pre-registration planned a 3D material model with lost signal per component; v4.0 keeps the 1D line-of-flight representation so that geometry is the only change, and reports the in-band share for all bands together.

| VELO band | z (mm) | X/X0 | Half-width |
|---|---|---|---|
| RF foil (250 µm Al, crossed at r = 3.5–5.0 mm, path t·cosh η) | 15.41 | 1.057% generated | 2.72 mm |
| 12 modules (200 µm sensor + 200 µm ASIC + 500 µm Si substrate = 0.961%, × 0.5 for azimuth) | 25, 37.5, …, 162.5 | 0.480% each | 0.65 mm |

## Design

- **Geometries:** R = published reference (9 generator disks, 17 tag bands, z = 200–2500 mm); V = VELO.
- **Seeds:** evaluation i = 250–299, calibration j = i + 50 = 300–349 (new); the same seeds for R and V.
- **Budgets:** ε* ∈ {0.98, 0.97, 0.965}, each with the in-sample and the held-out stage-1 threshold. Only t1 is fixed on the calibration seed; stage 2 and the full-tag reference are optimised on the evaluation seed.
- Arms T, M, M0; overlay x ∈ {0, 25, 50, 100, 200, 400}; v3.4 grid.

## No pilot

Seeds 250–349 have not been run, and no VELO-geometry quantity has been computed on any seed except in the smoke test on unregistered seeds 0 and 1 (PASS/FAIL only). Predictions rest on the published v3.7 results and on `analytic_expectations_v40.py` (band lists and generator distributions only, no toy sample).

## Gates and predictions

ρ = UL_2s/UL_full; superscript ho = held-out threshold; subscripts R, V = geometry. Arm M, x = 0, means over seeds 250–299 unless stated.

| ID | Tier | Criterion |
|---|---|---|
| G0 | Gate | Reference geometry set through `apply(REFERENCE)` in the parent and in every worker equals the recorded module state exactly, and on seeds 150–199 (calibration 200–249) the published v3.7 rows are reproduced (0.98/0.97/0.965 in-sample, 0.97/0.965 held-out): relative 1e-9; thresholds t_full, t_pos, t1, t2s, t1^ho, t2s^ho exactly equal; NaN, missing or finite/non-finite mismatches fail. On failure the run stops (exit code 2, `v40_g0_failure.json`) before any seed 250–349 is run |
| G1 | Gate | Per geometry: every per-seed result comes from a worker whose module state equalled the intended geometry exactly (before and after the seed); in-sample ε1 ≥ ε*; f_fit non-increasing; window-tracking scan equals the published scan; 0 ≤ ℓ ≤ 1 and UL_2s ≤ UL_full/(1 − ℓ) for both thresholds; held-out thresholds from the calibration seed; finite values; seeds disjoint from each other and from 50–249 |
| G2 | Gate | ≤ 5% of seeds with the two-stage optimum at λ = 100 and B > 0, for every geometry, arm, x, ε* and threshold mode |
| C1 | Core | ρ^ho_V(0.97) < 1.01 |
| C2 | Core | ε1^ho_V(0.97) ≥ 0.965 |
| C3 | Core | f_fit^ho_V(0.97) > f_fit^ho_R(0.97) (same seeds) |
| C4 | Core | ρ^ho_V(0.98) < 1.005 |
| S1 | Secondary | ρ^ho_R(0.97) < 1.01 (reference replicates v3.7) |
| S2 | Secondary | f_fit^ho_R(0.97) < 0.30 |
| S3 | Secondary | pooled in-band share of lost signal, V, held-out, ε* = 0.97, > 0.5 |
| S4 | Secondary | ρ_V(0.965) > ρ_V(0.97), in-sample |
| S5 | Secondary | \|mean (UL_2s^ho − UL_2s)/UL_full\|_V < 0.002 at ε* = 0.97 |
| S6 | Secondary | mean (UL_pos/UL_full)_V > mean (UL_pos/UL_full)_R |
| D1 | Diagnostic | ρ^ho_V(0.97, x = 400) < 1.01 |
| D2 | Diagnostic | max over ε* of \|ε1^ho_V − ε*\| < 0.005 |

A value equal to a margin counts as REFUTED, except C2 (≥). Overall verdict, in order:

- NOT EVALUATED if G0 or G1 fails.
- INDETERMINATE if G2 fails, or if any of C1–C4 is not evaluable.
- SUPPORTED if C1–C4 are all confirmed.
- NOT SUPPORTED if C1 and C4 are both refuted.
- PARTIAL otherwise.

## Pre-freeze checks

- **Review fix (disclosed):** the first build applied the geometry in the parent only; a review reproduced that under `spawn` the workers then read the reference geometry while the parent held VELO. The runner now applies and verifies the geometry inside every worker; smoke test and G0 were rerun. The first closure log is kept as `closure_run_fork_superseded.log` / `v40_prefreeze_closure_fork_superseded.json`. No registered seed was run in either build.
- **G0 (closure mode, spawn workers):** geometry identity True; 900 rows, 0 mismatches. Only published v3.7 quantities computed; seeds 250–349 not touched.
- **Smoke test (unregistered seeds 0 and 1):** PASS. Checks worker-side geometry under `spawn`, then runs seed 0 for both geometries through the registered worker path. Only PASS/FAIL printed; no value written, read or used.
- **Logic and geometry tests:** 96/96 passed.

## Files

| File | Content |
|---|---|
| `ALP-ttbar_Toy-MC_v4.0_Pre-Registration_..._2026-12-10.pdf` | Pre-registration document |
| `run_v40_prereg.py` | Registered runner (`--closure`, `--smoke`, full run) |
| `velo_geom_v40.py` | Simplified VELO geometry and the run-time band replacement |
| `analytic_expectations_v40.py`, `.json`, `_output.txt` | Analytic expectation (no toy sample) |
| `logic_tests_v40.py`, `logic_tests_v40_output.txt` | Decision-logic and geometry tests |
| `v40_prefreeze_closure.json`, `closure_run.log`, `smoke_run.log` | Pre-freeze G0 run and smoke test (corrected runner) |
| `closure_run_fork_superseded.log`, `v40_prefreeze_closure_fork_superseded.json` | First-build G0 run (superseded, kept for disclosure) |
| `generate_v40_prereg.py` | PDF generator |
| `run_v37_prereg.py`, `v37_prereg_per_seed.csv` | Published v3.7 runner and results (unchanged, MD5-verified) |
| `run_v36_prereg.py`, `v36_prereg_per_seed.csv`, `run_v35_prereg.py`, `v35_prereg_per_seed.csv`, `run_v34_prereg.py`, `run_v33_prereg.py`, `fitterm_v33.py`, `run_v32_prereg.py`, `pileup_v32.py`, `v34_prereg_per_seed.csv`, `v32_prereg_per_seed.csv` | Unchanged earlier modules and reference data |
| `frozen/` | `endcap_sim.py`, `mtag_v24.py`, `mtag_v22.py` (unchanged since v3.0) |

## Reproduce

```
pip install numpy scipy matplotlib reportlab
python run_v40_prereg.py --closure   # gate G0 only
python run_v40_prereg.py             # registered run (after publication)
```

## MD5

```
ce0ad3efd67139daa8af785354ce93dd  run_v40_prereg.py
7648416a837f1e8488e5878c30840160  velo_geom_v40.py
14e4c89c0f2462ee1c916f0f1a5d2f15  run_v37_prereg.py
8ea9aca085146275d1033adb7ab83bb9  v37_prereg_per_seed.csv
895a95d97171ca22901b1b0e47508a7b  run_v36_prereg.py
1091143a097c1998b06cc7f01820cebb  v36_prereg_per_seed.csv
a748663ac862f0180b2de29888a7e784  run_v35_prereg.py
6159dffd3e3e4651a17d98203c2bbb6f  v35_prereg_per_seed.csv
7daa81b2723a1c13df68ee69b428c2d0  frozen/endcap_sim.py
39451a2189d71ec4a9d5990eacb54c6e  frozen/mtag_v24.py
a687701efe4476a999e27b32341c8c39  frozen/mtag_v22.py
51e2c30b8e1def3406c2d1864024d42a  run_v34_prereg.py
67444f7365bf1d6f2375a4cae515c9a1  run_v33_prereg.py
c80d86b3a01469ac8c8edd3104b2f4f2  fitterm_v33.py
c6b7c539ffcaa6fa348953913330dfe4  run_v32_prereg.py
86c676c5600ce758d711be87b880bb4a  pileup_v32.py
bde41591685eeb83ae2201b8327fd635  v34_prereg_per_seed.csv
79950becaef018b35be41a5cea174c26  v32_prereg_per_seed.csv
```

PDF SHA-256: `fb839fc5c8e4e31202e334c0cd3ca19332f6ab3ccc6c794fca44e0669b374f57`

## License

Text and figures: CC BY 4.0. Code: MIT.
