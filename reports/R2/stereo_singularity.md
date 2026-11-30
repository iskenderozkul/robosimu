# Human-Like Stereo Looming (HLSL) & Singularity-Safe Reaching Report

Evaluates the shoulder-mounted anthropomorphic two-eye stereo + perspective apparent-size
shrinking (optical looming) observation model combined with the **HLSL (Human-Like Stereo
Looming & Bell-Shaped Delay Governor)** control law and singularity-safe joint coordination
(`human_wdls`) against PID, LQR, and Sabit Kazanç (P).

## 1. Pre-Reach Active Camera Parallax & Singularity Prediction

* **Active Camera Micro-Sway Parallax Shift:** `5.99 px`
* **Initial Apparent Pixel Sizes:** Gripper `s_g(0) = 36.2 px`, Target `s_t = 26.0 px`
* **Estimated Shoulder-to-Target Distance:** `93.9 cm` (Max Singularity-Safe Envelope: `93.3 cm`, Ratio: `1.01`)
* **Predicted Minimum Manipulability `w_pred`:** `0.0113` -> **Safe Reachable: `False`**

## 2. Shoulder-Mounted Stereo + Perspective Shrinking Comparison (HLSL vs PID vs LQR vs Fixed)

| baseline (mm) | disp noise (px) | controller | median MT (s) | overshoot (%) | onset accel (m/s^2) | gripper px (start->end) | scale ratio | min w(q) | peak torque (Nm) | energy (J) |
|---|---|---|---|---|---|---|---|---|---|---|
| 50 | 0.3 | hlsl | 2.68 | 2.9 % | 5.50 | 36.2 -> 32.4 | 1.002 | 0.0397 | 111.5 | 167.5 |
| 50 | 0.3 | governor_per_axis | 2.70 | 2.8 % | 7.70 | 36.2 -> 32.4 | 1.002 | 0.0406 | 124.0 | 169.0 |
| 50 | 0.3 | pid | n/a | 8.4 % | 6.91 | 36.2 -> 32.4 | 1.004 | 0.0366 | 148.4 | 219.6 |
| 50 | 0.3 | lqr | n/a | 14.6 % | 3.85 | 36.2 -> 32.5 | 1.007 | 0.0293 | 142.0 | 180.1 |
| 50 | 0.3 | fixed | n/a | 8.3 % | 6.91 | 36.2 -> 32.4 | 1.004 | 0.0366 | 147.1 | 217.1 |
| 50 | 0.8 | hlsl | n/a | 5.1 % | 5.72 | 36.1 -> 32.5 | 1.007 | 0.0355 | 112.0 | 188.0 |
| 50 | 0.8 | governor_per_axis | 2.69 | 5.3 % | 7.68 | 36.1 -> 32.5 | 1.006 | 0.0358 | 124.6 | 189.7 |
| 50 | 0.8 | pid | n/a | 10.5 % | 7.12 | 36.1 -> 32.6 | 1.010 | 0.0340 | 198.9 | 301.9 |
| 50 | 0.8 | lqr | n/a | 14.7 % | 4.15 | 36.1 -> 32.7 | 1.014 | 0.0273 | 161.4 | 206.0 |
| 50 | 0.8 | fixed | n/a | 11.2 % | 7.11 | 36.1 -> 32.7 | 1.011 | 0.0338 | 200.6 | 300.5 |
| 65 | 0.3 | hlsl | 2.07 | 1.9 % | 5.48 | 36.2 -> 32.3 | 1.002 | 0.0414 | 113.0 | 162.8 |
| 65 | 0.3 | governor_per_axis | 2.63 | 2.5 % | 7.72 | 36.2 -> 32.3 | 1.002 | 0.0414 | 124.0 | 164.4 |
| 65 | 0.3 | pid | 2.77 | 7.1 % | 6.90 | 36.2 -> 32.4 | 1.003 | 0.0374 | 142.3 | 204.0 |
| 65 | 0.3 | lqr | n/a | 14.8 % | 3.81 | 36.2 -> 32.4 | 1.002 | 0.0303 | 140.3 | 178.1 |
| 65 | 0.3 | fixed | 2.78 | 7.0 % | 6.90 | 36.2 -> 32.4 | 1.003 | 0.0376 | 141.6 | 202.2 |
| 65 | 0.8 | hlsl | 2.79 | 4.2 % | 5.62 | 36.1 -> 32.5 | 1.005 | 0.0369 | 110.5 | 182.1 |
| 65 | 0.8 | governor_per_axis | n/a | 4.8 % | 7.67 | 36.1 -> 32.5 | 1.006 | 0.0370 | 124.1 | 183.6 |
| 65 | 0.8 | pid | n/a | 10.1 % | 7.03 | 36.1 -> 32.6 | 1.009 | 0.0347 | 194.2 | 282.0 |
| 65 | 0.8 | lqr | n/a | 15.7 % | 4.08 | 36.1 -> 32.7 | 1.013 | 0.0273 | 159.0 | 199.3 |
| 65 | 0.8 | fixed | n/a | 10.6 % | 7.03 | 36.1 -> 32.6 | 1.009 | 0.0349 | 191.0 | 278.6 |
| 100 | 0.3 | hlsl | 1.40 | 1.2 % | 5.79 | 36.2 -> 32.3 | 1.002 | 0.0426 | 114.8 | 155.7 |
| 100 | 0.3 | governor_per_axis | 0.98 | 1.2 % | 7.63 | 36.2 -> 32.3 | 1.001 | 0.0433 | 121.8 | 155.7 |
| 100 | 0.3 | pid | 2.69 | 5.1 % | 6.91 | 36.2 -> 32.4 | 1.003 | 0.0393 | 133.0 | 185.6 |
| 100 | 0.3 | lqr | n/a | 12.8 % | 3.78 | 36.2 -> 32.7 | 1.011 | 0.0326 | 133.1 | 176.7 |
| 100 | 0.3 | fixed | 2.70 | 4.9 % | 6.91 | 36.2 -> 32.4 | 1.003 | 0.0397 | 132.7 | 184.1 |
| 100 | 0.8 | hlsl | 2.67 | 3.4 % | 5.52 | 36.1 -> 32.4 | 1.004 | 0.0390 | 113.7 | 173.8 |
| 100 | 0.8 | governor_per_axis | 2.77 | 3.6 % | 7.66 | 36.1 -> 32.4 | 1.004 | 0.0394 | 124.1 | 175.2 |
| 100 | 0.8 | pid | n/a | 9.4 % | 6.93 | 36.1 -> 32.5 | 1.007 | 0.0361 | 161.9 | 242.0 |
| 100 | 0.8 | lqr | n/a | 15.0 % | 3.95 | 36.1 -> 32.6 | 1.009 | 0.0282 | 149.7 | 188.6 |
| 100 | 0.8 | fixed | n/a | 9.4 % | 6.93 | 36.1 -> 32.5 | 1.007 | 0.0359 | 162.0 | 238.8 |

