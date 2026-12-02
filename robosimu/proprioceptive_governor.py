"""Proprioceptive-Visual Two-Phase 1/e Speed Governor (PV-Governor v1.1.0).

Master encoder-free visuomotor controller organized around a **Regional
Somatosensory-Visual Body-Zone Schema** and a **Three-Mode Motor Decision Law**:

  1. Coarse 4-bit Regional & End-Range Proprioception (``psi in [-1, 1]^5``):
     Models biological joint-capsule / muscle-spindle tension or low-cost
     limit potentiometers (15 symmetric bands, 25 ms spinal lag), without
     exposing calibrated radians/degrees or analytic Jacobians.
  2. Trunk-Optical Saccade-Invariant Coordinates:
     Combines stereo pixel coordinates with internal neck/vestibular heading
     ``(head_az, head_el)`` into ``(f*az, f*el, f*ln(disp/60))`` in the trunk
     frame, eliminating gaze-shift jumps without metric world XYZ.
  3. Three-Mode Decision Law:
     - **Out-of-FOV Regional Launch:** Maps target trunk-optical coordinates
       to a regional proprioceptive goal ``psi_goal`` across a 16-zone workspace
       atlas (12 zones for six-axis), blended with proprioceptive optical
       steering and hanging shoulder-lift clearance.
     - **Hysteretic Confidence Blending:** Smoothly ramps visual authority
       ``alpha`` in [0, 1] over ``blend_s`` and decays over ``decay_s`` on
       temporary occlusion rather than resetting abruptly.
     - **Visual 1/e Homing with Bounded Broyden & Limit-Weighted DLS:**
       Refines ``J(psi)`` online via bounded delayed-efference-copy Broyden
       updates, compensates ``gamma_ec = 0.55`` of visual delay, and weights
       joint rates away from mechanical bounds under the sampled ``1/e`` law.
"""
from __future__ import annotations

import dataclasses
import math
from typing import Iterable

import numpy as np

from .model import ArmModel
from .perceptual_governor import PerceptualGovernor
from .proprioception import (
    EndRangeProprioceptionConfig,
    ProprioceptiveObservation,
    defocus_blur_cue,
    foveal_peripheral_acuity_weight,
    sense_end_range_tension,
    tension_band_label,
    uv_to_trunk_optical,
)
from .stereo import StereoCameraConfig, StereoCameraRig


HUMAN_REGIONAL_ATLAS_DEG: list[tuple[str, list[float]]] = [
    ("low_front", [0.0, 22.0, 55.0, -15.0, 5.0, 0.0]),
    ("low_left", [38.0, 25.0, 60.0, -15.0, 5.0, 0.0]),
    ("low_right", [-38.0, 25.0, 60.0, -15.0, -5.0, 0.0]),
    ("mid_center", [0.0, 55.0, 55.0, 0.0, 10.0, 0.0]),
    ("mid_extended", [0.0, 68.0, 22.0, 0.0, 5.0, 0.0]),
    ("mid_left", [42.0, 52.0, 65.0, -10.0, 5.0, 0.0]),
    ("mid_right", [-42.0, 52.0, 65.0, -10.0, -5.0, 0.0]),
    ("retracted_mid", [0.0, 15.0, 110.0, -25.0, 5.0, 0.0]),
    ("shelf_center", [0.0, 92.0, 45.0, -10.0, 8.0, 0.0]),
    ("shelf_extended", [0.0, 98.0, 18.0, 5.0, 5.0, 0.0]),
    ("shelf_left", [42.0, 92.0, 45.0, -10.0, 0.0, 0.0]),
    ("shelf_right", [-42.0, 92.0, 45.0, -10.0, 0.0, 0.0]),
    ("high_center", [0.0, 132.0, 28.0, -20.0, 0.0, 0.0]),
    ("high_extended", [15.0, 118.0, 18.0, 20.0, -10.0, 0.0]),
    ("high_left", [46.0, 128.0, 32.0, -25.0, -10.0, 0.0]),
    ("high_right", [-46.0, 128.0, 32.0, 15.0, 5.0, 0.0]),
    ("close_front", [0.0, 82.0, 130.0, -35.0, 8.0, 0.0]),
    ("close_left", [35.0, 82.0, 130.0, -35.0, 5.0, 0.0]),
    ("close_right", [-35.0, 82.0, 130.0, -35.0, 5.0, 0.0]),
]

