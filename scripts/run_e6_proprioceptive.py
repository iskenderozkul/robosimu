"""Experiment E6 benchmark: Proposed PV-Governor vs Variants/Ablations & Baselines.

Generates:
  - reports/E6/e6_proprioceptive_benchmark.json
  - reports/E6/e6_proprioceptive_benchmark.md

Protocols:
  E6a: Out-of-FOV autonomous acquisition & reaching (models/human_arm.json,
       enforce_fov=True, 10 paired seeds, postures: hanging_natural, reach_high,
       side_guard, shelf_pre_reach at 60 ms; hanging_natural & side_guard at 120 ms).
  E6b: Six-axis encoder-free speed & delay robustness across 30-200 ms
       (models/six_axis_arm.json, 12 disjoint targets x 2 seeds = 24 reaches/delay).
  E6c: Human-scale arm S1 (60 ms) and S2 (120 ms) direct comparison
       (retracted_compact -> [0.45, 0.12, 0.88] m, 10 paired seeds) + paired
       permutation test on log settling time (PV-Governor vs Visual-Only Governor).
"""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from robosimu.controllers import make_controller  # noqa: E402
from robosimu.kinematics import end_effector_position  # noqa: E402
from robosimu.literature import ldlj  # noqa: E402
from robosimu.model import load_model, load_postures  # noqa: E402
from robosimu.perceptual_governor import PerceptualGovernor  # noqa: E402
from robosimu.proprioception import EndRangeProprioceptionConfig, sense_end_range_tension  # noqa: E402
from robosimu.proprioceptive_governor import ProprioceptiveVisualGovernor, calibrate_developmental_schema  # noqa: E402
from robosimu.simulator import SimConfig, simulate_reach  # noqa: E402
from robosimu.stats import bootstrap_ci, permutation_test  # noqa: E402
from robosimu.stereo import StereoCameraConfig  # noqa: E402
from scripts.run_v5 import TEST as SIX_AXIS_TEST  # noqa: E402


def _reach_metrics(res, tol_m: float = 0.005, duration_s: float = 4.5) -> dict:
    e = np.asarray(res.error, float)
    bad = np.where(e > tol_m)[0]
    settled = bool(len(bad) == 0 or bad[-1] < len(e) - 1)
    ts = float((bad[-1] + 1) * 0.01) if (len(bad) and settled) else (0.0 if settled else float(duration_s))
    return {
        "fov_acquired": bool(res.metrics.get("fov_acquired", True)),
        "time_to_fov_s": float(res.metrics.get("time_to_fov_s", float("nan"))),
        "settled": settled,
        "settling_time_s": ts,
        "overshoot_pct": float(res.metrics.get("overshoot_pct", 0.0)),
        "final_error_mm": float(e[-1] * 1000.0),
        "peak_torque_nm": float(res.metrics.get("peak_torque_nm", 0.0)),
        "ldlj": float(ldlj(np.asarray(res.t), np.asarray(res.p))),
    }


def _agg(rows: list[dict]) -> dict:
    n = len(rows)
    ef = np.array([r["final_error_mm"] for r in rows], float)
    os_ = np.array([r["overshoot_pct"] for r in rows], float)
    ts = np.array([r["settling_time_s"] for r in rows], float)
    tfov = np.array([r["time_to_fov_s"] for r in rows if np.isfinite(r["time_to_fov_s"])], float)
    ld = np.array([r["ldlj"] for r in rows if np.isfinite(r["ldlj"])], float)
    settled_n = int(sum(1 for r in rows if r["settled"]))
    fov_n = int(sum(1 for r in rows if r["fov_acquired"]))
    ef_ci = bootstrap_ci(ef, seed=42)
    return {
        "n": n,
        "fov_acquired": fov_n,
        "time_to_fov_s_mean": float(np.mean(tfov)) if tfov.size else None,
        "time_to_fov_s_sd": float(np.std(tfov, ddof=1)) if tfov.size > 1 else (0.0 if tfov.size == 1 else None),
        "settled": settled_n,
        "settling_time_s_mean": float(np.mean(ts)),
        "settling_time_s_sd": float(np.std(ts, ddof=1)) if n > 1 else 0.0,
        "overshoot_pct_mean": float(np.mean(os_)),
        "overshoot_pct_sd": float(np.std(os_, ddof=1)) if n > 1 else 0.0,
        "overshoot_pct_max": float(np.max(os_)),
        "final_error_mm_mean": float(np.mean(ef)),
        "final_error_mm_sd": float(np.std(ef, ddof=1)) if n > 1 else 0.0,
        "final_error_mm_ci95": [float(ef_ci[0]), float(ef_ci[1])],
        "ldlj_mean": float(np.mean(ld)) if ld.size else None,
        "ldlj_sd": float(np.std(ld, ddof=1)) if ld.size > 1 else None,
        "settling_times": [float(r["settling_time_s"]) for r in rows],
    }


