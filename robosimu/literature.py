"""Literature reference models and a smoothness metric (manuscript R3).

Two controllers that use exactly the information given to the delay-derived
governor (the measured delay and, optionally, the image-noise level), so that the
comparison isolates the control law:

* ``SimcProportional`` ("simc") -- the SIMC tuning rule for an integrating process
  with time delay, Skogestad (2003), J. Process Control 13, 291-309:
  K_c = 1 / (k' (tau_c + theta)) with the recommended tau_c = theta and the
  plant gain k' = 1 (e_dot = -v).  theta = delta + T/2 (zero-order hold).
  This is the textbook delay-aware gain; it is more aggressive than 1/(e theta).

* ``MinimumJerkFeedback`` ("mjf") -- the feedback form of the minimum-jerk model of
  human reaching, Hoff & Arbib (1993), J. Mot. Behav. 25, 175-192 (after Flash &
  Hogan 1985):  jerk = 60/D^3 e - 36/D^2 v - 9/D a, with D the time to go.
  The visual delay is handled by an efference-copy forward model (Smith-predictor
  structure, Miall et al. 1993): every delayed sample is shifted to the present
  with the controller's own issued displacement, and the n most recent shifted
  samples are averaged (no averaging delay).  Movement time follows from the same
  amplitude-scaled peak-speed cap as HDA:  MT = 1.875 A / v_cap(A).

``ldlj`` -- log dimensionless jerk of a velocity trajectory, Balasubramanian et al.
(2015), J. NeuroEng. Rehabil. 12, 112 (higher = smoother; minimum-jerk reaches have
LDLJ ~ -6 to -7 depending on the definition window).
"""
from __future__ import annotations

import math
from collections import deque

import numpy as np


def _cap(v: np.ndarray, vmax: float) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v * (vmax / n) if n > vmax > 0 else v


class SimcProportional:
    """P control of an integrating plant with delay, SIMC rule (tau_c = theta)."""

    name = "simc"

    def __init__(self, delay: float = 0.06, control_dt: float = 0.01,
                 vmax: float = 0.6, eps: float = 0.004, tau_c_factor: float = 1.0):
        self.dt = float(control_dt)
        self.vmax = float(vmax)
        self.eps = float(eps)
        self.tau_c_factor = float(tau_c_factor)
        self.set_delay(delay)

    def set_delay(self, delay: float) -> None:
        theta = max(1e-3, float(delay)) + 0.5 * self.dt
        self.k = 1.0 / ((1.0 + self.tau_c_factor) * theta)

    def __call__(self, error: np.ndarray) -> np.ndarray:
        e = np.asarray(error, float)
        if float(np.linalg.norm(e)) <= self.eps:
            return np.zeros(3)
        return _cap(self.k * e, self.vmax)


