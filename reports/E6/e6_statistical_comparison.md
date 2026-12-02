# Experiment E6: Non-Parametric Statistical Comparison & Pareto Dominance

Generated from `reports/E6/e6_proprioceptive_benchmark.json` (`n_perm = 20,000` or exact $2^N$, `n_boot = 10,000`, `seed = 42`).

## E6a ($N = 60$, $k = 5$)
- **Friedman omnibus:** $\chi^2_F = 153.73$ ($\mathrm{df}=4$, $p = 3.23e-32$, Kendall's $W = 0.641$)
- **PV-Governor settled:** `60/60` (95% Wilson CI: `[94.0%, 100.0%]`)

| Comparator | Rank (PVG / Comp.) | Comp. settled [95% CI] | HL $\hat{\Delta} T_s$ (s) [95% CI] | Cliff's $\delta$ | $p_{\mathrm{Holm}}$ |
|---|---:|---:|---:|---:|---:|
| `pg` | 1.40 / 4.75 | 0/60 [0.0, 6.0] | +2.820 [+2.725, +2.860] | +1.000 | 0.0002 |
| `pvg_no_gaze` | 1.40 / 2.44 | 40/60 [54.1, 77.3] | +1.145 [+0.160, +1.325] | +0.297 | 0.0002 |
| `pvg_no_ec` | 1.40 / 2.98 | 60/60 [94.0, 100.0] | +0.250 [+0.200, +0.290] | +0.320 | 0.0002 |
| `pvg_coarse3bit` | 1.40 / 3.43 | 50/60 [72.0, 90.7] | +0.920 [+0.615, +1.205] | +0.679 | 0.0002 |

## E6b ($N = 120$, $k = 5$)
- **Friedman omnibus:** $\chi^2_F = 276.85$ ($\mathrm{df}=4$, $p = 1.06e-58$, Kendall's $W = 0.577$)
- **PV-Governor settled:** `120/120` (95% Wilson CI: `[96.9%, 100.0%]`)

| Comparator | Rank (PVG / Comp.) | Comp. settled [95% CI] | HL $\hat{\Delta} T_s$ (s) [95% CI] | Cliff's $\delta$ | $p_{\mathrm{Holm}}$ |
|---|---:|---:|---:|---:|---:|
| `pg` | 1.65 / 3.30 | 117/120 [92.9, 99.1] | +1.010 [+0.815, +1.230] | +0.641 | 0.0002 |
| `governor` | 1.65 / 2.35 | 118/120 [94.1, 99.5] | +0.160 [+0.060, +0.305] | +0.242 | 0.0002 |
| `pid30` | 1.65 / 4.85 | 43/120 [27.8, 44.7] | +4.045 [+3.950, +4.125] | +0.983 | 0.0002 |
| `fixed_tuned` | 1.65 / 2.85 | 120/120 [96.9, 100.0] | +0.550 [+0.465, +0.625] | +0.744 | 0.0002 |

## E6c-S1 ($N = 10$, $k = 3$)
- **Friedman omnibus:** $\chi^2_F = 20.00$ ($\mathrm{df}=2$, $p = 4.54e-05$, Kendall's $W = 1.000$)
- **PV-Governor settled:** `10/10` (95% Wilson CI: `[72.2%, 100.0%]`)

| Comparator | Rank (PVG / Comp.) | Comp. settled [95% CI] | HL $\hat{\Delta} T_s$ (s) [95% CI] | Cliff's $\delta$ | $p_{\mathrm{Holm}}$ |
|---|---:|---:|---:|---:|---:|
| `pg` | 1.00 / 3.00 | 10/10 [72.2, 100.0] | +1.200 [+1.190, +1.210] | +1.000 | 0.003906 |
| `pvg_no_ec` | 1.00 / 2.00 | 10/10 [72.2, 100.0] | +0.180 [+0.180, +0.180] | +1.000 | 0.003906 |

## E6c-S2 ($N = 10$, $k = 3$)
- **Friedman omnibus:** $\chi^2_F = 20.00$ ($\mathrm{df}=2$, $p = 4.54e-05$, Kendall's $W = 1.000$)
- **PV-Governor settled:** `10/10` (95% Wilson CI: `[72.2%, 100.0%]`)

| Comparator | Rank (PVG / Comp.) | Comp. settled [95% CI] | HL $\hat{\Delta} T_s$ (s) [95% CI] | Cliff's $\delta$ | $p_{\mathrm{Holm}}$ |
|---|---:|---:|---:|---:|---:|
| `pg` | 1.00 / 3.00 | 10/10 [72.2, 100.0] | +1.500 [+1.485, +1.520] | +1.000 | 0.003906 |
| `pvg_no_ec` | 1.00 / 2.00 | 10/10 [72.2, 100.0] | +0.425 [+0.415, +0.435] | +1.000 | 0.003906 |

## E6d ($N = 50$, $k = 3$)
- **Friedman omnibus:** $\chi^2_F = 57.78$ ($\mathrm{df}=2$, $p = 2.84e-13$, Kendall's $W = 0.578$)
- **PV-Governor settled:** `50/50` (95% Wilson CI: `[92.9%, 100.0%]`)

| Comparator | Rank (PVG / Comp.) | Comp. settled [95% CI] | HL $\hat{\Delta} T_s$ (s) [95% CI] | Cliff's $\delta$ | $p_{\mathrm{Holm}}$ |
|---|---:|---:|---:|---:|---:|
| `pvg_no_gaze` | 1.40 / 1.80 | 30/50 [46.2, 72.4] | +1.140 [+0.705, +1.440] | +0.284 | 0.0001 |
| `pg` | 1.40 / 2.80 | 0/50 [0.0, 7.1] | +2.315 [+2.160, +2.480] | +1.000 | 0.0001 |
