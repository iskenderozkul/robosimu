# Experiment E6f: Unreachable-Boundary Projected DLS & Stagnation Arrest Ablation

| Target | Controller | FOV | Boundary arrest | $e_f$ (mm) | Tail $\max|\dot q|$ (rad s$^{-1}$) | Tail drift (mm) |
|---|---|---:|---:|---:|---:|---:|
| `far_anterior` | `pvg` | 10/10 | 10/10 | 399.04 ± 3.20 | 0.0001 | 0.00 |
| `far_anterior` | `pvg_proj_only` | 10/10 | 0/10 | 395.11 ± 3.21 | 1.9565 | 12.69 |
| `far_anterior` | `pvg_unproj` | 10/10 | 0/10 | 526.19 ± 25.11 | 1.2347 | 82.20 |
| `far_anterior` | `pg` | 0/10 | 0/10 (no FOV) | 1413.34 ± 0.00 | 0.0000 | 0.00 |
| `far_overhead` | `pvg` | 9/10 | 9/10 | 348.68 ± 32.81 | 0.0026 | 0.04 |
| `far_overhead` | `pvg_proj_only` | 10/10 | 0/10 | 328.46 ± 1.87 | 1.7925 | 9.91 |
| `far_overhead` | `pvg_unproj` | 10/10 | 0/10 | 354.16 ± 0.11 | 0.5199 | 7.39 |
| `far_overhead` | `pg` | 0/10 | 0/10 (no FOV) | 1546.78 ± 0.00 | 0.0000 | 0.00 |
| `far_contralateral` | `pvg` | 10/10 | 10/10 | 343.25 ± 1.43 | 0.0003 | 0.00 |
| `far_contralateral` | `pvg_proj_only` | 10/10 | 0/10 | 339.36 ± 2.18 | 1.7881 | 25.13 |
| `far_contralateral` | `pvg_unproj` | 10/10 | 0/10 | 438.96 ± 14.78 | 1.9454 | 93.59 |
| `far_contralateral` | `pg` | 0/10 | 0/10 (no FOV) | 1263.10 ± 0.00 | 0.0000 | 0.00 |
