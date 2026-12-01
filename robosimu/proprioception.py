"""Coarse end-range proprioception & encoder-free proprioceptive-visual packet.

Models biological end-range joint-capsule / muscle-spindle tension (Proske &
Gandevia, 2012) or a low-cost analog end-range limit potentiometer: weak and
ambiguous in the mid-workspace, rising nonlinearly toward anatomical or
mechanical joint limits, corrupted by analog noise and coarse quantization.
Never exposes metric joint angles (rad/deg), velocities, analytic Jacobians,
metric distances, or true loop delays.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class EndRangeProprioceptionConfig:
    """Parameters of the coarse end-range proprioceptive tension sensor."""

    deadzone: float = 0.20      # normalized half-width of low-sensitivity mid-range
    mid_slope: float = 0.35     # weak residual linear sensitivity inside mid-range (0 = pure deadzone)
    power: float = 2.0          # nonlinear tension growth toward mechanical limits
    noise_std: float = 0.04     # analog measurement noise std in normalized units [-1, 1]
    quant_bits: int = 4         # coarse ADC resolution (4-bit => 15 symmetric levels)
    proprio_delay_s: float = 0.025  # spinal/cortical proprioceptive latency cap (s)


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