def _build_hm_ctrl(key: str, cal: dict):
    pcfg_nom = EndRangeProprioceptionConfig()
    pcfg_3bit = EndRangeProprioceptionConfig(deadzone=0.25, mid_slope=0.0, power=2.0, noise_std=0.10, quant_bits=3)
    if key == "pvg":
        return ProprioceptiveVisualGovernor(anchors=cal["anchors_nom"], L0=cal["L0"], B_gaze=cal["B_nom"]), pcfg_nom
    if key == "pvg_no_gaze":
        return ProprioceptiveVisualGovernor(anchors=cal["anchors_nom"], L0=cal["L0"], B_gaze=cal["B_nom"], use_gaze_bias=False), pcfg_nom
    if key == "pvg_no_ec":
        return ProprioceptiveVisualGovernor(anchors=cal["anchors_nom"], L0=cal["L0"], B_gaze=cal["B_nom"], use_efference_copy=False), pcfg_nom
    if key == "pvg_coarse3bit":
        return ProprioceptiveVisualGovernor(anchors=cal["anchors_3b"], L0=cal["L0"], B_gaze=cal["B_3b"]), pcfg_3bit
    if key == "pg":
        return PerceptualGovernor(J0=cal["J_pg"], L0=cal["L_pg"]), pcfg_nom
    raise KeyError(key)


def _run_hm_cell(job):
    kind, tag, pname, dl, npix, duration_s, ck, cal = job[:8]
    target_xyz = job[8] if len(job) > 8 else (0.45, 0.12, 0.88)
    look_at_xyz = job[9] if len(job) > 9 else (0.35, 0.0, 0.85)
    hm = load_model(str(ROOT / "models" / "human_arm.json"))
    pos = load_postures(str(ROOT / "models" / "human_arm.json"))
    q0 = np.deg2rad(pos[pname])
    target_hm = np.array(target_xyz, float)
    st_cell = StereoCameraConfig(
        baseline_m=0.064, focal_px=520.0, cam_pos=(-0.10, 0.0, 1.12), look_at=tuple(look_at_xyz),
        pixel_noise_px=npix, disparity_noise_px=npix,
    )
    seed_rows = []
    for s in range(10):
        ctrl, pcfg = _build_hm_ctrl(ck, cal)
        cfg = SimConfig(
            duration=duration_s, delay=dl, noise=0.0, eps=0.005, max_qd=1.8, max_qdd=6.0,
            stereo=st_cell, zero_oracle=True, neck=False, enforce_fov=True,
            proprio_cfg=pcfg, seed=s,
        )
        res = simulate_reach(hm, q0, target_hm, ctrl, cfg)
        seed_rows.append(_reach_metrics(res, 0.005, duration_s))
    return kind, tag, pname, dl, ck, _agg(seed_rows)


