"""Coarse end-range proprioception & encoder-free proprioceptive-visual packet.

Models biological end-range joint-capsule / muscle-spindle tension (Proske &
Gandevia, 2012) or a low-cost analog end-range limit potentiometer: weak and
ambiguous in the mid-workspace, rising nonlinearly toward anatomical or
mechanical joint limits, corrupted by analog noise and coarse quantization.
Never exposes metric joint angles (rad/deg), velocities, analytic Jacobians,
metric distances, or true loop delays.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class EndRangeProprioceptionConfig:
    """Parameters of the coarse regional & end-range proprioceptive tension sensor."""

    deadzone: float = 0.20      # normalized half-width of low-sensitivity mid-range
    mid_slope: float = 0.25     # weak residual regional drift inside mid-range (0 = pure deadzone)
    power: float = 2.0          # quadratic tension growth toward mechanical limits
    noise_std: float = 0.04     # analog measurement noise std in normalized units [-1, 1]
    quant_bits: int = 4         # coarse ADC resolution (4-bit => 15 symmetric bands)
    proprio_delay_s: float = 0.025  # spinal/cortical proprioceptive latency cap (s)


def tension_band_label(val: float) -> str:
    """Map coarse normalized tension ``val in [-1, 1]`` to a non-metric regional band."""
    v = float(val)
    if v <= -0.80:
        return "LIMIT-"
    if v <= -0.45:
        return "HIGH-"
    if v <= -0.10:
        return "LOW-"
    if v < 0.10:
        return "NEUTRAL"
    if v < 0.45:
        return "LOW+"
    if v < 0.80:
        return "HIGH+"
    return "LIMIT+"


def sense_end_range_tension(
    q: np.ndarray,
    limits: np.ndarray,
    cfg: EndRangeProprioceptionConfig | None = None,
    rng: np.random.Generator | None = None,
    n_dof: int = 5,
) -> np.ndarray:
    """Return coarse quantized end-range tension ``psi in [-1, 1]^n_dof``.

    Each element increases in magnitude toward the lower (``-1``) or upper
    (``+1``) joint limit and vanishes at the center of the mechanical range,
    without exposing calibrated angular units.
    """
    c = cfg or EndRangeProprioceptionConfig()
    q_arr = np.asarray(q, float)[:n_dof]
    lim = np.asarray(limits, float)[:n_dof]
    span = np.maximum(lim[:, 1] - lim[:, 0], 1e-6)
    u = np.clip(2.0 * (q_arr - lim[:, 0]) / span - 1.0, -1.0, 1.0)

    d0 = float(np.clip(c.deadzone, 0.0, 0.90))
    beta = float(np.clip(c.mid_slope, 0.0, 1.0))
    au = np.abs(u)
    end_term = np.maximum(0.0, (au - d0) / max(1.0 - d0, 1e-6)) ** float(c.power)
    mag = beta * au + (1.0 - beta) * end_term
    psi = np.sign(u) * mag

    if rng is not None and c.noise_std > 0.0:
        psi = psi + rng.normal(0.0, float(c.noise_std), size=n_dof)

    psi = np.clip(psi, -1.0, 1.0)
    if c.quant_bits >= 2:
        half_levels = (2 ** int(c.quant_bits) - 1) / 2.0
        psi = np.round(psi * half_levels) / half_levels
        psi = np.clip(psi, -1.0, 1.0)
    return np.asarray(psi, float)


@dataclass
class ProprioceptiveObservation:
    """Firewall-enforced packet for PV-Governor (pixels + timestamps + coarse tension)."""

    t_cap: float
    t_arr: float
    t_now: float
    hand: np.ndarray | None     # (2, 2) [[u_L, v_L], [u_R, v_R]] or None when outside FOV
    target: np.ndarray          # (2, 2) [[u_L, v_L], [u_R, v_R]]
    hand_in_fov: bool
    proprio: np.ndarray         # (5,) normalized coarse end-range tension in [-1, 1]
    head_angles: tuple[float, float] = (0.0, 0.0)  # (head_az_rad, head_el_rad) in trunk frame

    @property
    def delta_obs(self) -> float:
        """Observed visual loop delay from packet timestamps."""
        return max(0.0, float(self.t_now) - float(self.t_cap))

    @property
    def retinal_error(self) -> np.ndarray | None:
        """Binocular pixel error (du, dv, d_disp) when hand is inside FOV, else None."""
        if not self.hand_in_fov or self.hand is None:
            return None
        h = self.hand
        t = self.target
        du = 0.5 * (h[0, 0] + h[1, 0]) - 0.5 * (t[0, 0] + t[1, 0])
        dv = 0.5 * (h[0, 1] + h[1, 1]) - 0.5 * (t[0, 1] + t[1, 1])
        dd = (h[0, 0] - h[1, 0]) - (t[0, 0] - t[1, 0])
        return np.array([du, dv, dd], float)


def uv_to_trunk_optical(
    uv_pair: np.ndarray,
    head_angles: tuple[float, float] = (0.0, 0.0),
    img_center: tuple[float, float] = (320.0, 240.0),
    focal_px: float = 520.0,
) -> np.ndarray:
    """Map stereo pixel pair + internal neck orientation to trunk-optical coords.

    Returns ``(f * azimuth, f * elevation, f * ln(disp / 60))`` in the trunk frame,
    removing saccadic/head-pose frame jumps without exposing metric world XYZ.
    """
    uv = np.asarray(uv_pair, float)
    uC = 0.5 * (float(uv[0, 0]) + float(uv[1, 0]))
    vC = 0.5 * (float(uv[0, 1]) + float(uv[1, 1]))
    disp = max(1.5, float(uv[0, 0]) - float(uv[1, 0]))

    az_h, el_h = float(head_angles[0]), float(head_angles[1])
    ce = math.cos(el_h)
    fwd = np.array([ce * math.cos(az_h), ce * math.sin(az_h), math.sin(el_h)], float)
    up_w = np.array([0.0, 0.0, 1.0], float)
    if abs(float(np.dot(fwd, up_w))) > 0.98:
        up_w = np.array([0.0, 1.0, 0.0], float)
    right = np.cross(fwd, up_w)
    rn = float(np.linalg.norm(right))
    right = np.array([0.0, -1.0, 0.0], float) if rn < 1e-9 else right / rn
    down = np.cross(fwd, right)

    f = max(float(focal_px), 1.0)
    rc = np.array([(uC - float(img_center[0])) / f, (vC - float(img_center[1])) / f, 1.0], float)
    rc /= float(np.linalg.norm(rc))
    b = rc[0] * right + rc[1] * down + rc[2] * fwd
    b /= max(float(np.linalg.norm(b)), 1e-9)

    az = math.atan2(float(b[1]), float(b[0]))
    el = math.asin(float(np.clip(b[2], -1.0, 1.0)))
    zeta = f * math.log(disp / 60.0)
    return np.array([f * az, f * el, zeta], float)


def foveal_peripheral_acuity_weight(
    uv_pair: np.ndarray,
    img_center: tuple[float, float] = (320.0, 240.0),
    focal_px: float = 580.0,
    fovea_deg: float = 15.0,
) -> float:
    """Return non-metric retinal acuity weight in ``[0.25, 1.0]``.

    Central macular/foveal zone (eccentricity <= ``fovea_deg``) yields 1.0;
    peripheral vision outside the fovea yields smoothly decaying weight
    reflecting optical/retinal blur while preserving coarse directional cues.
    """
    uv = np.asarray(uv_pair, float)
    uC = 0.5 * (float(uv[0, 0]) + float(uv[1, 0]))
    vC = 0.5 * (float(uv[0, 1]) + float(uv[1, 1]))
    f = max(float(focal_px), 1.0)
    ecc_deg = math.degrees(math.atan2(math.hypot(uC - float(img_center[0]), vC - float(img_center[1])), f))
    if ecc_deg <= fovea_deg:
        return 1.0
    excess = min(1.0, (ecc_deg - fovea_deg) / max(30.0, fovea_deg))
    return float(max(0.25, 1.0 - 0.75 * excess * excess))


def defocus_blur_cue(
    hand_uv: np.ndarray,
    target_uv: np.ndarray,
    focal_px: float = 580.0,
    baseline_m: float = 0.04,
) -> float:
    """Normalized non-metric Depth-from-Defocus blur index in ``[0, 1]``.

    Proportional to ``|1/Z_hand - 1/Z_focus|`` via disparity difference
    without exposing metric depth in meters. Zero means sharp focal match.
    """
    h = np.asarray(hand_uv, float)
    t = np.asarray(target_uv, float)
    d_h = max(1.5, float(h[0, 0]) - float(h[1, 0]))
    d_t = max(1.5, float(t[0, 0]) - float(t[1, 0]))
    scale = max(float(focal_px) * float(baseline_m) * 1.5, 1.0)
    return float(min(1.0, abs(d_h - d_t) / scale))
