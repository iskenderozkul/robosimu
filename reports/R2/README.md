# Reports regenerated for manuscript v4 R2 (30 Nov 2026)

| File | Command | Manuscript |
|---|---|---|
| `academic_benchmark.*` | `python -m robosimu.cli benchmark models/human_arm.json --out reports/R2 --seeds 10` (7 controllers incl. Smith predictor + 3 ablations, 38 rows) | Table 8 (MJF/SIMC rows: `../R3/`) |
| `stereo_singularity.*` | `python -m robosimu.cli stereo-study models/six_axis_arm.json --out reports/R2 --seeds 10 --no-figures` | Tables 5–6, Fig. 2 |
| `retune_p.json` | `python scripts/retune_p_baseline.py` | Table 9 (P*) |
| (stdout) | `python scripts/nonoscillation_bound.py` | Table 3 |
| `../v4_shelf.md` | `python scripts/run_v4_shelf.py` | Table 7 |

Notes
- `reports/academic_benchmark.*` and `reports/stereo_singularity.*` at the top level are now copies of these files (the earlier 6-controller / 3-seed versions were replaced).
- The older `reports/stereo_singularity.md` used 3 seeds; the "median MT" column is a median over the few settled seeds and should not be quoted. Use the settled counts and mean ± SD of this 10-seed run.
- `w_min` in the human-arm benchmark equals w(q0) of the `retracted_compact` start posture (0.0326) for almost every row and is not informative as a controller comparison.
