# Experiment E6: PV-Governor Out-of-FOV Acquisition, Ablations, and Speed Benchmark

## E6a: Out-of-FOV Acquisition (Human-Scale Arm, enforce_fov=True, 10 seeds)
| Posture | Delay (ms) | Controller | FOV | T_FOV (s) | Settled | Ts (s) | OS (%) | e_f (mm) |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| hanging_natural | 60 | pvg | 10/10 | 0.61 | 10/10 | 1.94 | 0.03 | 0.49 |
| hanging_natural | 60 | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 761.15 |
| hanging_natural | 60 | pvg_no_gaze | 10/10 | 0.40 | 10/10 | 1.87 | 0.03 | 0.48 |
| hanging_natural | 60 | pvg_no_ec | 10/10 | 0.61 | 10/10 | 2.09 | 0.02 | 0.45 |
| hanging_natural | 60 | pvg_coarse3bit | 10/10 | 0.58 | 10/10 | 1.97 | 0.04 | 0.51 |
| reach_high | 60 | pvg | 10/10 | 1.24 | 10/10 | 2.31 | 0.18 | 0.49 |
| reach_high | 60 | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 682.02 |
| reach_high | 60 | pvg_no_gaze | 0/10 | — | 0/10 | 4.50 | 0.00 | 302.31 |
| reach_high | 60 | pvg_no_ec | 10/10 | 1.24 | 10/10 | 2.40 | 0.09 | 0.45 |
| reach_high | 60 | pvg_coarse3bit | 10/10 | 3.68 | 0/10 | 4.50 | 0.00 | 28.08 |
| side_guard | 60 | pvg | 10/10 | 0.32 | 10/10 | 1.23 | 0.08 | 0.46 |
| side_guard | 60 | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 340.22 |
| side_guard | 60 | pvg_no_gaze | 10/10 | 0.46 | 10/10 | 1.43 | 0.07 | 0.47 |
| side_guard | 60 | pvg_no_ec | 10/10 | 0.32 | 10/10 | 1.46 | 0.06 | 0.42 |
| side_guard | 60 | pvg_coarse3bit | 10/10 | 1.10 | 10/10 | 2.03 | 0.06 | 0.48 |
| shelf_pre_reach | 60 | pvg | 10/10 | 0.51 | 10/10 | 1.50 | 0.03 | 0.48 |
| shelf_pre_reach | 60 | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 381.00 |
| shelf_pre_reach | 60 | pvg_no_gaze | 0/10 | — | 0/10 | 4.50 | 0.00 | 290.37 |
| shelf_pre_reach | 60 | pvg_no_ec | 10/10 | 0.51 | 10/10 | 1.68 | 0.02 | 0.43 |
| shelf_pre_reach | 60 | pvg_coarse3bit | 10/10 | 1.96 | 10/10 | 3.26 | 0.01 | 0.50 |
| hanging_natural | 120 | pvg | 10/10 | 0.67 | 10/10 | 2.16 | 0.03 | 0.67 |
| hanging_natural | 120 | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 761.15 |
| hanging_natural | 120 | pvg_no_gaze | 10/10 | 0.46 | 10/10 | 2.05 | 0.04 | 0.68 |
| hanging_natural | 120 | pvg_no_ec | 10/10 | 0.67 | 10/10 | 2.55 | 0.01 | 0.54 |
| hanging_natural | 120 | pvg_coarse3bit | 10/10 | 0.64 | 10/10 | 2.18 | 0.04 | 0.71 |
| side_guard | 120 | pvg | 10/10 | 0.38 | 10/10 | 1.48 | 0.11 | 0.62 |
| side_guard | 120 | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 340.22 |
| side_guard | 120 | pvg_no_gaze | 10/10 | 0.52 | 10/10 | 1.67 | 0.08 | 0.63 |
| side_guard | 120 | pvg_no_ec | 10/10 | 0.38 | 10/10 | 1.87 | 0.08 | 0.48 |
| side_guard | 120 | pvg_coarse3bit | 10/10 | 1.15 | 10/10 | 2.32 | 0.07 | 0.69 |

