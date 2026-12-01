"""Proprioceptive-Visual Two-Phase 1/e Speed Governor (PV-Governor).

Master encoder-free visuomotor controller combining:
  Phase 1 (Out-of-FOV Proprioceptive Launch):
    When the hand lies outside the cameras' field of view, coarse end-range
    proprioceptive tension ``psi in [-1, 1]^5`` guides a tension-release launch
    biased by a learned coarse retinal-target-to-proximal-joint map. No joint
    angles (rad/deg), analytic Jacobians, metric target coordinates, or true
    delay values are exposed.
  Phase 2 (Visual 1/e Homing with Efference-Copy Compensation):
    Once the hand enters the binocular FOV, a smooth raised-cosine handoff
    transitions control to a posture-indexed RBF image-Jacobian loop governed
    by the delay-derived 1/e law with timestamped delay estimation and
    efference-copy latency compensation.
"""
from __future__ import annotations

import math
from typing import Iterable

import numpy as np

from .model import ArmModel
from .perceptual_governor import PerceptualGovernor
from .proprioception import EndRangeProprioceptionConfig, ProprioceptiveObservation, sense_end_range_tension
from .stereo import StereoCameraConfig


def _derive_gaze_bias(J_center: np.ndarray) -> np.ndarray:
    """Derive a coarse (5, 2) proximal joint bias from a learned central image Jacobian.

    Because the learned image Jacobian is J = d(hand_px)/dq and retinal target offset
    is g_t = (target_px - center_px)/f, moving the hand toward target_px aligns with +J^+.
    """
    Ju = np.asarray(J_center[:2, :5], float)
    A = Ju @ Ju.T + 1.0e3 * np.eye(2)
    B = Ju.T @ np.linalg.solve(A, np.eye(2))
    # Normalize columns so retinal offsets in [-0.6, 0.6] yield bounded O(1) bias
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
        anchors: Iterable[tuple[np.ndarray, np.ndarray]] | None = None,
        L0: float | None = None,
        B_gaze: np.ndarray | None = None,
        *,
        use_proprio: bool = True,
        use_gaze_bias: bool = True,
        use_efference_copy: bool = True,
        gamma_ec: float = 0.55,
        c: float = 1.0 / math.e,
        nwin: int = 6,
        T: float = 0.01,
        lam: float = 0.35,
        eps_px: float = 0.35,
        qmax_launch: float = 1.65,
        qmax_vis: float = 1.45,
        g_prop: float = 3.2,
        g_gaze: float = 0.45,
        blend_s: float = 0.10,
        sigma_psi: float = 0.65,
        limit_thresh: float = 0.72,
        assumed_delay: float | None = None,
        delay_margin: float = 1.0,
        hold_aware: bool = True,
        img_center: tuple[float, float] = (320.0, 240.0),
        focal_px: float = 520.0,
        wn: float = 10.0,
        zeta: float = 1.0,
    ):
        self.anchors: list[tuple[np.ndarray, np.ndarray]] = [
            (np.asarray(psi, float).copy(), np.asarray(J, float).copy())
            for psi, J in (anchors or [])
        ]
        self.L = None if L0 is None else float(L0)
        self.B_gaze = None if B_gaze is None else np.asarray(B_gaze, float).copy()
        if self.anchors:
            self.psi_vis = np.mean(np.array([p for p, _ in self.anchors]), axis=0)
        else:
            self.psi_vis = np.zeros(5)
        if self.B_gaze is None and self.anchors:
            mid = min(range(len(self.anchors)), key=lambda i: float(np.linalg.norm(self.anchors[i][0] - self.psi_vis)))
            self.B_gaze = _derive_gaze_bias(self.anchors[mid][1])

        self.use_proprio = bool(use_proprio)
        self.use_gaze_bias = bool(use_gaze_bias)
        self.use_efference_copy = bool(use_efference_copy)
        self.gamma_ec = float(gamma_ec)
        self.c = float(c)
        self.nwin = int(nwin)
        self.T = float(T)
        self.lam = float(lam)
        self.eps_px = float(eps_px)
        self.qmax_launch = float(qmax_launch)
        self.qmax_vis = float(qmax_vis)
        self.g_prop = float(g_prop)
        self.g_gaze = float(g_gaze)
        self.blend_s = max(float(blend_s), 1e-3)
        self.sigma_psi = max(float(sigma_psi), 1e-3)
        self.limit_thresh = float(limit_thresh)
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
        self.t_fov_enter: float | None = None
        self.first_fov_time: float | None = None
        self.e_obs: np.ndarray | None = None
        self.t_obs: float | None = None
        self.k_last: float = 0.0
        self.dl_last: float = 0.0
        self.last_psi = np.zeros(5)
        self.last_qd = np.zeros(5)
        self.last_dq_neck = np.zeros(2)
        self.info: dict = {}

    def _interpolate_jacobian(self, psi: np.ndarray) -> np.ndarray:
        if not self.anchors:
            raise RuntimeError("PV-Governor requires developmental calibration anchors.")
        if len(self.anchors) == 1:
            return self.anchors[0][1]
        d2 = np.array([float(np.sum((psi - a_psi) ** 2)) for a_psi, _ in self.anchors])
        w = np.exp(-d2 / (2.0 * self.sigma_psi ** 2))
        ws = float(np.sum(w))
        if ws <= 1e-12:
            return self.anchors[int(np.argmin(d2))][1]
        w /= ws
        J = np.zeros_like(self.anchors[0][1])
        for wi, (_, a_J) in zip(w, self.anchors):
            J += wi * a_J
        return J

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
        if self.e_obs is not None and self.L is not None and self.t_obs is not None and self.anchors:
            J = self._interpolate_jacobian(self.last_psi)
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

    def _phase1_launch(self, obs: ProprioceptiveObservation) -> np.ndarray:
        if not self.use_proprio:
            return np.zeros(5)
        w_prox = np.array([1.0, 1.35, 1.15, 0.50, 0.30], float)
        qd_prop = -self.g_prop * (w_prox * (np.asarray(obs.proprio, float)[:5] - self.psi_vis))
        if self.use_gaze_bias and self.B_gaze is not None:
            u_t = 0.5 * (float(obs.target[0, 0]) + float(obs.target[1, 0]))
            v_t = 0.5 * (float(obs.target[0, 1]) + float(obs.target[1, 1]))
            g_t = np.clip(
                np.array([(u_t - self.cx) / self.focal_px, (v_t - self.cy) / self.focal_px]),
                -0.60,
                0.60,
            )
            qd_prop = qd_prop + self.g_gaze * (self.B_gaze @ g_t)
        ramp = min(1.0, max(0.25, float(obs.t_now) / 0.06))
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
        psi = np.asarray(obs.proprio, float)[:5]
        self.last_psi = psi.copy()
        self.delay_hist.append(max(obs.delta_obs, 1e-3))
        self.delay_hist = self.delay_hist[-50:]
        dl = float(self.assumed) if self.assumed is not None else self.delay_margin * float(np.max(self.delay_hist))

        if not obs.hand_in_fov or obs.retinal_error is None:
            self.buf = []
            self.t_fov_enter = None
            self.t_last_arr = obs.t_now
            qd = self._apply_limit_damping(self._phase1_launch(obs), psi)
            self.last_qd = qd
            self.info = {
                "phase": "proprioceptive_launch",
                "alpha": 0.0,
                "hand_in_fov": False,
                "delta_obs": dl,
                "delta_eff": dl,
                "L": self.L,
            }
            return qd

        if self.t_fov_enter is None:
            self.t_fov_enter = float(obs.t_now)
            if self.first_fov_time is None:
                self.first_fov_time = float(obs.t_now)
            self.buf = []

        if self.t_last_arr is not None:
            g = float(obs.t_now) - float(self.t_last_arr)
            if g > 1.5 * self.T:
                self.buf = []
            self.gaps.append(g)
            self.gaps = self.gaps[-200:]
        self.t_last_arr = float(obs.t_now)

        e_raw = obs.retinal_error
        self.buf.append(e_raw)
        self.buf = self.buf[-self.nwin:]
        e_bar = np.mean(self.buf, axis=0)

        J = self._interpolate_jacobian(psi)
        lag = self.L if self.L is not None else self.servo_tau
        hold = max(self.gaps) if (self.hold_aware and self.gaps) else self.T

        if self.use_efference_copy and self.L is not None:
            dq_ec = self._cmd_at(obs.t_now - self.L) - self._cmd_at(obs.t_cap - self.L)
            e_pred = e_bar + self.gamma_ec * (J @ dq_ec)
            d_eff = (1.0 - self.gamma_ec) * dl + lag + (len(self.buf) - 1) * self.T / 2.0 + hold / 2.0
        else:
            e_pred = e_bar
            d_eff = dl + lag + (len(self.buf) - 1) * self.T / 2.0 + hold / 2.0

        k = self.c / max(d_eff, 1e-4)
        r = float(np.linalg.norm(e_pred))
        A = J @ J.T + (self.lam ** 2) * np.eye(3)
        qd_vis = -k * (J.T @ np.linalg.solve(A, e_pred)) if r > self.eps_px else np.zeros(5)
        mx_v = float(np.max(np.abs(qd_vis)))
        if mx_v > self.qmax_vis:
            qd_vis *= self.qmax_vis / mx_v

        u_blend = min(1.0, max(0.0, (float(obs.t_now) - self.t_fov_enter) / self.blend_s))
        alpha = 0.5 * (1.0 - math.cos(math.pi * u_blend))
        qd_prop = self._phase1_launch(obs) if alpha < 0.999 else np.zeros(5)
        qd = self._apply_limit_damping((1.0 - alpha) * qd_prop + alpha * qd_vis, psi)

        self.last_qd = qd
        self.e_obs = e_bar.copy()
        self.t_obs = float(obs.t_cap)
        self.k_last = k
        self.dl_last = dl
        self.info = {
            "phase": "visual_homing" if alpha >= 0.999 else "blending",
            "alpha": alpha,
            "hand_in_fov": True,
            "k": k,
            "r_px": r,
            "delta_obs": dl,
            "delta_eff": d_eff,
            "L": self.L,
        }
        return qd


