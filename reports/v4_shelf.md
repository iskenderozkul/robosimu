# Hanging-to-shelf reach (human_arm.json, hanging_natural -> [0.45, 0, 1.10] m)

10 noise seeds (0-9), mean ± SD, eps = 4 mm, singularity-aware routing.

| Controller | delay (ms) | T_s (s) | Overshoot (%) | Final error (mm) | Peak torque (Nm) |
|---|---|---|---|---|---|
| hdap | 60 | 2.94 ± 0.22 | 0.24 ± 0.04 | 1.3 ± 0.8 | 30.7 ± 2.3 |
| hlsl | 60 | 2.64 ± 0.03 | 0.16 ± 0.04 | 1.5 ± 0.8 | 31.9 ± 0.5 |
| governor | 60 | 2.61 ± 0.01 | 0.04 ± 0.02 | 1.6 ± 0.4 | 30.4 ± 1.1 |
| hdap | 120 | 2.92 ± 0.00 | 0.05 ± 0.03 | 0.5 ± 0.2 | 24.7 ± 1.5 |
