# Experiment E6: PV-Governor Out-of-FOV Acquisition, Ablations, and Speed Benchmark

## E6a: Out-of-FOV Acquisition (Human-Scale Arm, enforce_fov=True, 10 seeds)
| Posture | Delay (ms) | Controller | FOV | T_FOV (s) | Settled | Ts (s) | OS (%) | e_f (mm) |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| hanging_natural | 60 | pvg | 10/10 | 0.61 | 10/10 | 1.83 | 0.03 | 0.49 |
| hanging_natural | 60 | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 761.15 |
| hanging_natural | 60 | pvg_no_gaze | 10/10 | 0.40 | 10/10 | 1.77 | 0.03 | 0.49 |
| hanging_natural | 60 | pvg_no_ec | 10/10 | 0.61 | 10/10 | 2.01 | 0.02 | 0.45 |
| hanging_natural | 60 | pvg_coarse3bit | 10/10 | 0.56 | 10/10 | 1.85 | 0.04 | 0.52 |
| reach_high | 60 | pvg | 10/10 | 1.21 | 10/10 | 2.10 | 0.12 | 0.49 |
| reach_high | 60 | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 682.02 |
| reach_high | 60 | pvg_no_gaze | 0/10 | — | 0/10 | 4.50 | 0.00 | 327.80 |
| reach_high | 60 | pvg_no_ec | 10/10 | 1.21 | 10/10 | 2.29 | 0.09 | 0.45 |
| reach_high | 60 | pvg_coarse3bit | 10/10 | 3.72 | 0/10 | 4.50 | 0.00 | 30.88 |
| side_guard | 60 | pvg | 10/10 | 0.32 | 10/10 | 1.24 | 0.08 | 0.47 |
| side_guard | 60 | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 340.22 |
| side_guard | 60 | pvg_no_gaze | 10/10 | 0.45 | 10/10 | 1.43 | 0.07 | 0.47 |
| side_guard | 60 | pvg_no_ec | 10/10 | 0.32 | 10/10 | 1.44 | 0.07 | 0.42 |
| side_guard | 60 | pvg_coarse3bit | 10/10 | 0.96 | 10/10 | 1.91 | 0.06 | 0.49 |
| shelf_pre_reach | 60 | pvg | 10/10 | 0.50 | 10/10 | 1.46 | 0.03 | 0.48 |
| shelf_pre_reach | 60 | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 381.00 |
| shelf_pre_reach | 60 | pvg_no_gaze | 0/10 | — | 0/10 | 4.50 | 0.00 | 326.82 |
| shelf_pre_reach | 60 | pvg_no_ec | 10/10 | 0.50 | 10/10 | 1.65 | 0.02 | 0.44 |
| shelf_pre_reach | 60 | pvg_coarse3bit | 10/10 | 2.02 | 10/10 | 3.27 | 0.01 | 0.50 |
| hanging_natural | 120 | pvg | 10/10 | 0.67 | 10/10 | 2.06 | 0.03 | 0.67 |
| hanging_natural | 120 | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 761.15 |
| hanging_natural | 120 | pvg_no_gaze | 10/10 | 0.46 | 10/10 | 1.91 | 0.04 | 0.68 |
| hanging_natural | 120 | pvg_no_ec | 10/10 | 0.67 | 10/10 | 2.51 | 0.02 | 0.54 |
| hanging_natural | 120 | pvg_coarse3bit | 10/10 | 0.62 | 10/10 | 2.08 | 0.04 | 0.74 |
| side_guard | 120 | pvg | 10/10 | 0.38 | 10/10 | 1.48 | 0.11 | 0.62 |
| side_guard | 120 | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 340.22 |
| side_guard | 120 | pvg_no_gaze | 10/10 | 0.51 | 10/10 | 1.66 | 0.08 | 0.62 |
| side_guard | 120 | pvg_no_ec | 10/10 | 0.38 | 10/10 | 1.82 | 0.08 | 0.47 |
| side_guard | 120 | pvg_coarse3bit | 10/10 | 1.02 | 10/10 | 2.21 | 0.07 | 0.70 |