def calibrate_developmental_schema(
    model: ArmModel,
    stereo_cfg: StereoCameraConfig,
    anchor_qs: list[np.ndarray],
    *,
    delay_s: float = 0.06,
    proprio_cfg: EndRangeProprioceptionConfig | None = None,
    seed: int = 0,
) -> tuple[list[tuple[np.ndarray, np.ndarray]], float, np.ndarray]:
    """Perform one-time developmental babbling across visible anchor postures.

    Uses ``PerceptualGovernor`` (pure pixel + timestamp babbling) at each anchor
    configuration and pairs the resulting learned image Jacobian with the
    end-range proprioceptive signature ``psi(q)`` (zero oracle at runtime).
    """
    from .kinematics import end_effector_position
    from .simulator import SimConfig, simulate_reach

    limits = np.array([lk.limits for lk in model.links])
    pcfg = proprio_cfg or EndRangeProprioceptionConfig()
    anchors: list[tuple[np.ndarray, np.ndarray]] = []
    lags: list[float] = []

    for idx, q_a in enumerate(anchor_qs):
        q_arr = np.asarray(q_a, float)
        pg = PerceptualGovernor()
        cfg = SimConfig(
            duration=3.0,
            delay=delay_s,
            noise=0.0,
            eps=0.004,
            max_qd=1.8,
            max_qdd=6.0,
            stereo=stereo_cfg,
            zero_oracle=True,
            neck=False,
            enforce_fov=False,
            seed=seed + idx,
        )
        p_a = end_effector_position(model, q_arr)
        simulate_reach(model, q_arr, p_a, pg, cfg)
        psi_a = sense_end_range_tension(q_arr, limits, pcfg, rng=None, n_dof=5)
        anchors.append((psi_a, pg.J.copy()))
        if pg.L is not None:
            lags.append(float(pg.L))

    L0 = float(np.median(lags)) if lags else 0.05
    psi_vis = np.mean(np.array([p for p, _ in anchors]), axis=0)
    mid = min(range(len(anchors)), key=lambda i: float(np.linalg.norm(anchors[i][0] - psi_vis)))
    B_gaze = _derive_gaze_bias(anchors[mid][1])
    return anchors, L0, B_gaze
