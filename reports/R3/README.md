# Literature reference models (manuscript v4 R4, Tables 8, 10, 11)

Produced by `python scripts/run_literature_models.py --seeds 10` (code: `robosimu/literature.py`).

| File | Content | Manuscript |
|---|---|---|
| `literature_models.json` | MJF (Hoff-Arbib minimum-jerk feedback + efference-copy predictor) and SIMC P in S1-S5 | Table 8 (MJF/SIMC rows) |
| `robustness_S1.json` | S1 with slow servo (wn = 5 rad/s) and delay estimate x0.5 / x2 for HDA, governor, MJF, SIMC | Table 10 |
| `shelf_smoothness.json` | Hanging-to-shelf reach: settling, overshoot, final error, LDLJ, peak-speed fraction | Table 11 |

Main reading: given the same information, the minimum-jerk controller with an efference-copy
forward model was smoother and more robust than HDA. Together with the oracle dependencies of the
HDA benchmark (true delay, metric gap, analytic Jacobian, servo with joint angles), this is why the
project moved on to the oracle-free perceptual governor (`robosimu/perceptual_governor.py`,
reports `v5_summary.md`, `v6_margin_theory.md`, `v8_framerate.md`).