def _run_six_cell(job):
    dl, ck, cal6 = job
    m6 = load_model(str(ROOT / "models" / "six_axis_arm.json"))
    Q0_6 = np.array([0.0, -0.3, 0.6, 0.0, 0.6, 0.0])
    P0_6 = end_effector_position(m6, Q0_6)
    st6 = StereoCameraConfig(pixel_noise_px=0.25, disparity_noise_px=0.35)
    pcfg_nom = EndRangeProprioceptionConfig()
    seed_rows = []
    for s in (0, 1):
        for i, dx in enumerate(SIX_AXIS_TEST):
            if ck == "pvg":
                ctrl = ProprioceptiveVisualGovernor(anchors=cal6["anchors"], L0=cal6["L"], B_gaze=cal6["B"])
                zo = True
            elif ck == "pg":
                ctrl = PerceptualGovernor(J0=cal6["J_pg"], L0=cal6["L_pg"])
                zo = True
            elif ck == "governor":
                ctrl = make_controller("governor", delay=dl)
                zo = False
            elif ck == "pid30":
                ctrl = make_controller("pid", delay=0.03)
                zo = False
            elif ck == "fixed_tuned":
                ctrl = make_controller("fixed", delay=dl, k=1.5)
                zo = False
            else:
                raise KeyError(ck)
            cfg = SimConfig(duration=5.0, delay=dl, noise=0.0, eps=0.004, stereo=st6,
                            zero_oracle=zo, neck=False, enforce_fov=False, proprio_cfg=pcfg_nom,
                            seed=1000 * s + i)
            res = simulate_reach(m6, Q0_6, P0_6 + dx, ctrl, cfg)
            seed_rows.append(_reach_metrics(res, 0.005, 5.0))
    return dl, ck, _agg(seed_rows)


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--reuse-unchanged", action="store_true",
                    help="Reuse unchanged baseline/pg rows from existing e6_proprioceptive_benchmark.json")
    args = ap.parse_args()

    out_dir = ROOT / "reports" / "E6"
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_path = out_dir / "e6_proprioceptive_benchmark.json"
    prev = json.loads(cache_path.read_text(encoding="utf-8")) if (args.reuse_unchanged and cache_path.exists()) else {}
    prev_e6a = {(r["posture"], round(r["delay_s"], 4), r["controller"]): r for r in prev.get("e6a", [])}
    prev_e6b = {(round(r["delay_s"], 4), r["controller"]): r for r in prev.get("e6b", [])}
    prev_e6c = {(r["scenario"], r["controller"]): r for r in prev.get("e6c", [])}
    n_workers = min(8, os.cpu_count() or 6)

    # Calibrate once per arm
    hm = load_model(str(ROOT / "models" / "human_arm.json"))
    pos = load_postures(str(ROOT / "models" / "human_arm.json"))
    h_st = StereoCameraConfig(baseline_m=0.064, focal_px=520.0, cam_pos=(-0.10, 0.0, 1.12),
                              look_at=(0.35, 0.0, 0.85), pixel_noise_px=0.25, disparity_noise_px=0.25)
    pcfg_nom = EndRangeProprioceptionConfig()
    pcfg_3bit = EndRangeProprioceptionConfig(deadzone=0.25, mid_slope=0.0, power=2.0, noise_std=0.10, quant_bits=3)
    anchors_nom, L0_hm, B_gaze_hm = calibrate_developmental_schema(hm, h_st, proprio_cfg=pcfg_nom)
    anchors_3b, _, B_gaze_3b = calibrate_developmental_schema(hm, h_st, proprio_cfg=pcfg_3bit)
    target_hm = np.array([0.45, 0.12, 0.88])
    pg_hm_cal = PerceptualGovernor()
    simulate_reach(hm, np.deg2rad(pos["ready_desk"]), target_hm, pg_hm_cal,
                   SimConfig(duration=3.0, delay=0.06, noise=0.0, eps=0.005, max_qd=1.8, max_qdd=6.0,
                             stereo=h_st, zero_oracle=True, neck=False, enforce_fov=False))
    cal_hm = {
        "anchors_nom": anchors_nom, "L0": L0_hm, "B_nom": B_gaze_hm,
        "anchors_3b": anchors_3b, "B_3b": B_gaze_3b,
        "J_pg": pg_hm_cal.J.copy(), "L_pg": float(pg_hm_cal.L),
    }

    m6 = load_model(str(ROOT / "models" / "six_axis_arm.json"))
    Q0_6 = np.array([0.0, -0.3, 0.6, 0.0, 0.6, 0.0])
    P0_6 = end_effector_position(m6, Q0_6)
    st6 = StereoCameraConfig(pixel_noise_px=0.25, disparity_noise_px=0.35)
    anch6, L6, B6 = calibrate_developmental_schema(m6, st6, proprio_cfg=pcfg_nom)
    pg6_cal = PerceptualGovernor()
    simulate_reach(m6, Q0_6, P0_6, pg6_cal,
                   SimConfig(duration=3.0, delay=0.06, noise=0.0, eps=0.004, stereo=st6, zero_oracle=True, neck=False))
    cal_6 = {"anchors": anch6, "L": L6, "B": B6, "J_pg": pg6_cal.J.copy(), "L_pg": float(pg6_cal.L)}

    hm_jobs = []
    e6a_map, e6c_map, e6d_map, e6b_map = {}, {}, {}, {}
    hm_idx = 0
    for pname, dl, npix in (
        ("hanging_natural", 0.06, 0.25),
        ("reach_high", 0.06, 0.25),
        ("side_guard", 0.06, 0.25),
        ("shelf_pre_reach", 0.06, 0.25),
        ("hanging_natural", 0.12, 0.35),
        ("side_guard", 0.12, 0.35),
    ):
        for ck in ("pvg", "pg", "pvg_no_gaze", "pvg_no_ec", "pvg_coarse3bit"):
            if not ck.startswith("pvg") and (pname, round(dl, 4), ck) in prev_e6a:
                e6a_map[hm_idx] = prev_e6a[(pname, round(dl, 4), ck)]
            else:
                hm_jobs.append((hm_idx, ("e6a", f"{pname}_{int(dl*1000)}", pname, dl, npix, 4.5, ck, cal_hm)))
            hm_idx += 1
    for sc_name, dl, npix, dur in (("S1", 0.06, 0.25, 3.0), ("S2", 0.12, 0.35, 3.5)):
        for ck in ("pvg", "pg", "pvg_no_ec"):
            if not ck.startswith("pvg") and (sc_name, ck) in prev_e6c:
                r_prev = prev_e6c[(sc_name, ck)]
                e6c_map[hm_idx] = (sc_name, dl, ck, r_prev)
            else:
                hm_jobs.append((hm_idx, ("e6c", sc_name, "retracted_compact", dl, npix, dur, ck, cal_hm)))
            hm_idx += 1
    for reg_name, tgt_xyz in (
        ("desk_front", (0.45, 0.12, 0.88)),
        ("shelf_high", (0.52, 0.15, 1.22)),
        ("overhead_left", (0.24, 0.48, 1.38)),
        ("low_pick", (0.42, 0.08, 0.52)),
        ("close_head", (0.10, 0.10, 1.19)),
    ):
        for ck in ("pvg", "pvg_no_gaze", "pg"):
            hm_jobs.append((hm_idx, ("e6d", reg_name, "hanging_natural", 0.06, 0.25, 4.5, ck, cal_hm, tgt_xyz, tgt_xyz)))
            hm_idx += 1

    six_jobs = []
    six_idx = 0
    for dl in (0.03, 0.06, 0.10, 0.15, 0.20):
        for ck in ("pvg", "pg", "governor", "pid30", "fixed_tuned"):
            if not ck.startswith("pvg") and (round(dl, 4), ck) in prev_e6b:
                e6b_map[six_idx] = prev_e6b[(round(dl, 4), ck)]
            else:
                six_jobs.append((six_idx, (dl, ck, cal_6)))
            six_idx += 1

    print(f"Running {len(hm_jobs)} human-arm cells & {len(six_jobs)} six-axis cells on {n_workers} workers (reused {len(e6a_map)+len(e6b_map)+len(e6c_map)} unchanged cells)...", flush=True)
    from concurrent.futures import as_completed
    with ProcessPoolExecutor(max_workers=n_workers) as pool:
        f_hm = {pool.submit(_run_hm_cell, job): idx for idx, job in hm_jobs}
        f_six = {pool.submit(_run_six_cell, job): idx for idx, job in six_jobs}
        all_futs = list(f_hm.keys()) + list(f_six.keys())
        for fut in as_completed(all_futs):
            if fut in f_hm:
                idx = f_hm[fut]
                kind, tag, pname, dl, ck, agg = fut.result()
                if kind == "e6a":
                    e6a_map[idx] = {"posture": pname, "delay_s": dl, "controller": ck, **agg}
                    tf = f"{agg['time_to_fov_s_mean']:.2f}" if agg["time_to_fov_s_mean"] is not None else "—"
                    print(f"E6a {pname:16s} d={int(dl*1000):3d}ms {ck:15s}: fov={agg['fov_acquired']}/10 T_fov={tf} settled={agg['settled']}/10 Ts={agg['settling_time_s_mean']:.2f} OS={agg['overshoot_pct_mean']:.2f}% ef={agg['final_error_mm_mean']:.2f}mm", flush=True)
                elif kind == "e6d":
                    e6d_map[idx] = {"region": tag, "delay_s": dl, "controller": ck, **agg}
                    tf = f"{agg['time_to_fov_s_mean']:.2f}" if agg["time_to_fov_s_mean"] is not None else "—"
                    print(f"E6d {tag:14s} {ck:12s}: fov={agg['fov_acquired']}/10 T_fov={tf} settled={agg['settled']}/10 Ts={agg['settling_time_s_mean']:.2f} OS={agg['overshoot_pct_mean']:.2f}% ef={agg['final_error_mm_mean']:.2f}mm", flush=True)
                else:
                    e6c_map[idx] = (tag, dl, ck, agg)
            else:
                idx = f_six[fut]
                dl, ck, agg = fut.result()
                e6b_map[idx] = {"delay_s": dl, "controller": ck, **agg}
                print(f"E6b d={int(dl*1000):3d}ms {ck:12s}: settled={agg['settled']}/24 Ts={agg['settling_time_s_mean']:.2f}s maxOS={agg['overshoot_pct_max']:.2f}% ef={agg['final_error_mm_mean']:.2f}mm", flush=True)
    e6a_rows = [e6a_map[i] for i in sorted(e6a_map)]
    e6c_raw = [e6c_map[i] for i in sorted(e6c_map)]
    e6d_rows = [e6d_map[i] for i in sorted(e6d_map)]
    e6b_rows = [e6b_map[i] for i in sorted(e6b_map)]

    # Compute paired permutation p-values for E6c vs pvg
    e6c_rows = []
    by_sc = {}
    for sc_name, dl, ck, agg in e6c_raw:
        by_sc.setdefault(sc_name, {})[ck] = (dl, agg)
    for sc_name in ("S1", "S2"):
        pvg_ts = by_sc[sc_name]["pvg"][1]["settling_times"]
        for ck in ("pvg", "pg", "pvg_no_ec"):
            dl, agg = by_sc[sc_name][ck]
            p_perm = None if ck == "pvg" else float(permutation_test(
                np.maximum(pvg_ts, 1e-3), np.maximum(agg["settling_times"], 1e-3), n_perm=10000, seed=0
            ))
            row = {"scenario": sc_name, "delay_s": dl, "controller": ck, "p_perm_vs_pvg": p_perm, **agg}
            e6c_rows.append(row)
            print(f"E6c {sc_name} {ck:10s}: settled={agg['settled']}/10 Ts={agg['settling_time_s_mean']:.2f}+-{agg['settling_time_s_sd']:.2f}s OS={agg['overshoot_pct_mean']:.2f}% ef={agg['final_error_mm_mean']:.2f}mm p={p_perm}", flush=True)

    # Representative trajectory for hanging_natural (seed 0, 60 ms)
    limits_hm = np.array([lk.limits for lk in hm.links])
    pvg_tr = ProprioceptiveVisualGovernor(anchors=anchors_nom, L0=L0_hm, B_gaze=B_gaze_hm)
    res_pvg_tr = simulate_reach(
        hm, np.deg2rad(pos["hanging_natural"]), target_hm, pvg_tr,
        SimConfig(duration=3.0, delay=0.06, noise=0.0, eps=0.005, max_qd=1.8, max_qdd=6.0,
                  stereo=h_st, zero_oracle=True, neck=False, enforce_fov=True, proprio_cfg=pcfg_nom, seed=0),
    )
    pg_tr = PerceptualGovernor(J0=pg_hm_cal.J.copy(), L0=pg_hm_cal.L)
    res_pg_tr = simulate_reach(
        hm, np.deg2rad(pos["hanging_natural"]), target_hm, pg_tr,
        SimConfig(duration=3.0, delay=0.06, noise=0.0, eps=0.005, max_qd=1.8, max_qdd=6.0,
                  stereo=h_st, zero_oracle=True, neck=False, enforce_fov=True, seed=0),
    )
    hda_tr = make_controller("hdap", delay=0.06, fps=100.0, control_dt=0.01, eps=0.004, vmax=0.60)
    hda_tr.per_axis = True
    res_hda_tr = simulate_reach(
        hm, np.deg2rad(pos["hanging_natural"]), target_hm, hda_tr,
        SimConfig(duration=3.0, delay=0.06, noise=0.0, eps=0.005, max_qd=1.8, max_qdd=6.0,
                  stereo=h_st, singularity_avoidance=True, seed=0),
    )
    t_arr = np.asarray(res_pvg_tr.t, float)
    spd_pvg = np.linalg.norm(np.gradient(res_pvg_tr.p, 0.01, axis=0), axis=1)
    spd_pg = np.linalg.norm(np.gradient(res_pg_tr.p, 0.01, axis=0), axis=1)
    spd_hda = np.linalg.norm(np.gradient(res_hda_tr.p, 0.01, axis=0), axis=1)
    psi_inf = [float(np.max(np.abs(sense_end_range_tension(q_i, limits_hm, pcfg_nom, rng=None, n_dof=5))))
               for q_i in res_pvg_tr.q]
    t_fov_trace = float(res_pvg_tr.metrics["time_to_fov_s"])
    alpha_trace = [0.0 if ti < t_fov_trace else (1.0 if ti >= t_fov_trace + 0.10 else 0.5 * (1.0 - np.cos(np.pi * (ti - t_fov_trace) / 0.10)))
                   for ti in t_arr]

    trace = {
        "posture": "hanging_natural",
        "delay_s": 0.06,
        "time_to_fov_s": t_fov_trace,
        "settling_time_pvg_s": float(res_pvg_tr.metrics["settling_time_s"]),
        "settling_time_hda_s": float(res_hda_tr.metrics["settling_time_s"]),
        "t": t_arr.tolist(),
        "speed_pvg": spd_pvg.tolist(),
        "speed_pg": spd_pg.tolist(),
        "speed_hda": spd_hda.tolist(),
        "err_mm_pvg": (np.asarray(res_pvg_tr.error) * 1000.0).tolist(),
        "err_mm_pg": (np.asarray(res_pg_tr.error) * 1000.0).tolist(),
        "err_mm_hda": (np.asarray(res_hda_tr.error) * 1000.0).tolist(),
        "psi_inf_pvg": psi_inf,
        "alpha_pvg": alpha_trace,
    }

    # E6e: Human Urgency / Reflex-to-Precision Speed-Accuracy Tradeoff (side_guard -> [0.38, -0.12, 0.88], 10 seeds)
    e6e_rows = []
    q0_sg = np.deg2rad(pos["side_guard"])
    tgt_sg = np.array([0.38, -0.12, 0.88])
    st_sg = StereoCameraConfig(baseline_m=0.064, focal_px=580.0, cam_pos=(-0.10, 0.0, 1.12),
                               look_at=tuple(tgt_sg), pixel_noise_px=0.25, disparity_noise_px=0.25)
    for urg_name, dl_u, dur_u, mqd_u, mqdd_u, eps_u, tol_u in (
        ("reflex", 0.04, 1.2, 6.20, 28.0, 0.020, 0.020),
        ("fast", 0.06, 2.2, 2.80, 12.0, 0.008, 0.008),
        ("normal", 0.06, 2.8, 1.80, 6.0, 0.005, 0.005),
        ("careful", 0.06, 3.8, 1.05, 4.5, 0.004, 0.004),
        ("precision", 0.05, 4.5, 0.65, 3.5, 0.0025, 0.0025),
    ):
        rows_u = []
        v_peaks = []
        for s in range(10):
            ctrl_u = ProprioceptiveVisualGovernor(anchors=anchors_nom, L0=L0_hm, B_gaze=B_gaze_hm, urgency=urg_name, focal_px=580.0)
            res_u = simulate_reach(
                hm, q0_sg, tgt_sg, ctrl_u,
                SimConfig(duration=dur_u, delay=dl_u, noise=0.0, eps=eps_u, max_qd=mqd_u, max_qdd=mqdd_u,
                          stereo=st_sg, zero_oracle=True, neck=False, enforce_fov=True, proprio_cfg=pcfg_nom, seed=s),
            )
            rows_u.append(_reach_metrics(res_u, tol_u, dur_u))
            spd_u = np.linalg.norm(np.gradient(res_u.p, 0.01, axis=0), axis=1)
            v_peaks.append(float(np.max(spd_u)))
        agg_u = _agg(rows_u)
        agg_u["urgency"] = urg_name
        agg_u["delay_s"] = dl_u
        agg_u["tol_mm"] = tol_u * 1000.0
        agg_u["v_peak_mps_mean"] = float(np.mean(v_peaks))
        agg_u["v_peak_mps_sd"] = float(np.std(v_peaks, ddof=1))
        e6e_rows.append(agg_u)
        print(f"E6e {urg_name:10s} (tol={tol_u*1000:4.1f}mm): settled={agg_u['settled']}/10 Ts={agg_u['settling_time_s_mean']:.2f}s v_peak={agg_u['v_peak_mps_mean']:.2f}m/s OS={agg_u['overshoot_pct_mean']:.2f}% ef={agg_u['final_error_mm_mean']:.2f}mm", flush=True)

    payload = {"e6a": e6a_rows, "e6b": e6b_rows, "e6c": e6c_rows, "e6d": e6d_rows, "e6e": e6e_rows, "trace_hanging": trace}
    (out_dir / "e6_proprioceptive_benchmark.json").write_text(json.dumps(payload, indent=1), encoding="utf-8")

    md = [
        "# Experiment E6: PV-Governor Out-of-FOV Acquisition, Ablations, and Speed Benchmark",
        "",
        "## E6a: Out-of-FOV Acquisition (Human-Scale Arm, enforce_fov=True, 10 seeds)",
        "| Posture | Delay (ms) | Controller | FOV | T_FOV (s) | Settled | Ts (s) | OS (%) | e_f (mm) |",
        "|---|---:|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in e6a_rows:
        tf = f"{r['time_to_fov_s_mean']:.2f}" if r["time_to_fov_s_mean"] is not None else "—"
        md.append(f"| {r['posture']} | {int(r['delay_s']*1000)} | {r['controller']} | {r['fov_acquired']}/10 | {tf} | {r['settled']}/10 | {r['settling_time_s_mean']:.2f} | {r['overshoot_pct_mean']:.2f} | {r['final_error_mm_mean']:.2f} |")
    md += ["", "## E6b: Six-Axis Arm Speed & Delay Robustness (24 reaches/delay)", "| Delay (ms) | Controller | Settled | Max OS (%) | Mean Ts (s) | e_f (mm) |", "|---:|---|---:|---:|---:|---:|"]
    for r in e6b_rows:
        md.append(f"| {int(r['delay_s']*1000)} | {r['controller']} | {r['settled']}/24 | {r['overshoot_pct_max']:.2f} | {r['settling_time_s_mean']:.2f} | {r['final_error_mm_mean']:.2f} |")
    md += ["", "## E6c: Human-Scale S1/S2 Direct Encoder-Free Comparison (10 seeds)", "| Scenario | Controller | Settled | Ts (s) | OS (%) | e_f (mm) | p_perm vs PVG |", "|---|---|---:|---:|---:|---:|---:|"]
    for r in e6c_rows:
        pp = f"{r['p_perm_vs_pvg']:.4f}" if r["p_perm_vs_pvg"] is not None else "—"
        md.append(f"| {r['scenario']} | {r['controller']} | {r['settled']}/10 | {r['settling_time_s_mean']:.2f}±{r['settling_time_s_sd']:.2f} | {r['overshoot_pct_mean']:.2f} | {r['final_error_mm_mean']:.2f} | {pp} |")
    md += ["", "## E6d: Multi-Region 3D Workspace Sector Benchmark (hanging_natural, 60 ms, 10 seeds)", "| Region | Controller | FOV | T_FOV (s) | Settled | Ts (s) | OS (%) | e_f (mm) |", "|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in e6d_rows:
        tf = f"{r['time_to_fov_s_mean']:.2f}" if r["time_to_fov_s_mean"] is not None else "—"
        md.append(f"| {r['region']} | {r['controller']} | {r['fov_acquired']}/10 | {tf} | {r['settled']}/10 | {r['settling_time_s_mean']:.2f} | {r['overshoot_pct_mean']:.2f} | {r['final_error_mm_mean']:.2f} |")
    md += ["", "## E6e: Human Urgency / Speed-Accuracy Tradeoff (side_guard -> [0.38, -0.12, 0.88], 10 seeds)", "| Urgency | Tol (mm) | Delay (ms) | Settled | T_tol (s) | v_peak (m/s) | OS (%) | e_f (mm) |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in e6e_rows:
        md.append(f"| {r['urgency']} | {r['tol_mm']:.1f} | {int(r['delay_s']*1000)} | {r['settled']}/10 | {r['settling_time_s_mean']:.2f} | {r['v_peak_mps_mean']:.2f} | {r['overshoot_pct_mean']:.2f} | {r['final_error_mm_mean']:.2f} |")
    (out_dir / "e6_proprioceptive_benchmark.md").write_text("\n".join(md), encoding="utf-8")
    print("Saved reports/E6/e6_proprioceptive_benchmark.{json,md}", flush=True)


if __name__ == "__main__":
    main()
