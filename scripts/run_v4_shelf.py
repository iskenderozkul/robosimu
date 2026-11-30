"""Reproduce the hanging-to-shelf reach table of the v4 manuscript (Sec. 3.5).

Runs the CLI ``simulate`` command for each controller / delay over 10 noise
seeds and writes reports/v4_shelf.md and reports/v4_shelf.json.

    python scripts/run_v4_shelf.py
"""
from __future__ import annotations

import json
import statistics as st
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = [("hdap", 0.06), ("hlsl", 0.06), ("governor", 0.06), ("hdap", 0.12)]
SEEDS = range(10)
KEYS = ["settling_time_s", "overshoot_pct", "final_error_m", "peak_torque_nm",
        "min_manipulability"]


def run(ctrl: str, delay: float, seed: int) -> dict:
    cmd = [sys.executable, "-m", "robosimu.cli", "simulate", "models/human_arm.json",
           "--controller", ctrl, "--posture", "hanging_natural",
           "--target", "0.45 0.0 1.10", "--delay", str(delay), "--duration", "4",
           "--singularity-safe", "--seed", str(seed)]
    out = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True).stdout
    return json.loads(out[out.index("{"): out.rindex("}") + 1])


def main() -> None:
    rows = []
    for ctrl, delay in CASES:
        res = [run(ctrl, delay, s) for s in SEEDS]
        row = {"controller": ctrl, "delay_s": delay, "n": len(res)}
        for k in KEYS:
            vals = [float(r[k]) for r in res if r.get(k) is not None]
            row[k] = (st.mean(vals), st.stdev(vals) if len(vals) > 1 else 0.0)
        rows.append(row)
        print(row, flush=True)
    (ROOT / "reports" / "v4_shelf.json").write_text(json.dumps(rows, indent=2))
    lines = ["# Hanging-to-shelf reach (human_arm.json, hanging_natural -> [0.45, 0, 1.10] m)",
             "", "10 noise seeds (0-9), mean ± SD, eps = 4 mm, singularity-aware routing.", "",
             "| Controller | delay (ms) | T_s (s) | Overshoot (%) | Final error (mm) | Peak torque (Nm) |",
             "|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(
            f"| {r['controller']} | {r['delay_s']*1000:.0f} | "
            f"{r['settling_time_s'][0]:.2f} ± {r['settling_time_s'][1]:.2f} | "
            f"{r['overshoot_pct'][0]:.2f} ± {r['overshoot_pct'][1]:.2f} | "
            f"{r['final_error_m'][0]*1000:.1f} ± {r['final_error_m'][1]*1000:.1f} | "
            f"{r['peak_torque_nm'][0]:.1f} ± {r['peak_torque_nm'][1]:.1f} |")
    (ROOT / "reports" / "v4_shelf.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
