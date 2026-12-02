"""Tests for coarse end-range proprioception and ProprioceptiveVisualGovernor (PV-Governor)."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from robosimu.model import load_model, load_postures  # noqa: E402
from robosimu.perceptual_governor import PerceptualGovernor  # noqa: E402
from robosimu.proprioception import (  # noqa: E402
    EndRangeProprioceptionConfig,
    ProprioceptiveObservation,
    sense_end_range_tension,
)
from robosimu.proprioceptive_governor import (  # noqa: E402
    ProprioceptiveVisualGovernor,
    calibrate_developmental_schema,
)
from robosimu.simulator import SimConfig, simulate_reach  # noqa: E402
from robosimu.stereo import StereoCameraConfig  # noqa: E402


def test_proprioceptive_packet_firewall():
    names = set(ProprioceptiveObservation.__dataclass_fields__)
    assert names == {"t_cap", "t_arr", "t_now", "hand", "target", "hand_in_fov", "proprio", "head_angles"}
    pvg = ProprioceptiveVisualGovernor()
    assert not hasattr(pvg, "set_delay")
    assert getattr(pvg, "zero_oracle", False) is True
    assert getattr(pvg, "uses_proprioception", False) is True

    pkt_blind = ProprioceptiveObservation(
        t_cap=0.0, t_arr=0.06, t_now=0.06,
        hand=None, target=np.zeros((2, 2)), hand_in_fov=False, proprio=np.zeros(5),
    )
    assert pkt_blind.retinal_error is None
    assert math.isclose(pkt_blind.delta_obs, 0.06, abs_tol=1e-9)


def test_end_range_tension_quantized_and_bounded():
    limits = np.array([[-1.0, 1.0]] * 5)
    cfg = EndRangeProprioceptionConfig(deadzone=0.20, mid_slope=0.35, noise_std=0.0, quant_bits=4)
    mid = sense_end_range_tension(np.zeros(5), limits, cfg)
    assert np.allclose(mid, 0.0)
    hi = sense_end_range_tension(np.ones(5), limits, cfg)
    lo = sense_end_range_tension(-np.ones(5), limits, cfg)
    assert np.allclose(hi, 1.0)
    assert np.allclose(lo, -1.0)

    rng = np.random.default_rng(7)
    noisy = sense_end_range_tension(np.array([-0.8, -0.3, 0.0, 0.3, 0.8]), limits,
                                    EndRangeProprioceptionConfig(), rng=rng)
    assert np.all(noisy >= -1.0) and np.all(noisy <= 1.0)
    # 4-bit symmetric quantization => multiples of 2/15 = 1/7.5
    assert np.allclose(noisy * 7.5, np.round(noisy * 7.5), atol=1e-6)


def test_out_of_fov_acquisition_and_visual_only_stall():
    hm = load_model("models/human_arm.json")
    pos = load_postures("models/human_arm.json")
    h_st = StereoCameraConfig(
        baseline_m=0.064, focal_px=520.0,
        cam_pos=(-0.10, 0.0, 1.12), look_at=(0.35, 0.0, 0.85),
        pixel_noise_px=0.25, disparity_noise_px=0.25,
    )
    anchor_qs = [np.deg2rad(pos[k]) for k in ("ready_desk", "low_table_pick", "cross_body_rest", "axial_pronation_reach")]
    anchors, L0, B_gaze = calibrate_developmental_schema(hm, h_st, anchor_qs)
    target = np.array([0.45, 0.12, 0.88])

    for pname in ("hanging_natural", "side_guard"):
        pvg = ProprioceptiveVisualGovernor(anchors=anchors, L0=L0, B_gaze=B_gaze)
        res = simulate_reach(
            hm, np.deg2rad(pos[pname]), target, pvg,
            SimConfig(duration=4.5, delay=0.06, noise=0.0, eps=0.005, max_qd=1.8, max_qdd=6.0,
                           stereo=h_st, zero_oracle=True, neck=False, enforce_fov=True, seed=0),
        )
        assert res.metrics["fov_acquired"] is True
        assert res.error[-1] * 1000.0 <= 5.0
        assert res.metrics["overshoot_pct"] <= 5.0

    # Visual-only ablation without proprioception cannot acquire FOV from hanging_natural
    pg_ref = PerceptualGovernor()
    simulate_reach(
        hm, np.deg2rad(pos["ready_desk"]), target, pg_ref,
        SimConfig(duration=3.0, delay=0.06, noise=0.0, eps=0.005, max_qd=1.8, max_qdd=6.0,
                       stereo=h_st, zero_oracle=True, neck=False, enforce_fov=False),
    )
    pg_blind = PerceptualGovernor(J0=pg_ref.J.copy(), L0=pg_ref.L)
    res_pg = simulate_reach(
        hm, np.deg2rad(pos["hanging_natural"]), target, pg_blind,
        SimConfig(duration=4.5, delay=0.06, noise=0.0, eps=0.005, max_qd=1.8, max_qdd=6.0,
                       stereo=h_st, zero_oracle=True, neck=False, enforce_fov=True, seed=0),
    )
    assert res_pg.metrics["fov_acquired"] is False
    assert res_pg.error[-1] * 1000.0 > 100.0


def test_multi_region_hard_targets_from_hanging():
    hm = load_model("models/human_arm.json")
    pos = load_postures("models/human_arm.json")
    st_base = StereoCameraConfig(
        baseline_m=0.064, focal_px=520.0,
        cam_pos=(-0.10, 0.0, 1.12), look_at=(0.35, 0.0, 0.85),
        pixel_noise_px=0.25, disparity_noise_px=0.25,
    )
    # 19-zone regional atlas calibration (anchor_qs=None uses HUMAN_REGIONAL_ATLAS_DEG)
    zones, L0, B_gaze = calibrate_developmental_schema(hm, st_base)
    assert len(zones) == 19

    regions = [
        ("desk_front", [0.45, 0.12, 0.88]),
        ("shelf_high", [0.52, 0.15, 1.22]),
        ("overhead_left", [0.24, 0.48, 1.38]),
        ("low_pick", [0.42, 0.08, 0.52]),
        ("close_head", [0.10, 0.10, 1.19]),
    ]
    q0 = np.deg2rad(pos["hanging_natural"])
    for _, tgt_xyz in regions:
        tgt = np.array(tgt_xyz, float)
        st_tgt = StereoCameraConfig(
            baseline_m=0.064, focal_px=520.0,
            cam_pos=(-0.10, 0.0, 1.12), look_at=tuple(tgt),
            pixel_noise_px=0.25, disparity_noise_px=0.25,
        )
        pvg = ProprioceptiveVisualGovernor(anchors=zones, L0=L0, B_gaze=B_gaze)
        res = simulate_reach(
            hm, q0, tgt, pvg,
            SimConfig(duration=4.5, delay=0.06, noise=0.0, eps=0.005, max_qd=1.8, max_qdd=6.0,
                      stereo=st_tgt, zero_oracle=True, neck=False, enforce_fov=True, seed=0),
        )
        assert res.metrics["fov_acquired"] is True
        assert res.error[-1] * 1000.0 <= 5.0

    # Single-centroid ablation (use_gaze_bias=False) fails on overhead_left
    st_ov = StereoCameraConfig(
        baseline_m=0.064, focal_px=520.0,
        cam_pos=(-0.10, 0.0, 1.12), look_at=(0.24, 0.48, 1.38),
        pixel_noise_px=0.25, disparity_noise_px=0.25,
    )
    pvg_single = ProprioceptiveVisualGovernor(anchors=zones, L0=L0, B_gaze=B_gaze, use_gaze_bias=False)
    res_single = simulate_reach(
        hm, q0, np.array([0.24, 0.48, 1.38]), pvg_single,
        SimConfig(duration=4.5, delay=0.06, noise=0.0, eps=0.005, max_qd=1.8, max_qdd=6.0,
                  stereo=st_ov, zero_oracle=True, neck=False, enforce_fov=True, seed=0),
    )
    assert res_single.error[-1] * 1000.0 > 100.0


def test_strict_no_encoder_regional_firewall():
    """Verify mid-range ambiguity and coarse 4-bit quantization (no metric angle sensing)."""
    limits = np.array([[-1.0, 1.0]] * 5)
    cfg = EndRangeProprioceptionConfig()
    # Inside the central 40% span ([-0.12, +0.12]), output must collapse to <= 1 band step (no fine angle resolution)
    q_grid = np.linspace(-0.12, 0.12, 25)
    vals = np.array([sense_end_range_tension(np.full(5, qv), limits, cfg)[0] for qv in q_grid])
    assert len(np.unique(vals)) <= 2
    assert np.max(np.abs(vals)) <= 2.0 / 15.0 + 1e-9
    # Full workspace produces at most 17 discrete bands (4-bit symmetric quantization + boundary saturation)
    q_full = np.linspace(-1.0, 1.0, 201)
    full_vals = np.array([sense_end_range_tension(np.full(5, qv), limits, cfg)[0] for qv in q_full])
    assert len(np.unique(full_vals)) <= 17
    # Verify band labeler works without numeric outputs
    from robosimu.proprioception import defocus_blur_cue, foveal_peripheral_acuity_weight, tension_band_label
    assert tension_band_label(-0.9) == "LIMIT-"
    assert tension_band_label(0.0) == "NEUTRAL"
    assert tension_band_label(0.9) == "LIMIT+"
    # Foveal acuity = 1.0 near center, decays in periphery
    uv_center = np.array([[340.0, 240.0], [300.0, 240.0]])
    uv_periph = np.array([[610.0, 450.0], [570.0, 450.0]])
    assert foveal_peripheral_acuity_weight(uv_center) == 1.0
    assert foveal_peripheral_acuity_weight(uv_periph) < 0.85
    assert defocus_blur_cue(uv_center, uv_center) == 0.0
    assert defocus_blur_cue(np.array([[370.0, 240.0], [270.0, 240.0]]), uv_center) > 0.5


def test_urgency_reflex_vs_precision_speed_accuracy():
    """Verify fast ballistic reflex (<=0.55 s) vs slow high-accuracy precision mode."""
    hm = load_model("models/human_arm.json")
    pos = load_postures("models/human_arm.json")
    st_base = StereoCameraConfig(
        baseline_m=0.064, focal_px=580.0,
        cam_pos=(-0.10, 0.0, 1.12), look_at=(0.38, -0.12, 0.88),
        pixel_noise_px=0.25, disparity_noise_px=0.25,
    )
    zones, L0, B_gaze = calibrate_developmental_schema(hm, st_base)
    q0 = np.deg2rad(pos["side_guard"])
    tgt = np.array([0.38, -0.12, 0.88])

    pvg_ref = ProprioceptiveVisualGovernor(anchors=zones, L0=L0, B_gaze=B_gaze, urgency="reflex")
    res_ref = simulate_reach(
        hm, q0, tgt, pvg_ref,
        SimConfig(duration=1.2, delay=0.04, noise=0.0, eps=0.020, max_qd=6.2, max_qdd=28.0,
                  stereo=st_base, zero_oracle=True, neck=False, enforce_fov=True, seed=0),
    )
    e_ref = np.asarray(res_ref.error)
    hit_idx = np.where(e_ref <= 0.025)[0]
    assert len(hit_idx) > 0 and hit_idx[0] * 0.01 <= 0.90

    pvg_prec = ProprioceptiveVisualGovernor(anchors=zones, L0=L0, B_gaze=B_gaze, urgency="precision")
    res_prec = simulate_reach(
        hm, q0, tgt, pvg_prec,
        SimConfig(duration=4.5, delay=0.05, noise=0.0, eps=0.002, max_qd=0.65, max_qdd=4.0,
                  stereo=st_base, zero_oracle=True, neck=False, enforce_fov=True, seed=0),
    )
    e_prec = np.asarray(res_prec.error)
    hit_prec = np.where(e_prec <= 0.025)[0]
    assert len(hit_prec) > 0 and hit_prec[0] > 2 * hit_idx[0]
    assert res_prec.error[-1] * 1000.0 <= 2.5
    assert res_prec.metrics["overshoot_pct"] <= 0.05


def test_unreachable_target_closest_point_arrest():
    """Verify PV-Governor approaches closest reachable point and arrests without perpetual oscillation."""
    hm = load_model("models/human_arm.json")
    pos = load_postures("models/human_arm.json")
    tgt = np.array([0.85, 0.10, 1.40])
    st = StereoCameraConfig(
        baseline_m=0.065, focal_px=580.0,
        cam_pos=(-0.10, 0.0, 1.12), look_at=tuple(tgt),
        pixel_noise_px=0.35, disparity_noise_px=0.35,
    )
    zones, L0, B_gaze = calibrate_developmental_schema(hm, st)
    q0 = np.deg2rad(pos["hanging_natural"])
    pvg = ProprioceptiveVisualGovernor(anchors=zones, L0=L0, B_gaze=B_gaze, focal_px=580.0, urgency="normal")
    assert getattr(pvg, "zero_oracle", False) is True
    assert not hasattr(pvg, "set_delay")

    res = simulate_reach(
        hm, q0, tgt, pvg,
        SimConfig(duration=4.0, delay=0.06, noise=0.0, eps=0.004, max_qd=1.4, max_qdd=6.0,
                  stereo=st, zero_oracle=True, neck=False, enforce_fov=True, seed=0),
    )
    e_arr = np.asarray(res.error)
    qd_arr = np.asarray(res.qd)
    ee_arr = np.asarray(res.p)
    # Fixed-trunk (no waist yaw) closest approach with zero encoders/XYZ is ~0.399 m (vs 1.413 m start)
    assert float(e_arr[-1]) < 0.41, f"Expected closest-point approach < 0.41 m, got {e_arr[-1]:.3f} m"
    # Smooth arrest in final 0.5 s (50 steps at 100 Hz)
    tail_max_qd = float(np.max(np.abs(qd_arr[-50:])))
    tail_drift_mm = float(np.max(np.linalg.norm(ee_arr[-50:] - ee_arr[-1], axis=1))) * 1000.0
    assert tail_max_qd < 0.02, f"Expected arrested joints (< 0.02 rad/s), got {tail_max_qd:.4f} rad/s"
    assert tail_drift_mm < 2.0, f"Expected arrested EE drift < 2.0 mm, got {tail_drift_mm:.3f} mm"
