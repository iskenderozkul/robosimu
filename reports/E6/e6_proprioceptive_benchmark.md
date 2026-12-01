# Experiment E6: PV-Governor Out-of-FOV Acquisition, Ablations, and Speed Benchmark

## E6a: Out-of-FOV Acquisition (Human-Scale Arm, enforce_fov=True, 10 seeds)
| Posture | Delay (ms) | Controller | FOV | T_FOV (s) | Settled | Ts (s) | OS (%) | e_f (mm) |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| hanging_natural | 60 | pvg | 10/10 | 0.41 | 10/10 | 1.73 | 0.01 | 0.52 |
| hanging_natural | 60 | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 761.15 |
| hanging_natural | 60 | pvg_no_gaze | 10/10 | 0.42 | 10/10 | 1.72 | 0.00 | 0.48 |
| hanging_natural | 60 | pvg_no_ec | 10/10 | 0.41 | 10/10 | 1.81 | 0.00 | 0.42 |
| hanging_natural | 60 | pvg_coarse3bit | 10/10 | 0.45 | 10/10 | 1.82 | 0.00 | 0.49 |
| reach_high | 60 | pvg | 10/10 | 1.55 | 10/10 | 2.90 | 0.07 | 0.54 |
| reach_high | 60 | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 682.02 |
| reach_high | 60 | pvg_no_gaze | 10/10 | 1.45 | 10/10 | 2.85 | 0.08 | 0.54 |
| reach_high | 60 | pvg_no_ec | 10/10 | 1.55 | 10/10 | 3.09 | 0.04 | 0.44 |
| reach_high | 60 | pvg_coarse3bit | 0/10 | — | 0/10 | 4.50 | 0.00 | 480.45 |
| side_guard | 60 | pvg | 10/10 | 0.32 | 10/10 | 1.48 | 0.04 | 0.41 |
| side_guard | 60 | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 340.22 |
| side_guard | 60 | pvg_no_gaze | 10/10 | 0.30 | 10/10 | 1.45 | 0.03 | 0.41 |
| side_guard | 60 | pvg_no_ec | 10/10 | 0.32 | 10/10 | 1.67 | 0.02 | 0.44 |
| side_guard | 60 | pvg_coarse3bit | 10/10 | 0.71 | 10/10 | 1.87 | 0.04 | 0.47 |
| shelf_pre_reach | 60 | pvg | 10/10 | 0.72 | 10/10 | 2.09 | 0.03 | 0.53 |
| shelf_pre_reach | 60 | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 381.00 |
| shelf_pre_reach | 60 | pvg_no_gaze | 10/10 | 0.66 | 10/10 | 2.05 | 0.03 | 0.47 |
| shelf_pre_reach | 60 | pvg_no_ec | 10/10 | 0.72 | 10/10 | 2.26 | 0.01 | 0.43 |
| shelf_pre_reach | 60 | pvg_coarse3bit | 0/10 | — | 0/10 | 4.50 | 0.00 | 456.12 |
| hanging_natural | 120 | pvg | 10/10 | 0.47 | 10/10 | 1.85 | 0.01 | 0.76 |
| hanging_natural | 120 | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 761.15 |
| hanging_natural | 120 | pvg_no_gaze | 10/10 | 0.47 | 10/10 | 1.85 | 0.01 | 0.73 |
| hanging_natural | 120 | pvg_no_ec | 10/10 | 0.47 | 10/10 | 2.14 | 0.00 | 0.49 |
| hanging_natural | 120 | pvg_coarse3bit | 10/10 | 0.51 | 10/10 | 1.85 | 0.10 | 0.71 |
| side_guard | 120 | pvg | 10/10 | 0.38 | 10/10 | 1.71 | 0.06 | 0.70 |
| side_guard | 120 | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 340.22 |
| side_guard | 120 | pvg_no_gaze | 10/10 | 0.36 | 10/10 | 1.67 | 0.06 | 0.80 |
| side_guard | 120 | pvg_no_ec | 10/10 | 0.38 | 10/10 | 2.07 | 0.03 | 0.50 |
| side_guard | 120 | pvg_coarse3bit | 10/10 | 0.77 | 10/10 | 2.15 | 0.07 | 0.75 |

## E6b: Six-Axis Arm Speed & Delay Robustness (24 reaches/delay)
| Delay (ms) | Controller | Settled | Max OS (%) | Mean Ts (s) | e_f (mm) |
|---:|---|---:|---:|---:|---:|
| 30 | pvg | 24/24 | 7.82 | 0.93 | 1.40 |
| 30 | pg | 24/24 | 3.44 | 1.26 | 0.62 |
| 30 | governor | 22/24 | 18.61 | 3.65 | 2.30 |
| 30 | pid30 | 22/24 | 34.26 | 4.04 | 2.78 |
| 30 | fixed_tuned | 24/24 | 4.59 | 1.62 | 1.11 |
| 60 | pvg | 24/24 | 7.36 | 0.79 | 1.24 |
| 60 | pg | 24/24 | 2.63 | 1.55 | 0.78 |
| 60 | governor | 24/24 | 9.88 | 1.08 | 1.28 |
| 60 | pid30 | 18/24 | 60.47 | 4.70 | 4.04 |
| 60 | fixed_tuned | 24/24 | 4.91 | 1.52 | 1.14 |
| 100 | pvg | 24/24 | 5.93 | 0.90 | 1.17 |
| 100 | pg | 24/24 | 1.58 | 1.95 | 1.12 |
| 100 | governor | 24/24 | 5.28 | 0.64 | 0.85 |
| 100 | pid30 | 3/24 | 134.82 | 4.99 | 34.89 |
| 100 | fixed_tuned | 24/24 | 5.24 | 1.40 | 1.19 |
| 150 | pvg | 24/24 | 5.83 | 1.02 | 1.18 |
| 150 | pg | 23/24 | 0.82 | 2.38 | 1.61 |
| 150 | governor | 24/24 | 3.72 | 0.99 | 0.69 |
| 150 | pid30 | 0/24 | 211.09 | 5.00 | 67.83 |
| 150 | fixed_tuned | 24/24 | 5.65 | 1.28 | 1.30 |
| 200 | pvg | 24/24 | 5.02 | 1.12 | 1.11 |
| 200 | pg | 22/24 | 0.46 | 2.78 | 2.21 |
| 200 | governor | 24/24 | 3.01 | 1.28 | 0.67 |
| 200 | pid30 | 0/24 | 266.43 | 5.00 | 82.97 |
| 200 | fixed_tuned | 24/24 | 6.04 | 1.11 | 1.40 |

## E6c: Human-Scale S1/S2 Direct Encoder-Free Comparison (10 seeds)
| Scenario | Controller | Settled | Ts (s) | OS (%) | e_f (mm) | p_perm vs PVG |
|---|---|---:|---:|---:|---:|---:|
| S1 | pvg | 10/10 | 1.65±0.02 | 0.00 | 0.47 | — |
| S1 | pg | 10/10 | 2.50±0.01 | 0.00 | 1.82 | 0.0001 |
| S1 | pvg_no_ec | 10/10 | 1.85±0.02 | 0.00 | 0.62 | 0.0001 |
| S2 | pvg | 10/10 | 1.90±0.03 | 0.01 | 0.81 | — |
| S2 | pg | 10/10 | 3.00±0.03 | 0.00 | 2.38 | 0.0001 |
| S2 | pvg_no_ec | 10/10 | 2.38±0.04 | 0.00 | 0.95 | 0.0001 |