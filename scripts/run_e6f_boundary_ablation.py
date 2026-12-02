"""Experiment E6f: Unreachable-boundary projected DLS & stagnation arrest ablation.

Evaluates PV-Governor (proposed, use_boundary_projection=True) against
Unprojected PVG (abl., use_boundary_projection=False) and Visual-only 1/e (pg)
across three unreachable boundary targets on the human-scale arm (10 seeds).

Outputs:
    reports/E6/e6f_boundary_ablation.json
    reports/E6/e6f_boundary_ablation.md
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from robosimu.model import load_model, load_postures  # noqa: E402
from robosimu.perceptual_governor import PerceptualGovernor  # noqa: E402
from robosimu.proprioceptive_governor import (  # noqa: E402
    ProprioceptiveVisualGovernor,
    calibrate_developmental_schema,
)
from robosimu.simulator import SimConfig, simulate_reach  # noqa: E402
from robosimu.stereo import StereoCameraConfig  # noqa: E402

TARGETS = [
    ("far_anterior", [0.85, 0.10, 1.40]),
    ("far_overhead", [0.45, 0.20, 1.72]),
    ("far_contralateral", [0.65, -0.45, 1.15]),
]


def main() -> None:
    hm = load_model(str(ROOT / "models" / "human_arm.json"))
    pos = load_postures(str(ROOT / "models" / "human_arm.json"))
    q0 = np.deg2rad(pos["hanging_natural"])

    rows = []
    for tname, tvec in TARGETS:
        tgt = np.asarray(tvec, float)
        st = StereoCameraConfig(
            baseline_m=0.065, focal_px=580.0,
            cam_pos=(-0.10, 0.0, 1.12), look_at=tuple(tgt),
            pixel_noise_px=0.35, disparity_noise_px=0.35,
        )
        zones, L0, B_gaze = calibrate_developmental_schema(hm, st)
        for cname in ("pvg", "pvg_proj_only", "pvg_unproj", "pg"):
            errs, min_errs, qds, drifts = [], [], [], []
            fov_ok, arrested, speed_stationary = 0, 0, 0
            for seed in range(10):
                if cname == "pvg":
                    ctrl = ProprioceptiveVisualGovernor(
                        anchors=zones, L0=L0, B_gaze=B_gaze, focal_px=580.0,
                        use_boundary_projection=True, use_boundary_arrest=True,
                    )
                elif cname == "pvg_proj_only":
                    ctrl = ProprioceptiveVisualGovernor(
                        anchors=zones, L0=L0, B_gaze=B_gaze, focal_px=580.0,
                        use_boundary_projection=True, use_boundary_arrest=False,
                    )
                elif cname == "pvg_unproj":
                    ctrl = ProprioceptiveVisualGovernor(
                        anchors=zones, L0=L0, B_gaze=B_gaze, focal_px=580.0,
                        use_boundary_projection=False, use_boundary_arrest=False,
                    )
                else:
                    ctrl = PerceptualGovernor()
                res = simulate_reach(
                    hm, q0, tgt, ctrl,
                    SimConfig(duration=4.0, delay=0.06, noise=0.0, eps=0.004, max_qd=1.4, max_qdd=6.0,
                              stereo=st, zero_oracle=True, neck=False, enforce_fov=True, seed=seed),
                )
                e_arr = np.asarray(res.error, float)
                qd_arr = np.asarray(res.qd, float)
                p_arr = np.asarray(res.p, float)
                ef = float(e_arr[-1]) * 1000.0
                mef = float(np.min(e_arr)) * 1000.0
                t_qd = float(np.max(np.abs(qd_arr[-50:])))
                t_drift = float(np.max(np.linalg.norm(p_arr[-50:] - p_arr[-1], axis=1))) * 1000.0
                errs.append(ef)
                min_errs.append(mef)
                qds.append(t_qd)
                drifts.append(t_drift)
                in_fov = bool(res.metrics.get("fov_acquired", getattr(ctrl, "first_fov_time", None) is not None))
                is_still = (t_qd < 0.02 and t_drift < 2.0)
                if in_fov:
                    fov_ok += 1
                if is_still:
                    speed_stationary += 1
                if in_fov and is_still:
                    arrested += 1
            row = {
                "target": tname,
                "target_m": tvec,
                "controller": cname,
                "n": 10,
                "fov_acquired": fov_ok,
                "arrested_count": arrested,
                "speed_stationary_count": speed_stationary,
                "final_error_mm_mean": round(float(np.mean(errs)), 2),
                "final_error_mm_sd": round(float(np.std(errs, ddof=1)), 2),
                "min_error_mm_mean": round(float(np.mean(min_errs)), 2),
                "tail_max_qd_rads_mean": round(float(np.mean(qds)), 4),
                "tail_drift_mm_mean": round(float(np.mean(drifts)), 2),
            }
            rows.append(row)
            print(f"E6f {tname:18s} {cname:13s}: fov={fov_ok}/10 b_arrest={arrested}/10 (still={speed_stationary}/10) ef={row['final_error_mm_mean']:7.2f}mm tail_qd={row['tail_max_qd_rads_mean']:.4f} drift={row['tail_drift_mm_mean']:5.2f}mm")

    out_dir = ROOT / "reports" / "E6"
    (out_dir / "e6f_boundary_ablation.json").write_text(json.dumps({"rows": rows}, indent=2), encoding="utf-8")
    md_lines = [
        "# Experiment E6f: Unreachable-Boundary Projected DLS & Stagnation Arrest Ablation",
        "",
        "| Target | Controller | FOV | Boundary arrest | $e_f$ (mm) | Tail $\\max|\\dot q|$ (rad s$^{-1}$) | Tail drift (mm) |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        b_str = f"{r['arrested_count']}/10" if r["controller"] != "pg" else "0/10 (no FOV)"
        md_lines.append(
            f"| `{r['target']}` | `{r['controller']}` | {r['fov_acquired']}/10 | {b_str} | "
            f"{r['final_error_mm_mean']:.2f} ± {r['final_error_mm_sd']:.2f} | {r['tail_max_qd_rads_mean']:.4f} | {r['tail_drift_mm_mean']:.2f} |"
        )
    (out_dir / "e6f_boundary_ablation.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
