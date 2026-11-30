"""Reproduce the vision-mode comparison on scenario S4 (Section 4.4).

Evaluates HDA on S4_monocular_parallax across binocular, mono_left, mono_right,
and mono_static_left over 5 seeds (0..4) and 10 seeds (0..9), writing
reports/R2/s4_vision_modes.json.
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


def main() -> None:
    mp = str(ROOT / "models" / "human_arm.json")
    m = load_model(mp)
    q0 = np.radians(load_postures(mp)["retracted_compact"])
    sc = {s.id: s for s in bm.BENCHMARK_SCENARIOS}["S4_monocular_parallax"]
    out = {}
    for n in (5, 10):
        out[f"seeds_{n}"] = {}
        for vm in ("binocular", "mono_left", "mono_right", "mono_static_left"):
            r = bm._evaluate_run(m, q0, sc, "hdap", "hdap", vm, True, False, tuple(range(n)))
            # sample SD (ddof=1) as well as benchmark's ddof=0 SD
            out[f"seeds_{n}"][vm] = {
                "ef_mean_mm": r["final_error_mm_mean"],
                "ef_sd_pop_mm": r["final_error_mm_sd"],
                "ef_ci95_mm": [r.get("final_error_mm_ci_lo"), r.get("final_error_mm_ci_hi")],
                "overshoot_pct": r["overshoot_pct_mean"],
                "ts_s": r["settling_time_s_mean"],
                "settled_pct": r["settled_rate_pct"],
            }
            print(n, vm, out[f"seeds_{n}"][vm], flush=True)
    p = ROOT / "reports" / "R2" / "s4_vision_modes.json"
    p.write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