## E6b: Six-Axis Arm Speed & Delay Robustness (24 reaches/delay)
| Delay (ms) | Controller | Settled | Max OS (%) | Mean Ts (s) | e_f (mm) |
|---:|---|---:|---:|---:|---:|
| 30 | pvg | 24/24 | 10.16 | 1.04 | 1.49 |
| 30 | pg | 24/24 | 3.44 | 1.26 | 0.62 |
| 30 | governor | 22/24 | 18.61 | 3.65 | 2.30 |
| 30 | pid30 | 22/24 | 34.26 | 4.04 | 2.78 |
| 30 | fixed_tuned | 24/24 | 4.59 | 1.62 | 1.11 |
| 60 | pvg | 24/24 | 9.61 | 1.04 | 1.43 |
| 60 | pg | 24/24 | 2.63 | 1.55 | 0.78 |
| 60 | governor | 24/24 | 9.88 | 1.08 | 1.28 |
| 60 | pid30 | 18/24 | 60.47 | 4.70 | 4.04 |
| 60 | fixed_tuned | 24/24 | 4.91 | 1.52 | 1.14 |
| 100 | pvg | 24/24 | 9.02 | 0.97 | 1.40 |
| 100 | pg | 24/24 | 1.58 | 1.95 | 1.12 |
| 100 | governor | 24/24 | 5.28 | 0.64 | 0.85 |
| 100 | pid30 | 3/24 | 134.82 | 4.99 | 34.89 |
| 100 | fixed_tuned | 24/24 | 5.24 | 1.40 | 1.19 |
| 150 | pvg | 24/24 | 8.34 | 0.91 | 1.32 |
| 150 | pg | 23/24 | 0.82 | 2.38 | 1.61 |
| 150 | governor | 24/24 | 3.72 | 0.99 | 0.69 |
| 150 | pid30 | 0/24 | 211.09 | 5.00 | 67.83 |
| 150 | fixed_tuned | 24/24 | 5.65 | 1.28 | 1.30 |
| 200 | pvg | 24/24 | 7.77 | 0.98 | 1.26 |
| 200 | pg | 22/24 | 0.46 | 2.78 | 2.21 |
| 200 | governor | 24/24 | 3.01 | 1.28 | 0.67 |
| 200 | pid30 | 0/24 | 266.43 | 5.00 | 82.97 |
| 200 | fixed_tuned | 24/24 | 6.04 | 1.11 | 1.40 |

## E6c: Human-Scale S1/S2 Direct Encoder-Free Comparison (10 seeds)
| Scenario | Controller | Settled | Ts (s) | OS (%) | e_f (mm) | p_perm vs PVG |
|---|---|---:|---:|---:|---:|---:|
| S1 | pvg | 10/10 | 1.30±0.01 | 0.04 | 0.53 | — |
| S1 | pg | 10/10 | 2.50±0.01 | 0.00 | 1.82 | 0.0001 |
| S1 | pvg_no_ec | 10/10 | 1.48±0.01 | 0.02 | 0.50 | 0.0001 |
| S2 | pvg | 10/10 | 1.49±0.01 | 0.05 | 0.71 | — |
| S2 | pg | 10/10 | 3.00±0.03 | 0.00 | 2.38 | 0.0001 |
| S2 | pvg_no_ec | 10/10 | 1.92±0.01 | 0.01 | 0.61 | 0.0001 |

## E6d: Multi-Region 3D Workspace Sector Benchmark (hanging_natural, 60 ms, 10 seeds)
| Region | Controller | FOV | T_FOV (s) | Settled | Ts (s) | OS (%) | e_f (mm) |
|---|---|---:|---:|---:|---:|---:|---:|
| desk_front | pvg | 10/10 | 0.75 | 10/10 | 1.88 | 0.03 | 0.50 |
| desk_front | pvg_no_gaze | 10/10 | 0.49 | 10/10 | 1.78 | 0.03 | 0.50 |
| desk_front | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 761.15 |
| shelf_high | pvg | 10/10 | 1.45 | 10/10 | 2.46 | 0.06 | 0.49 |
| shelf_high | pvg_no_gaze | 10/10 | 3.10 | 10/10 | 4.04 | 0.00 | 1.56 |
| shelf_high | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 1094.86 |
| overhead_left | pvg | 10/10 | 1.07 | 10/10 | 2.06 | 0.09 | 0.64 |
| overhead_left | pvg_no_gaze | 0/10 | — | 0/10 | 4.50 | 0.00 | 636.41 |
| overhead_left | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 1209.49 |
| low_pick | pvg | 10/10 | 0.25 | 10/10 | 1.62 | 0.53 | 0.63 |
| low_pick | pvg_no_gaze | 10/10 | 0.18 | 10/10 | 1.51 | 0.27 | 0.63 |
| low_pick | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 466.88 |
| close_head | pvg | 10/10 | 2.05 | 10/10 | 3.01 | 0.15 | 0.11 |
| close_head | pvg_no_gaze | 0/10 | — | 0/10 | 4.50 | 0.00 | 567.49 |
| close_head | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 975.36 |

## E6e: Human Urgency / Speed-Accuracy Tradeoff (side_guard -> [0.38, -0.12, 0.88], 10 seeds)
| Urgency | Tol (mm) | Delay (ms) | Settled | T_tol (s) | v_peak (m/s) | OS (%) | e_f (mm) |
|---|---:|---:|---:|---:|---:|---:|---:|
| reflex | 20.0 | 40 | 10/10 | 0.81 | 1.75 | 17.72 | 2.80 |
| fast | 8.0 | 60 | 10/10 | 0.62 | 1.70 | 0.19 | 0.51 |
| normal | 5.0 | 60 | 10/10 | 1.20 | 1.02 | 0.04 | 0.54 |
| careful | 4.0 | 60 | 10/10 | 1.77 | 0.66 | 0.03 | 0.52 |
| precision | 2.5 | 50 | 10/10 | 2.90 | 0.42 | 0.03 | 0.28 |