## 3. Near-Singularity Extended Reach (+0.19 m): Human-Like WDLS vs Plain DLS

| joint routing mode | controller | median MT (s) | overshoot (%) | onset accel (m/s^2) | min manipulability w | max cond kappa(J) | peak torque (Nm) | energy (J) |
|---|---|---|---|---|---|---|---|---|
| human_wdls | hlsl | n/a | 0.0 % | 6.29 | 0.0100 | 97.7 | 122.9 | 172.0 |
| human_wdls | pid | n/a | 0.0 % | 6.39 | 0.0032 | 302.3 | 151.6 | 181.2 |
| human_wdls | lqr | n/a | 0.0 % | 4.48 | 0.0024 | 401.8 | 129.4 | 160.0 |
| human_wdls | fixed | n/a | 0.0 % | 6.39 | 0.0033 | 293.8 | 151.2 | 180.2 |
| plain_dls | hlsl | n/a | 0.0 % | 6.50 | 0.0000 | 829255.0 | 113.5 | 173.4 |
| plain_dls | pid | n/a | 0.0 % | 6.55 | 0.0000 | 750021.9 | 156.2 | 198.8 |
| plain_dls | lqr | n/a | 0.0 % | 4.44 | 0.0000 | 181950.6 | 216.0 | 267.5 |
| plain_dls | fixed | n/a | 0.0 % | 6.55 | 0.0000 | 844901.5 | 155.0 | 197.5 |

## Key Academic Findings

1. **Perspective Apparent-Size Shrinking (Looming) + Shoulder-Mounted Stereo:** Because the
   stereo eyes sit above and slightly behind Joint 1 (`(-0.12, 0.0, 0.62) m`), extending the
   hand toward the target causes the gripper's apparent pixel diameter `s_g(t) = f W_g / Z_g(t)`
   to visibly shrink in perspective (about 36 px -> 32 px in this study) until its normalized scale
   matches the target (`(s_g / W_g) / (s_t / W_t) -> 1.000`).
2. **Onset ramp and delay-derived gain:** HLSL lowers the onset acceleration relative to the
   step-onset governor; both delay-derived laws overshoot less than the frozen PID/LQR/fixed
   gains, but they do not eliminate overshoot (see the table: residual overshoot comes from the
   speed floor k*eps, the unmodelled servo lag and the joint limits).
3. **Weighted DLS (`human_wdls`):** at the workspace boundary it keeps `w(q)` bounded away from
   zero, whereas uniform DLS reaches numerically singular configurations (kappa values of 1e5-1e6
   are an artefact of w = 0, not a physical quantity). The extended target is outside the safe
   envelope, so no controller reaches it.

Settling: 'median MT' is the median over settled runs only; with few seeds report the settled
count instead (manuscript v4 R4, Tables 5-6, uses 10 seeds).