SIX_AXIS_REGIONAL_ATLAS_RAD: list[tuple[str, list[float]]] = [
    ("center_nom", [0.0, -0.30, 0.60, 0.0, 0.60, 0.0]),
    ("left_mid", [0.55, -0.25, 0.65, 0.0, 0.55, 0.0]),
    ("right_mid", [-0.55, -0.25, 0.65, 0.0, 0.55, 0.0]),
    ("high_center", [0.0, -0.65, 0.25, 0.0, 0.45, 0.0]),
    ("high_left", [0.50, -0.60, 0.30, 0.0, 0.40, 0.0]),
    ("high_right", [-0.50, -0.60, 0.30, 0.0, 0.40, 0.0]),
    ("low_center", [0.0, 0.10, 0.90, 0.0, 0.70, 0.0]),
    ("low_left", [0.50, 0.05, 0.85, 0.0, 0.65, 0.0]),
    ("low_right", [-0.50, 0.05, 0.85, 0.0, 0.65, 0.0]),
    ("ext_center", [0.0, -0.15, 0.20, 0.0, 0.45, 0.0]),
    ("ext_left", [0.45, -0.15, 0.25, 0.0, 0.45, 0.0]),
    ("ext_right", [-0.45, -0.15, 0.25, 0.0, 0.45, 0.0]),
]


URGENCY_PROFILES: dict[str, dict[str, float]] = {
    "reflex": {"k_scale": 1.50, "qmax_launch": 6.20, "qmax_vis": 5.50, "g_prop": 7.80, "ramp_s": 0.015, "blend_s": 0.04, "eps_px": 4.20},
    "fast": {"k_scale": 1.18, "qmax_launch": 2.80, "qmax_vis": 2.40, "g_prop": 3.80, "ramp_s": 0.035, "blend_s": 0.07, "eps_px": 0.90},
    "normal": {"k_scale": 1.00, "qmax_launch": 1.65, "qmax_vis": 1.55, "g_prop": 2.60, "ramp_s": 0.060, "blend_s": 0.10, "eps_px": 0.35},
    "careful": {"k_scale": 0.78, "qmax_launch": 1.05, "qmax_vis": 0.95, "g_prop": 1.80, "ramp_s": 0.090, "blend_s": 0.12, "eps_px": 0.28},
    "precision": {"k_scale": 0.55, "qmax_launch": 0.65, "qmax_vis": 0.58, "g_prop": 1.25, "ramp_s": 0.120, "blend_s": 0.15, "eps_px": 0.20},
}


def _derive_gaze_bias(J_center: np.ndarray) -> np.ndarray:
    """Derive a coarse (5, 2) proximal joint bias from a central image Jacobian."""
    Ju = np.asarray(J_center[:2, :5], float)
    A = Ju @ Ju.T + 1.0e3 * np.eye(2)
    B = Ju.T @ np.linalg.solve(A, np.eye(2))
    col_norms = np.maximum(np.linalg.norm(B, axis=0, keepdims=True), 1e-6)
    B = B / col_norms
    prox_mask = np.array([1.15, 1.0, 0.65, 0.20, 0.10], float)[:, None]
    return B * prox_mask