class MinimumJerkFeedback:
    """Hoff-Arbib minimum-jerk feedback controller with an efference-copy predictor."""

    name = "mjf"

    def __init__(self, delay: float = 0.06, control_dt: float = 0.01,
                 vmax: float = 0.6, eps: float = 0.004, d0: float = 0.30,
                 eta_min: float = 0.35, d_min_factor: float = 3.0, d_min_floor: float = 0.2):
        self.dt = float(control_dt)
        self.vmax = float(vmax)
        self.eps = float(eps)
        self.d0 = float(d0)
        self.eta_min = float(eta_min)
        self.d_min_factor = float(d_min_factor)
        self.d_min_floor = float(d_min_floor)
        self.delay = float(delay)
        self.n_avg = 1
        self.reset()

    def reset(self) -> None:
        self.t = 0.0
        self.v = np.zeros(3)
        self.a = np.zeros(3)
        self.c_hist = [np.zeros(3)]          # issued displacement C(t_k), efference copy
        self.z = deque(maxlen=max(1, self.n_avg))
        self.mt = None

    def set_delay(self, delay: float) -> None:
        self.delay = max(0.0, float(delay))

    def set_sigma(self, sigma) -> None:
        s = float(np.max(np.atleast_1d(np.asarray(sigma, float))))
        n_max = max(1, int(math.floor(2.0 * self.delay / self.dt)))
        n = int(min(max(1, math.ceil((2.0 * s / self.eps) ** 2)), n_max))
        if n != self.z.maxlen:
            self.z = deque(self.z, maxlen=n)
        self.n_avg = n

    def _cap_speed(self, amplitude: float) -> float:
        return self.vmax * min(1.0, max(self.eta_min, math.sqrt(max(amplitude, 0.0) / self.d0)))

    def __call__(self, error: np.ndarray) -> np.ndarray:
        e_meas = np.asarray(error, float)
        k = len(self.c_hist) - 1
        d = int(round(self.delay / self.dt))
        # a sample taken delta ago, shifted by the displacement issued since then,
        # estimates the invariant  e(t) + C(t)  (= e(0) for a perfectly tracking plant)
        self.z.append(e_meas + self.c_hist[max(0, k - d)])
        e_hat = np.mean(np.asarray(self.z), axis=0) - self.c_hist[k]
        if self.mt is None:
            amp = float(np.linalg.norm(e_hat))
            v_pk = self._cap_speed(amp)
            self.mt = 1.875 * amp / max(v_pk, 1e-6)
        d_min = max(self.d_min_floor, self.d_min_factor * (self.delay + 0.5 * self.dt))
        dtg = max(self.mt - self.t, d_min)
        jerk = (60.0 / dtg ** 3) * e_hat - (36.0 / dtg ** 2) * self.v - (9.0 / dtg) * self.a
        self.a = self.a + jerk * self.dt
        v = self.v + self.a * self.dt
        if self.t > self.mt and float(np.linalg.norm(e_hat)) <= 0.5 * self.eps:
            v = np.zeros(3)
            self.a = np.zeros(3)
        v = _cap(v, self.vmax)
        self.v = v
        self.c_hist.append(self.c_hist[k] + v * self.dt)
        self.t += self.dt
        return v.copy()


def ldlj(t: np.ndarray, p: np.ndarray, speed_threshold: float = 0.01) -> float:
    """Log dimensionless jerk (velocity based) of a hand trajectory p(t).

    The movement window starts/ends where the speed first/last exceeds
    ``speed_threshold`` (m/s).  LDLJ = -ln( (t2-t1)^3 / v_peak^2 * int |j|^2 dt ).
    """
    t = np.asarray(t, float)
    p = np.asarray(p, float)
    v = np.gradient(p, t, axis=0)
    s = np.linalg.norm(v, axis=1)
    idx = np.where(s > speed_threshold)[0]
    if idx.size < 5:
        return float("nan")
    i0, i1 = int(idx[0]), int(idx[-1]) + 1
    tt, vv = t[i0:i1], v[i0:i1]
    a = np.gradient(vv, tt, axis=0)
    j = np.gradient(a, tt, axis=0)
    dur = float(tt[-1] - tt[0])
    vpk = float(np.max(np.linalg.norm(vv, axis=1)))
    integ = float(np.trapezoid(np.sum(j ** 2, axis=1), tt)) if hasattr(np, "trapezoid") else float(np.trapz(np.sum(j ** 2, axis=1), tt))
    return float(-math.log(dur ** 3 / vpk ** 2 * integ))


def peak_speed_fraction(t: np.ndarray, p: np.ndarray, speed_threshold: float = 0.01) -> float:
    """Time of peak speed as a fraction of movement duration (0.5 = symmetric bell)."""
    t = np.asarray(t, float)
    v = np.linalg.norm(np.gradient(np.asarray(p, float), t, axis=0), axis=1)
    idx = np.where(v > speed_threshold)[0]
    if idx.size < 2:
        return float("nan")
    i0, i1 = int(idx[0]), int(idx[-1])
    ip = int(np.argmax(v))
    return float((t[ip] - t[i0]) / max(t[i1] - t[i0], 1e-9))
