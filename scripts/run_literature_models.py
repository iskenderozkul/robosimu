"""Literature reference models, robustness and smoothness (manuscript R3, Tables 8, 10, 11).

    python scripts/run_literature_models.py            # writes reports/R3/*.json
    python scripts/run_literature_models.py --seeds 3  # quick check

1. MJF (Hoff-Arbib minimum-jerk feedback + efference-copy predictor) and SIMC P in
   the five benchmark scenarios (same evaluation routine as the benchmark).
2. Robustness in S1: slower joint servo (wn = 5 rad/s) and a delay estimate scaled
   by 0.5 or 2 for every delay-aware law (HDA, governor, MJF, SIMC).
3. Hanging-to-shelf reach: settling, overshoot, final error, log dimensionless jerk
   (LDLJ) and peak-speed fraction for seven controllers.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import robosimu.benchmark as bm  # noqa: E402
from robosimu.cli import _initial_q0, _target  # noqa: E402
from robosimu.controllers import make_controller  # noqa: E402
from robosimu.literature import ldlj, peak_speed_fraction  # noqa: E402
from robosimu.model import load_model, load_postures  # noqa: E402
from robosimu.simulator import SimConfig, simulate_reach  # noqa: E402

MODEL = ROOT / "models" / "human_arm.json"


def _row(r):
    keys = ("final_error_mm_mean", "final_error_mm_sd", "overshoot_pct_mean", "overshoot_pct_sd",
            "settled_rate_pct", "settling_time_s_mean", "fitts_tp_bps_mean")
    return {k: r[k] for k in keys}


def literature_rows(model, q0, seeds):
    out = []
    for sc in bm.BENCHMARK_SCENARIOS:
        for c in ("mjf", "simc"):
            r = bm._evaluate_run(model, q0, sc, c, c, sc.vision_mode, True, sc.waist_sync, seeds)
            out.append(dict(scenario=sc.id, controller=c, **_row(r)))
            print(out[-1], flush=True)
    return out


def robustness_rows(model, q0, seeds):
    sc = {s.id: s for s in bm.BENCHMARK_SCENARIOS}["S1_nominal_binocular"]
    conds = {"nominal": (None, 1.0), "servo_wn5": (5.0, 1.0), "delay_x0.5": (None, 0.5), "delay_x2": (None, 2.0)}
    orig_mc, orig_cfg = bm.make_controller, bm.SimConfig
    out = []
    try:
        for name, (wn, scale) in conds.items():
            def mc(cname, scale=scale, **kw):
                c = orig_mc(cname, **kw)
                if hasattr(c, "set_delay"):
                    f = c.set_delay
                    c.set_delay = lambda d, f=f: f(d * scale)
                    c.set_delay(kw.get("delay", 0.06))
                return c

            def cfg(wn=wn, **kw):
                if wn is not None:
                    kw["wn"] = wn
                return orig_cfg(**kw)

            bm.make_controller, bm.SimConfig = mc, cfg
            for c in ("hdap", "governor", "mjf", "simc"):
                r = bm._evaluate_run(model, q0, sc, c, c, "binocular", True, False, seeds)
                out.append(dict(condition=name, controller=c, **_row(r)))
                print(out[-1], flush=True)
    finally:
        bm.make_controller, bm.SimConfig = orig_mc, orig_cfg
    return out


def smoothness_rows(model, seeds):
    args = SimpleNamespace(model=str(MODEL), posture="hanging_natural", q0=None, target="0.45 0.0 1.10")
    q0 = _initial_q0(args, model)
    tgt = _target(args, model, q0)
    out = {}
    for ctrl in ("hdap", "hlsl", "governor", "mjf", "simc", "pid", "fixed"):
        rows = []
        for seed in seeds:
            c = make_controller(ctrl, delay=0.06, fps=100.0, control_dt=0.01, eps=0.004, vmax=0.6)
            cfg = SimConfig(duration=4.0, delay=0.06, seed=seed, eps=0.004, noise=0.0005, wn=12.0, zeta=1.0,
                            max_qd=1.5, max_qdd=5.0, singularity_avoidance=True)
            r = simulate_reach(model, q0, tgt, c, cfg)
            t, p = np.asarray(r.t), np.asarray(r.p)
            rows.append(dict(ts=float(r.metrics["settling_time_s"]), os=float(r.metrics["overshoot_pct"]),
                             ef_mm=1000 * float(r.metrics["final_error_m"]), ldlj=ldlj(t, p),
                             peak_fraction=peak_speed_fraction(t, p)))
        out[ctrl] = {k: [float(np.nanmean([x[k] for x in rows])), float(np.nanstd([x[k] for x in rows], ddof=1))]
                     for k in rows[0]}
        out[ctrl]["settled"] = int(sum(np.isfinite(x["ts"]) for x in rows))
        print(ctrl, out[ctrl], flush=True)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--out", default=str(ROOT / "reports" / "R3"))
    a = ap.parse_args()
    seeds = tuple(range(a.seeds))
    model = load_model(str(MODEL))
    q0 = np.radians(load_postures(str(MODEL)).get("retracted_compact"))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "literature_models.json").write_text(json.dumps(literature_rows(model, q0, seeds), indent=1))
    (out / "robustness_S1.json").write_text(json.dumps(robustness_rows(model, q0, seeds), indent=1))
    (out / "shelf_smoothness.json").write_text(json.dumps(smoothness_rows(model, seeds), indent=1))


if __name__ == "__main__":
    main()