class ProprioceptiveVisualGovernor:
    """Two-phase encoder-free visuomotor controller (Proposed Master Model: ``pvg``)."""

    name = "pvg"
    zero_oracle = True
    uses_proprioception = True
    outputs_joint_velocity = True

    def __init__(
        self,
        anchors: Iterable[tuple] | None = None,
        L0: float | None = None,
        B_gaze: np.ndarray | None = None,
        *,
        use_proprio: bool = True,
        use_gaze_bias: bool = True,
        use_efference_copy: bool = True,
        use_boundary_projection: bool = True,
        use_boundary_arrest: bool = True,
        gamma_ec: float = 0.55,
        c: float = 1.0 / math.e,
        nwin: int = 6,
        T: float = 0.01,
        lam: float = 0.45,
        eps_px: float | None = None,
        qmax_launch: float | None = None,
        qmax_vis: float | None = None,
        g_prop: float | None = None,
        g_gaze: float = 0.65,
        urgency: str = "normal",
        k_scale: float | None = None,
        ramp_s: float | None = None,
        use_foveal_blur: bool = True,
        blend_s: float | None = None,
        decay_s: float = 0.22,
        sigma_psi: float = 0.38,
        sigma_s: float = 0.55,
        limit_thresh: float = 0.82,
        vis_limit_thresh: float = 0.72,
        broyden_gain: float = 0.0,
        broyden_clip: float = 120.0,
        assumed_delay: float | None = None,
        delay_margin: float = 1.0,
        hold_aware: bool = True,
        img_center: tuple[float, float] = (320.0, 240.0),
        focal_px: float = 520.0,
        wn: float = 10.0,
        zeta: float = 1.0,
    ):
        self.zones: list[tuple[np.ndarray, np.ndarray | None, np.ndarray]] = []
        for item in (anchors or []):
            if len(item) == 3:
                psi_a, s_a, J_a = item
                self.zones.append((
                    np.asarray(psi_a, float).copy(),
                    None if s_a is None else np.asarray(s_a, float).copy(),
                    np.asarray(J_a, float).copy(),
                ))
            elif len(item) == 2:
                psi_a, J_a = item
                self.zones.append((
                    np.asarray(psi_a, float).copy(),
                    None,
                    np.asarray(J_a, float).copy(),
                ))
        self.anchors = [(p, J) for p, _, J in self.zones]
        self.has_trunk_optical = bool(self.zones) and all(s is not None for _, s, _ in self.zones)
        self.L = None if L0 is None else float(L0)
        self.B_gaze = None if B_gaze is None else np.asarray(B_gaze, float).copy()
        if self.zones:
            self.psi_vis = np.mean(np.array([p for p, _, _ in self.zones]), axis=0)
        else:
            self.psi_vis = np.zeros(5)
        if self.B_gaze is None and self.zones:
            mid = min(range(len(self.zones)), key=lambda i: float(np.linalg.norm(self.zones[i][0] - self.psi_vis)))
            self.B_gaze = _derive_gaze_bias(self.zones[mid][2])

        prof = URGENCY_PROFILES.get(str(urgency).lower(), URGENCY_PROFILES["normal"])
        self.urgency = str(urgency).lower()
        self.k_scale = float(prof["k_scale"] if k_scale is None else k_scale)
        self.ramp_s = max(float(prof["ramp_s"] if ramp_s is None else ramp_s), 1e-3)
        self.use_foveal_blur = bool(use_foveal_blur)
        self.use_proprio = bool(use_proprio)
        self.use_gaze_bias = bool(use_gaze_bias)
        self.use_efference_copy = bool(use_efference_copy)
        self.use_boundary_projection = bool(use_boundary_projection)
        self.use_boundary_arrest = bool(use_boundary_arrest)
        self.gamma_ec = float(gamma_ec)
        self.c = float(c)
        self.nwin = int(nwin)
        self.T = float(T)
        self.lam = float(lam)
        self.eps_px = float(prof["eps_px"] if eps_px is None else eps_px)
        self.qmax_launch = float(prof["qmax_launch"] if qmax_launch is None else qmax_launch)
        self.qmax_vis = float(prof["qmax_vis"] if qmax_vis is None else qmax_vis)
        self.g_prop = float(prof["g_prop"] if g_prop is None else g_prop)
        self.g_gaze = float(g_gaze)
        self.blend_s = max(float(prof["blend_s"] if blend_s is None else blend_s), 1e-3)
        self.decay_s = max(float(decay_s), 1e-3)
        self.sigma_psi = max(float(sigma_psi), 1e-3)
        self.sigma_s = max(float(sigma_s), 1e-3)
        self.limit_thresh = float(limit_thresh)
        self.vis_limit_thresh = float(vis_limit_thresh)
        self.broyden_gain = float(broyden_gain)
        self.broyden_clip = float(broyden_clip)
        self.assumed = assumed_delay
        self.delay_margin = float(delay_margin)
        self.hold_aware = bool(hold_aware)
        self.cx, self.cy = float(img_center[0]), float(img_center[1])
        self.focal_px = max(float(focal_px), 1.0)
        self.servo_tau = 2.0 * float(zeta) / float(wn)

        self.q_cmd = np.zeros(5)
        self.ht = [0.0]
        self.hc = [np.zeros(5)]
        self.buf: list[np.ndarray] = []
        self.delay_hist: list[float] = []
        self.gaps: list[float] = []
        self.t_last_arr: float | None = None
        self.first_fov_time: float | None = None
        self.alpha: float = 0.0
        self.step_count: int = 0
        self.e_obs: np.ndarray | None = None
        self.t_obs: float | None = None
        self.prev_e_broyden: np.ndarray | None = None
        self.J_broyden_delta = np.zeros((3, 5))
        self.k_last: float = 0.0
        self.dl_last: float = 0.0
        self.last_psi = np.zeros(5)
        self.psi_smooth: np.ndarray | None = None
        self.last_qd = np.zeros(5)
        self.last_dq_neck = np.zeros(2)
        self.hold_gain: float = 1.0
        self.best_r_boundary: float = 1e9
        self.stall_time: float = 0.0
        self.held_e_bar: np.ndarray | None = None
        self.phase1_best_err: float = 1e9
        self.phase1_stall: float = 0.0
        self._elbow_ext_sign: float = 0.0
        if self.has_trunk_optical and len(self.zones) >= 6:
            by_depth = sorted(self.zones, key=lambda item: float(item[1][2]))
            far_psi2 = float(np.mean([float(item[0][2]) for item in by_depth[:3]]))
            near_psi2 = float(np.mean([float(item[0][2]) for item in by_depth[-3:]]))
            if far_psi2 - near_psi2 < -0.35:
                self._elbow_ext_sign = -1.0
            elif far_psi2 - near_psi2 > 0.35:
                self._elbow_ext_sign = 1.0
        self.info: dict = {}

    def _interpolate_zone(self, psi: np.ndarray) -> tuple[np.ndarray | None, np.ndarray, int]:
        if not self.zones:
            raise RuntimeError("PV-Governor requires developmental calibration anchors.")
        if len(self.zones) == 1:
            return self.zones[0][1], self.zones[0][2], 0
        d2 = np.array([float(np.sum((psi - p) ** 2)) for p, _, _ in self.zones])
        idx = int(np.argmin(d2))
        w = np.exp(-d2 / (2.0 * self.sigma_psi ** 2))
        ws = float(np.sum(w))
        if ws <= 1e-12:
            return self.zones[idx][1], self.zones[idx][2], idx
        w /= ws
        J = np.zeros_like(self.zones[0][2])
        s_prop = np.zeros(3) if self.has_trunk_optical else None
        for wi, (_, s_a, J_a) in zip(w, self.zones):
            J += wi * J_a
            if s_prop is not None and s_a is not None:
                s_prop += wi * s_a
        return s_prop, J, idx

    def _target_regional_goal(self, s_tgt: np.ndarray) -> tuple[np.ndarray, int]:
        """Select regional proprioceptive goal ``psi_goal`` from target optical coords."""
        if not self.has_trunk_optical or not self.use_gaze_bias:
            return self.psi_vis, 0
        scale_s = np.array([1.0 / 160.0, 1.0 / 160.0, 1.0 / 120.0], float)
        d2 = np.array([float(np.sum(((s_tgt - s_a) * scale_s) ** 2)) for _, s_a, _ in self.zones])
        idx = int(np.argmin(d2))
        w = np.exp(-d2 / (2.0 * self.sigma_s ** 2))
        ws = float(np.sum(w))
        if ws <= 1e-12:
            return self.zones[idx][0], idx
        w /= ws
        psi_goal = np.zeros(5)
        for wi, (p_a, _, _) in zip(w, self.zones):
            psi_goal += wi * p_a
        return psi_goal, idx

    def _cmd_at(self, t: float) -> np.ndarray:
        ts = self.ht
        i = int(np.searchsorted(ts, t, side="right"))
        if i <= 0:
            return self.hc[0]
        return self.hc[min(i, len(ts)) - 1]

    def commit(self, t: float, qd: np.ndarray, dq_neck: np.ndarray, dt: float) -> None:
        qd_arr = np.asarray(qd, float)[:5]
        self.q_cmd = self.q_cmd + qd_arr * dt
        self.ht.append(float(t))
        self.hc.append(self.q_cmd.copy())
        nmax = int(round(4.0 / self.T))
        nkeep = int(round(3.0 / self.T))
        if len(self.ht) > nmax:
            self.ht = self.ht[-nkeep:]
            self.hc = self.hc[-nkeep:]

    def step_blind(self, t: float) -> np.ndarray:
        """Predict motion during saccadic blind intervals via efference copy or proprioception."""
        if self.e_obs is not None and self.L is not None and self.t_obs is not None and self.zones:
            _, J_rbf, _ = self._interpolate_zone(self.last_psi)
            J = J_rbf + self.J_broyden_delta
            dq = self._cmd_at(t - self.L) - self._cmd_at(self.t_obs - self.L)
            e = self.e_obs + J @ dq
            r = float(np.linalg.norm(e))
            A = J @ J.T + (self.lam ** 2) * np.eye(3)
            qd = -self.k_last * (J.T @ np.linalg.solve(A, e)) if r > self.eps_px else np.zeros(5)
            mx = float(np.max(np.abs(qd)))
            if mx > self.qmax_vis:
                qd *= self.qmax_vis / mx
            self.last_qd = qd
            return qd
        return self.last_qd

    def _regional_launch(
        self,
        obs: ProprioceptiveObservation,
        psi: np.ndarray,
        s_prop: np.ndarray | None,
        J_rbf: np.ndarray,
        s_tgt: np.ndarray | None,
    ) -> np.ndarray:
        if not self.use_proprio:
            return np.zeros(5)
        w_prox = np.array([1.15, 1.35, 1.15, 0.55, 0.45], float)
        psi_goal, _ = self._target_regional_goal(s_tgt) if (s_tgt is not None and self.use_gaze_bias) else (self.psi_vis, 0)
        d_psi = psi - psi_goal
        d_psi = np.where(np.abs(d_psi) < 0.04, 0.0, d_psi)
        qd_prop = -self.g_prop * (w_prox * d_psi)

        if self.use_gaze_bias:
            if self.has_trunk_optical and s_prop is not None and s_tgt is not None:
                e_opt = (s_prop - s_tgt).copy()
                if self._elbow_ext_sign != 0.0 and float(e_opt[2]) > 0.0:
                    ext_sat_l = float(np.clip(((-self._elbow_ext_sign * float(psi[2])) - 0.72) / 0.20, 0.0, 1.0))
                    e_opt[2] *= (1.0 - ext_sat_l * ext_sat_l)
                A_reg = J_rbf @ J_rbf.T + (28.0 ** 2) * np.eye(3)
                qd_opt_dir = -1.35 * (J_rbf.T @ np.linalg.solve(A_reg, e_opt))
                qd_prop = qd_prop + self.g_gaze * qd_opt_dir
                # Anatomical clearance: hanging arm lifting toward mid/high target
                if psi[1] < -0.40 and float(s_tgt[1]) > -40.0 and qd_prop[1] < 0.6:
                    qd_prop[1] = max(qd_prop[1], 1.15)
            elif self.B_gaze is not None:
                u_t = 0.5 * (float(obs.target[0, 0]) + float(obs.target[1, 0]))
                v_t = 0.5 * (float(obs.target[0, 1]) + float(obs.target[1, 1]))
                g_t = np.clip(
                    np.array([(u_t - self.cx) / self.focal_px, (v_t - self.cy) / self.focal_px]),
                    -0.60,
                    0.60,
                )
                qd_prop = qd_prop + 0.45 * (self.B_gaze @ g_t)

        ramp = min(1.0, max(0.30, float(obs.t_now) / self.ramp_s))
        qd_prop = qd_prop * ramp
        mx = float(np.max(np.abs(qd_prop)))
        if mx > self.qmax_launch:
            qd_prop *= self.qmax_launch / mx
        return qd_prop

    def _apply_limit_damping(self, qd: np.ndarray, psi: np.ndarray) -> np.ndarray:
        if not self.use_proprio:
            return qd
        out = qd.copy()
        for i in range(min(5, len(psi))):
            if abs(psi[i]) > self.limit_thresh and psi[i] * out[i] > 0.0:
                frac = (abs(psi[i]) - self.limit_thresh) / max(1.0 - self.limit_thresh, 1e-6)
                out[i] *= max(0.05, 1.0 - frac * frac)
        return out

    def step_obs(self, obs: ProprioceptiveObservation) -> np.ndarray:
        self.step_count += 1
        psi_raw = np.asarray(obs.proprio, float)[:5]
        self.last_psi = psi_raw.copy()
        self.delay_hist.append(max(obs.delta_obs, 1e-3))
        self.delay_hist = self.delay_hist[-50:]
        dl = float(self.assumed) if self.assumed is not None else self.delay_margin * float(np.max(self.delay_hist))

        dt_step = self.T
        if self.t_last_arr is not None:
            g = float(obs.t_now) - float(self.t_last_arr)
            if g > 1e-4:
                dt_step = g
            if g > 1.5 * self.T:
                self.buf = []
                self.prev_e_broyden = None
            self.gaps.append(g)
            self.gaps = self.gaps[-200:]
        self.t_last_arr = float(obs.t_now)

        if self.psi_smooth is None:
            self.psi_smooth = psi_raw.copy()
        else:
            a_psi = dt_step / (0.055 + dt_step)
            self.psi_smooth = self.psi_smooth + a_psi * (psi_raw - self.psi_smooth)
        psi = self.psi_smooth

        s_prop, J_rbf, active_zone = self._interpolate_zone(psi)
        s_tgt = (
            uv_to_trunk_optical(obs.target, obs.head_angles, (self.cx, self.cy), self.focal_px)
            if self.has_trunk_optical else None
        )
        psi_goal, tgt_zone = self._target_regional_goal(s_tgt) if (s_tgt is not None and self.use_gaze_bias) else (self.psi_vis, 0)
        joint_bands = [tension_band_label(float(v)) for v in psi_raw]

        if not obs.hand_in_fov or obs.hand is None:
            self.alpha = max(0.0, self.alpha - dt_step / self.decay_s)
            self.prev_e_broyden = None
            if self.alpha <= 1e-4:
                self.buf = []
            stop_cnt = int(np.sum(np.abs(psi) > 0.82))
            if self.use_boundary_projection and self.use_boundary_arrest and float(obs.t_now) > 1.2 and stop_cnt > 0:
                psi_err = float(np.sum(np.abs(psi - psi_goal)))
                if psi_err < self.phase1_best_err - 0.02:
                    self.phase1_best_err = psi_err
                    self.phase1_stall = 0.0
                else:
                    self.phase1_stall += dt_step
                if self.phase1_stall > 0.35:
                    self.hold_gain = max(0.0, self.hold_gain - dt_step / 0.18)
            qd_reg = self._regional_launch(obs, psi, s_prop, J_rbf, s_tgt) * self.hold_gain
            qd = self._apply_limit_damping(qd_reg, psi)
            qd = np.where(np.abs(qd) < 1e-3, 0.0, qd)
            self.last_qd = qd
            self.info = {
                "phase": "proprioceptive_launch",
                "alpha": float(self.alpha),
                "hand_in_fov": False,
                "active_body_zone": int(active_zone),
                "target_body_zone": int(tgt_zone),
                "joint_bands": joint_bands,
                "delta_obs": dl,
                "delta_eff": dl,
                "L": self.L,
                "hold_gain": float(self.hold_gain),
                "boundary_arrest": bool(self.hold_gain < 0.05),
            }
            return qd

        self.phase1_stall = 0.0

        if self.first_fov_time is None:
            self.first_fov_time = float(obs.t_now)
        self.alpha = min(1.0, self.alpha + dt_step / self.blend_s)

        if self.has_trunk_optical and s_tgt is not None:
            s_hand = uv_to_trunk_optical(obs.hand, obs.head_angles, (self.cx, self.cy), self.focal_px)
            e_raw = s_hand - s_tgt
        else:
            e_raw = obs.retinal_error if obs.retinal_error is not None else np.zeros(3)

        self.buf.append(e_raw)
        self.buf = self.buf[-self.nwin:]
        e_bar = np.mean(self.buf, axis=0)

        lag = self.L if self.L is not None else self.servo_tau
        hold = max(self.gaps) if (self.hold_aware and self.gaps) else self.T

        # Bounded delayed-efference-copy Broyden refinement (only away from joint stops)
        at_stop = bool(np.any(np.abs(psi) > 0.85))
        if self.step_count % 5 == 0:
            if not at_stop and self.prev_e_broyden is not None and self.L is not None:
                dq_b = self._cmd_at(obs.t_cap - self.L) - self._cmd_at(obs.t_cap - self.L - 5.0 * self.T)
                n2 = float(np.dot(dq_b, dq_b))
                if n2 > 1e-4:
                    J_cur = J_rbf + self.J_broyden_delta
                    de_b = e_bar - self.prev_e_broyden
                    self.J_broyden_delta += self.broyden_gain * np.outer(de_b - J_cur @ dq_b, dq_b) / (1e-3 + n2)
                    self.J_broyden_delta = np.clip(self.J_broyden_delta, -self.broyden_clip, self.broyden_clip)
            self.prev_e_broyden = None if at_stop else e_bar.copy()

        J_eff = J_rbf + self.J_broyden_delta
        if self.use_efference_copy and self.L is not None:
            dq_ec = self._cmd_at(obs.t_now - self.L) - self._cmd_at(obs.t_cap - self.L)
            e_pred = e_bar + self.gamma_ec * (J_eff @ dq_ec)
            d_eff = (1.0 - self.gamma_ec) * dl + lag + (len(self.buf) - 1) * self.T / 2.0 + hold / 2.0
        else:
            e_pred = e_bar
            d_eff = dl + lag + (len(self.buf) - 1) * self.T / 2.0 + hold / 2.0

        fovea_w = 1.0
        defocus_b = 0.0
        if self.use_foveal_blur:
            fovea_w = foveal_peripheral_acuity_weight(obs.hand, (self.cx, self.cy), self.focal_px)
            defocus_b = defocus_blur_cue(obs.hand, obs.target, self.focal_px, 0.064)
        blur_gain = (0.65 + 0.35 * fovea_w) * (1.0 - 0.15 * defocus_b)
        k = self.k_scale * blur_gain * (self.c / max(d_eff, 1e-4))
        r = float(np.linalg.norm(e_pred))
        if not self.use_boundary_projection:
            w_prox_vis = np.array([1.0, 1.0, 0.95, 0.72, 0.55], float)
            JWJ = (J_eff * w_prox_vis) @ J_eff.T + (self.lam ** 2) * np.eye(3)
            qd_vis = -k * w_prox_vis * (J_eff.T @ np.linalg.solve(JWJ, e_pred)) if r > self.eps_px else np.zeros(5)
            mx_v = float(np.max(np.abs(qd_vis)))
            if mx_v > self.qmax_vis:
                qd_vis *= self.qmax_vis / mx_v
            self.hold_gain = 1.0
        else:
            ext_stretch = 0.0
            if self._elbow_ext_sign != 0.0 and float(e_pred[2]) > 0.0:
                ext_stretch = float(np.clip(((-self._elbow_ext_sign * float(psi[2])) - 0.72) / 0.20, 0.0, 1.0))
            e_solve = np.array([e_pred[0], e_pred[1], e_pred[2] * (1.0 - ext_stretch * ext_stretch)], float)
            r_solve = float(np.linalg.norm(e_solve))
            wrist_scale = 1.0 - 0.92 * ext_stretch
            w_act = np.array([1.0, 1.0, 0.95, 0.72 * wrist_scale, 0.55 * wrist_scale], float)
            lam_eff = self.lam + 24.0 * (ext_stretch * ext_stretch)
            JWJ_1 = (J_eff * w_act) @ J_eff.T + (lam_eff ** 2) * np.eye(3)
            y1 = np.linalg.solve(JWJ_1, e_solve) if r_solve > self.eps_px else np.zeros(3)
            sat_joints = 0
            if self.use_proprio:
                q_tent = -(w_act * (J_eff.T @ y1))
                for j in range(5):
                    if abs(float(psi[j])) > 0.78 and float(psi[j]) * float(q_tent[j]) > 0.0:
                        s_lim = float(np.clip((abs(float(psi[j])) - 0.78) / 0.14, 0.0, 1.0))
                        w_act[j] *= (1.0 - s_lim) ** 2
                        if s_lim > 0.65:
                            sat_joints += 1
            JWJ_2 = (J_eff * w_act) @ J_eff.T + (lam_eff ** 2) * np.eye(3)
            y2 = np.linalg.solve(JWJ_2, e_solve) if r_solve > self.eps_px else np.zeros(3)
            qd_vis = -k * w_act * (J_eff.T @ y2) if r_solve > self.eps_px else np.zeros(5)
            if self._elbow_ext_sign != 0.0 and ext_stretch > 0.85 and (-self._elbow_ext_sign * float(psi[2])) < 0.92:
                if self._elbow_ext_sign < 0.0:
                    qd_vis[2] = min(float(qd_vis[2]), -0.35)
                else:
                    qd_vis[2] = max(float(qd_vis[2]), 0.35)
            if ext_stretch > 0.65:
                qd_vis[3:] += -1.8 * ext_stretch * psi[3:]
            mx_v = float(np.max(np.abs(qd_vis)))
            if mx_v > self.qmax_vis:
                qd_vis *= self.qmax_vis / mx_v

            r_bar = float(np.linalg.norm(e_bar))
            r_ang = float(math.hypot(float(e_bar[0]), float(e_bar[1])))
            at_boundary = (ext_stretch > 0.80) or (sat_joints >= 2) or (sat_joints >= 1 and r_ang < 22.0)
            if self.held_e_bar is not None:
                if float(np.linalg.norm(e_bar - self.held_e_bar)) > 30.0:
                    self.held_e_bar = None
                    self.hold_gain = 1.0
                    self.stall_time = 0.0
                    self.best_r_boundary = r_bar
            if self.use_boundary_arrest and self.alpha > 0.90 and r_bar > 28.0 and at_boundary and float(obs.t_now) > 0.85:
                metric_now = r_ang if ext_stretch > 0.80 else r_bar
                if metric_now < self.best_r_boundary - 1.2:
                    self.best_r_boundary = metric_now
                    self.stall_time = max(0.0, self.stall_time - 2.0 * dt_step)
                else:
                    self.stall_time += dt_step
                wrists_centered = float(np.max(np.abs(psi[3:]))) < 0.35
                if (self.stall_time > 0.28 and (ext_stretch <= 0.70 or wrists_centered)) or (
                    ext_stretch > 0.85 and r_ang < 7.0 and wrists_centered and self.stall_time > 0.12
                ):
                    self.hold_gain = max(0.0, self.hold_gain - dt_step / 0.15)
                    if self.hold_gain < 0.05 and self.held_e_bar is None:
                        self.held_e_bar = e_bar.copy()
            elif (not self.use_boundary_arrest) or r_bar <= 28.0:
                self.hold_gain = 1.0
                self.stall_time = 0.0
                self.best_r_boundary = min(self.best_r_boundary, r_bar)

        qd_prop = self._regional_launch(obs, psi, s_prop, J_rbf, s_tgt) if self.alpha < 0.999 else np.zeros(5)
        qd = self._apply_limit_damping(((1.0 - self.alpha) * qd_prop + self.alpha * qd_vis) * self.hold_gain, psi)
        qd = np.where(np.abs(qd) < 1e-3, 0.0, qd)

        self.last_qd = qd
        self.e_obs = e_bar.copy()
        self.t_obs = float(obs.t_cap)
        self.k_last = k
        self.dl_last = dl
        self.info = {
            "phase": "visual_homing" if self.alpha >= 0.999 else "blending",
            "alpha": float(self.alpha),
            "hand_in_fov": True,
            "active_body_zone": int(active_zone),
            "target_body_zone": int(tgt_zone),
            "joint_bands": joint_bands,
            "k": k,
            "r_px": r,
            "foveal_acuity": float(fovea_w),
            "defocus_blur": float(defocus_b),
            "delta_obs": dl,
            "delta_eff": d_eff,
            "L": self.L,
            "hold_gain": float(self.hold_gain),
            "boundary_arrest": bool(self.hold_gain < 0.05),
        }
        return qd


