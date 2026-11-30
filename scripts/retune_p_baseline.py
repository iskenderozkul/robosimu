"""Per-scenario grid retuning of the fixed-gain (P) baseline on the human arm (manuscript R2, Table 9).

For each scenario and gain k the 10 benchmark seeds are run with the benchmark's own
evaluation routine.  The selected gain P* is the one with the shortest mean settling
time among gains with 10/10 settled runs and mean overshoot <= 1 %.  Because the
selection uses the evaluation seeds, P* is an optimistic upper bound for a hand-tuned
fixed gain.

    python scripts/retune_p_baseline.py            # writes reports/R2/retune_p.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import robosimu.benchmark as bm  # noqa: E402
from robosimu.model import load_model, load_postures  # noqa: E402

GAINS = (1.5, 2.5, 3.5, 5.0, 7.0, 10.0)
SCENARIOS = ("S1_nominal_binocular", "S2_high_latency_120ms", "S5_lateral_waist_sync")

_orig = bm.make_controller
_K = {"k": None}


def _patched(name, **kw):
    if _K["k"] is not None:
        kw["k"] = _K["k"]
    return _orig(name, **kw)


def main() -> None:
    bm.make_controller = _patched
    model_path = ROOT / "models" / "human_arm.json"
    model = load_model(str(model_path))
    q0 = np.radians(load_postures(str(model_path)).get("retracted_compact"))
    scs = {s.id: s for s in bm.BENCHMARK_SCENARIOS}
    rows = []
    for sid in SCENARIOS:
        sc = scs[sid]
        for k in GAINS:
            _K["k"] = k
            r = bm._evaluate_run(model, q0, sc, "fixed", "fixed", "binocular", True,
                                 sid.startswith("S5"), tuple(range(10)))
            row = dict(scenario=sid, k=k, ef_mm=r["final_error_mm_mean"], ef_sd=r["final_error_mm_sd"],
                       overshoot_pct=r["overshoot_pct_mean"], ts_s=r["settling_time_s_mean"],
                       settled_pct=r["settled_rate_pct"], tp_bps=r["fitts_tp_bps_mean"])
            print(row, flush=True)
            rows.append(row)
    out = ROOT / "reports" / "R2"
    out.mkdir(parents=True, exist_ok=True)
    (out / "retune_p.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