## E6b: Six-Axis Arm Speed & Delay Robustness (24 reaches/delay)
| Delay (ms) | Controller | Settled | Max OS (%) | Mean Ts (s) | e_f (mm) |
|---:|---|---:|---:|---:|---:|
| 30 | pvg | 24/24 | 10.15 | 1.04 | 1.49 |
| 30 | pg | 24/24 | 3.44 | 1.26 | 0.62 |
| 30 | governor | 22/24 | 18.61 | 3.65 | 2.30 |
| 30 | pid30 | 22/24 | 34.26 | 4.04 | 2.78 |
| 30 | fixed_tuned | 24/24 | 4.59 | 1.62 | 1.11 |
| 60 | pvg | 24/24 | 9.59 | 1.02 | 1.44 |
| 60 | pg | 24/24 | 2.63 | 1.55 | 0.78 |
| 60 | governor | 24/24 | 9.88 | 1.08 | 1.28 |
| 60 | pid30 | 18/24 | 60.47 | 4.70 | 4.04 |
| 60 | fixed_tuned | 24/24 | 4.91 | 1.52 | 1.14 |
| 100 | pvg | 24/24 | 8.99 | 0.95 | 1.40 |
| 100 | pg | 24/24 | 1.58 | 1.95 | 1.12 |
| 100 | governor | 24/24 | 5.28 | 0.64 | 0.85 |
| 100 | pid30 | 3/24 | 134.82 | 4.99 | 34.89 |
| 100 | fixed_tuned | 24/24 | 5.24 | 1.40 | 1.19 |
| 150 | pvg | 24/24 | 8.31 | 0.86 | 1.32 |
| 150 | pg | 23/24 | 0.82 | 2.38 | 1.61 |
| 150 | governor | 24/24 | 3.72 | 0.99 | 0.69 |
| 150 | pid30 | 0/24 | 211.09 | 5.00 | 67.83 |
| 150 | fixed_tuned | 24/24 | 5.65 | 1.28 | 1.30 |
| 200 | pvg | 24/24 | 7.72 | 0.94 | 1.26 |
| 200 | pg | 22/24 | 0.46 | 2.78 | 2.21 |
| 200 | governor | 24/24 | 3.01 | 1.28 | 0.67 |
| 200 | pid30 | 0/24 | 266.43 | 5.00 | 82.97 |
| 200 | fixed_tuned | 24/24 | 6.04 | 1.11 | 1.40 |

## E6c: Human-Scale S1/S2 Direct Encoder-Free Comparison (10 seeds)
| Scenario | Controller | Settled | Ts (s) | OS (%) | e_f (mm) | p_perm vs PVG |
|---|---|---:|---:|---:|---:|---:|
| S1 | pvg | 10/10 | 1.38±0.01 | 0.03 | 0.53 | — |
| S1 | pg | 10/10 | 2.50±0.01 | 0.00 | 1.82 | 0.0001 |
| S1 | pvg_no_ec | 10/10 | 1.51±0.01 | 0.01 | 0.50 | 0.0001 |
| S2 | pvg | 10/10 | 1.57±0.03 | 0.04 | 0.72 | — |
| S2 | pg | 10/10 | 3.00±0.03 | 0.00 | 2.38 | 0.0001 |
| S2 | pvg_no_ec | 10/10 | 1.92±0.01 | 0.01 | 0.62 | 0.0001 |

## E6d: Multi-Region 3D Workspace Sector Benchmark (hanging_natural, 60 ms, 10 seeds)
| Region | Controller | FOV | T_FOV (s) | Settled | Ts (s) | OS (%) | e_f (mm) |
|---|---|---:|---:|---:|---:|---:|---:|
| desk_front | pvg | 10/10 | 0.76 | 10/10 | 2.05 | 0.03 | 0.49 |
| desk_front | pvg_no_gaze | 10/10 | 0.49 | 10/10 | 1.94 | 0.03 | 0.50 |
| desk_front | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 761.15 |
| shelf_high | pvg | 10/10 | 1.59 | 10/10 | 2.82 | 0.07 | 0.49 |
| shelf_high | pvg_no_gaze | 10/10 | 2.83 | 10/10 | 4.07 | 0.02 | 0.71 |
| shelf_high | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 1094.86 |
| overhead_left | pvg | 10/10 | 1.12 | 10/10 | 2.22 | 0.09 | 0.65 |
| overhead_left | pvg_no_gaze | 0/10 | — | 0/10 | 4.50 | 0.00 | 589.66 |
| overhead_left | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 1209.49 |
| low_pick | pvg | 10/10 | 0.25 | 10/10 | 1.64 | 1.18 | 0.64 |
| low_pick | pvg_no_gaze | 10/10 | 0.18 | 10/10 | 1.56 | 0.23 | 0.63 |
| low_pick | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 466.88 |
| close_head | pvg | 10/10 | 2.06 | 10/10 | 3.00 | 0.20 | 0.11 |
| close_head | pvg_no_gaze | 2/10 | 4.37 | 0/10 | 4.50 | 0.00 | 531.65 |
| close_head | pg | 0/10 | — | 0/10 | 4.50 | 0.00 | 975.36 |

## E6e: Human Urgency / Speed-Accuracy Tradeoff (side_guard -> [0.38, -0.12, 0.88], 10 seeds)
| Urgency | Tol (mm) | Delay (ms) | Settled | T_tol (s) | v_peak (m/s) | OS (%) | e_f (mm) |
|---|---:|---:|---:|---:|---:|---:|---:|
| reflex | 20.0 | 40 | 10/10 | 0.81 | 1.76 | 19.04 | 2.61 |
| fast | 8.0 | 60 | 10/10 | 0.96 | 1.71 | 0.83 | 0.50 |
| normal | 5.0 | 60 | 10/10 | 1.21 | 1.03 | 0.04 | 0.54 |
| careful | 4.0 | 60 | 10/10 | 1.77 | 0.66 | 0.03 | 0.52 |
| precision | 2.5 | 50 | 10/10 | 2.90 | 0.42 | 0.03 | 0.27 |