def calibrate_developmental_schema(
    model: ArmModel,
    stereo_cfg: StereoCameraConfig,
    anchor_qs: list[np.ndarray] | None = None,
    *,
    delay_s: float = 0.06,
    proprio_cfg: EndRangeProprioceptionConfig | None = None,
    seed: int = 0,
) -> tuple[list[tuple[np.ndarray, np.ndarray, np.ndarray]], float, np.ndarray]:
    """Perform one-time developmental babbling across a regional workspace atlas.

    Uses encoder-free visual babbling (trunk-optical pixel coordinates +
    timestamps) at each regional posture and pairs each learned Jacobian and
    trunk-optical node ``s_a`` with its coarse proprioceptive signature
    ``psi(q_a)``.
    """
    from .kinematics import end_effector_position
    from .simulator import SimConfig, simulate_reach

    limits = np.array([lk.limits for lk in model.links])
    pcfg = proprio_cfg or EndRangeProprioceptionConfig()

    if anchor_qs is None:
        if "human" in model.name.lower():
            q_list = [np.clip(np.deg2rad(deg), limits[:, 0], limits[:, 1]) for _, deg in HUMAN_REGIONAL_ATLAS_DEG]
        else:
            q_list = [np.clip(np.asarray(q_r, float), limits[:, 0], limits[:, 1]) for _, q_r in SIX_AXIS_REGIONAL_ATLAS_RAD]
    else:
        q_list = [np.clip(np.asarray(q_a, float), limits[:, 0], limits[:, 1]) for q_a in anchor_qs]

    # Measure physical servo lag L0 via PerceptualGovernor on the central anchor
    mid_q = q_list[min(3, len(q_list) - 1)]
    pg_lag = PerceptualGovernor()
    p_mid = end_effector_position(model, mid_q)
    st_mid = dataclasses.replace(stereo_cfg, look_at=tuple(p_mid), pixel_noise_px=0.0, disparity_noise_px=0.0)
    simulate_reach(
        model, mid_q, p_mid, pg_lag,
        SimConfig(duration=2.5, delay=delay_s, noise=0.0, eps=0.004, max_qd=1.8, max_qdd=6.0,
                  stereo=st_mid, zero_oracle=True, neck=False, enforce_fov=False, seed=seed),
    )
    L0 = float(pg_lag.L) if pg_lag.L is not None else 0.05

    cx = 0.5 * float(stereo_cfg.image_width)
    cy = 0.5 * float(stereo_cfg.image_height)
    f_px = float(stereo_cfg.focal_px)

    zones: list[tuple[np.ndarray, np.ndarray, np.ndarray]] = []
    for q_a in q_list:
        p_a = end_effector_position(model, q_a)
        st_a = dataclasses.replace(stereo_cfg, look_at=tuple(p_a), pixel_noise_px=0.0, disparity_noise_px=0.0)
        rig_a = StereoCameraRig(st_a)
        fwd_b = rig_a.R_cam_to_base[:, 2]
        head_a = (
            float(math.atan2(fwd_b[1], fwd_b[0])),
            float(math.asin(float(np.clip(fwd_b[2], -1.0, 1.0)))),
        )
        obs0 = rig_a.observe(p_a, p_a)
        uv0 = np.array([obs0.uv_left_gripper, obs0.uv_right_gripper], float)
        s_a = uv_to_trunk_optical(uv0, head_a, (cx, cy), f_px)
        psi_a = sense_end_range_tension(q_a, limits, pcfg, rng=None, n_dof=5)
        J_a = np.zeros((3, 5))
        for j in range(5):
            # Choose motor pulse direction purely from coarse end-range tension (no encoder limits)
            cmd_pulse = -0.05 if float(psi_a[j]) > 0.75 else 0.05
            q_b = q_a.copy()
            q_b[j] = float(np.clip(q_b[j] + cmd_pulse, limits[j, 0], limits[j, 1]))
            p_b = end_effector_position(model, q_b)
            obs_b = rig_a.observe(p_b, p_a)
            uv_b = np.array([obs_b.uv_left_gripper, obs_b.uv_right_gripper], float)
            s_b = uv_to_trunk_optical(uv_b, head_a, (cx, cy), f_px)
            J_a[:, j] = (s_b - s_a) / cmd_pulse
        zones.append((psi_a, s_a, J_a))

    psi_vis = np.mean(np.array([p for p, _, _ in zones]), axis=0)
    mid = min(range(len(zones)), key=lambda i: float(np.linalg.norm(zones[i][0] - psi_vis)))
    B_gaze = _derive_gaze_bias(zones[mid][2])
    return zones, L0, B_gaze
