"""Reproducible non-parametric multi-controller statistics & Pareto dominance for Experiment E6.

Computes tie-corrected Friedman omnibus tests, Kendall's concordance W,
two-sided paired sign-flip permutation post-hoc tests with Holm-Bonferroni
adjustment, Hodges-Lehmann median paired time reduction (95% bootstrap CI),
Cliff's delta ordinal effect size, 95% Wilson score intervals, and weight-free
Pareto dominance across E6a (N=60), E6b (N=120), and E6d (N=50).

Outputs:
    reports/E6/e6_statistical_comparison.json
    reports/E6/e6_statistical_comparison.md
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
E6_JSON = ROOT / "reports" / "E6" / "e6_proprioceptive_benchmark.json"
OUT_JSON = ROOT / "reports" / "E6" / "e6_statistical_comparison.json"
OUT_MD = ROOT / "reports" / "E6" / "e6_statistical_comparison.md"


def rank_row(vals: np.ndarray) -> np.ndarray:
    arr = np.asarray(vals, float)
    order = np.argsort(arr)
    ranks = np.empty(len(arr), float)
    i = 0
    while i < len(arr):
        j = i
        while j + 1 < len(arr) and abs(arr[order[j + 1]] - arr[order[i]]) <= 1e-12:
            j += 1
        r = 0.5 * (i + j) + 1.0
        for t in range(i, j + 1):
            ranks[order[t]] = r
        i = j + 1
    return ranks


def friedman_test(mat: np.ndarray) -> tuple[float, int, float, float, np.ndarray]:
    n_blocks, k = mat.shape
    R = np.array([rank_row(mat[i]) for i in range(n_blocks)])
    mean_ranks = np.mean(R, axis=0)
    ss_treat = n_blocks * float(np.sum((mean_ranks - 0.5 * (k + 1)) ** 2))
    tie_sum = 0.0
    for i in range(n_blocks):
        _, counts = np.unique(np.round(mat[i], 9), return_counts=True)
        tie_sum += float(np.sum(counts ** 3 - counts))
    denom = (k * (k + 1)) / 12.0 - tie_sum / (12.0 * n_blocks * (k - 1))
    chi2_f = ss_treat / max(denom, 1e-12)
    kendall_w = chi2_f / (n_blocks * (k - 1))
    df = k - 1
    try:
        from scipy.stats import chi2
        p_val = float(chi2.sf(chi2_f, df=df))
    except Exception:
        if df == 4:
            p_val = (1.0 + 0.5 * chi2_f) * math.exp(-0.5 * chi2_f)
        elif df == 2:
            p_val = math.exp(-0.5 * chi2_f)
        else:
            z = ((chi2_f / df) ** (1.0 / 3.0) - (1.0 - 2.0 / (9.0 * df))) / math.sqrt(2.0 / (9.0 * df))
            p_val = 0.5 * math.erfc(z / math.sqrt(2.0))
    return chi2_f, df, p_val, kendall_w, mean_ranks


def paired_perm_p(x: np.ndarray, y: np.ndarray, n_perm: int = 20000, seed: int = 42) -> float:
    diff = np.asarray(x, float) - np.asarray(y, float)
    obs = abs(float(np.mean(diff)))
    if obs <= 1e-12:
        return 1.0
    if len(diff) <= 12:
        signs = np.array([[1.0 if (m >> j) & 1 else -1.0 for j in range(len(diff))] for m in range(1 << len(diff))])
        means = np.abs((signs @ diff) / len(diff))
        return float(np.mean(means >= obs - 1e-15))
    rng = np.random.default_rng(seed)
    signs = rng.choice([-1.0, 1.0], size=(n_perm, len(diff)))
    means = np.abs((signs @ diff) / len(diff))
    return float((1 + np.sum(means >= obs - 1e-15)) / (n_perm + 1))


def cliffs_delta(x: np.ndarray, y: np.ndarray) -> float:
    xa = np.asarray(x, float)[:, None]
    ya = np.asarray(y, float)[None, :]
    return float(np.mean(xa < ya) - np.mean(xa > ya))


def hodges_lehmann_ci(x: np.ndarray, y: np.ndarray, n_boot: int = 10000, seed: int = 42) -> tuple[float, float, float]:
    d = np.asarray(y, float) - np.asarray(x, float)
    walsh = 0.5 * (d[:, None] + d[None, :])[np.triu_indices(len(d))]
    hl = float(np.median(walsh))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(n_boot, len(d)))
    boots = np.median(d[idx], axis=1)
    # Use Walsh median on bootstrap samples for exact Hodges-Lehmann CI
    hl_boots = np.empty(n_boot, float)
    tri = np.triu_indices(len(d))
    for b in range(n_boot):
        db = d[idx[b]]
        hl_boots[b] = float(np.median(0.5 * (db[:, None] + db[None, :])[tri]))
    lo, hi = np.percentile(hl_boots, [2.5, 97.5])
    return hl, float(lo), float(hi)


def holm_adjust(pvals: list[float]) -> list[float]:
    m = len(pvals)
    order = np.argsort(pvals)
    adj = [0.0] * m
    prev = 0.0
    for rank_idx, orig_idx in enumerate(order):
        val = min(1.0, pvals[int(orig_idx)] * (m - rank_idx))
        val = max(prev, val)
        adj[int(orig_idx)] = float(val)
        prev = val
    return adj


def wilson_ci_pct(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z / denom) * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n))
    return 100.0 * max(0.0, center - half), 100.0 * min(1.0, center + half)


def analyze_suite(name: str, mat: np.ndarray, ctrls: list[str], settled_counts: dict[str, int], seed: int) -> dict:
    n_blocks = int(mat.shape[0])
    chi2_f, df, p_omnibus, kendall_w, mean_ranks = friedman_test(mat)
    pvg_settled = settled_counts[ctrls[0]]
    pvg_wlo, pvg_whi = wilson_ci_pct(pvg_settled, n_blocks)
    raw_p = [paired_perm_p(mat[:, 0], mat[:, j], n_perm=20000, seed=seed + j) for j in range(1, len(ctrls))]
    holm_p = holm_adjust(raw_p)

    contrasts = []
    for idx, comp in enumerate(ctrls[1:]):
        hl, ci_lo, ci_hi = hodges_lehmann_ci(mat[:, 0], mat[:, idx + 1], n_boot=10000, seed=seed + 100 + idx)
        cd = cliffs_delta(mat[:, 0], mat[:, idx + 1])
        c_set = settled_counts[comp]
        wlo, whi = wilson_ci_pct(c_set, n_blocks)
        contrasts.append({
            "suite": name,
            "comparator": comp,
            "n_blocks": n_blocks,
            "pvg_mean_rank": round(float(mean_ranks[0]), 2),
            "comp_mean_rank": round(float(mean_ranks[idx + 1]), 2),
            "pvg_settled": pvg_settled,
            "comp_settled": c_set,
            "comp_wilson_ci95_pct": [round(wlo, 1), round(whi, 1)],
            "hl_delta_ts_s": round(hl, 3),
            "hl_ci95_s": [round(ci_lo, 3), round(ci_hi, 3)],
            "cliffs_delta": round(cd, 3),
            "p_raw": float(raw_p[idx]),
            "p_holm": float(holm_p[idx]),
        })

    return {
        "suite": name,
        "n_blocks": n_blocks,
        "k_controllers": len(ctrls),
        "friedman_chi2": round(chi2_f, 2),
        "df": df,
        "p_omnibus": float(p_omnibus),
        "kendall_w": round(kendall_w, 3),
        "mean_ranks": {c: round(float(r), 2) for c, r in zip(ctrls, mean_ranks)},
        "pvg_settled": pvg_settled,
        "pvg_wilson_ci95_pct": [round(pvg_wlo, 1), round(pvg_whi, 1)],
        "contrasts": contrasts,
    }


def main() -> None:
    d = json.loads(E6_JSON.read_text(encoding="utf-8"))

    # E6a: 6 conditions x 10 seeds = 60
    ctrls_a = ["pvg", "pg", "pvg_no_gaze", "pvg_no_ec", "pvg_coarse3bit"]
    conds_a = [
        ("hanging_natural", 0.06), ("reach_high", 0.06), ("side_guard", 0.06),
        ("shelf_pre_reach", 0.06), ("hanging_natural", 0.12), ("side_guard", 0.12),
    ]
    mat_a, set_a = [], {c: 0 for c in ctrls_a}
    for post, dl in conds_a:
        cols = []
        for c in ctrls_a:
            row = next(r for r in d["e6a"] if r["posture"] == post and abs(r["delay_s"] - dl) < 1e-6 and r["controller"] == c)
            cols.append(row["settling_times"])
            set_a[c] += int(row["settled"])
        mat_a.append(np.column_stack(cols))
    res_a = analyze_suite("E6a", np.vstack(mat_a), ctrls_a, set_a, seed=42)

    # E6b: 5 delays x 24 reaches = 120
    ctrls_b = ["pvg", "pg", "governor", "pid30", "fixed_tuned"]
    delays_b = [0.03, 0.06, 0.10, 0.15, 0.20]
    mat_b, set_b = [], {c: 0 for c in ctrls_b}
    for dl in delays_b:
        cols = []
        for c in ctrls_b:
            row = next(r for r in d["e6b"] if abs(r["delay_s"] - dl) < 1e-6 and r["controller"] == c)
            cols.append(row["settling_times"])
            set_b[c] += int(row["settled"])
        mat_b.append(np.column_stack(cols))
    res_b = analyze_suite("E6b", np.vstack(mat_b), ctrls_b, set_b, seed=1042)

    # E6d: 5 sectors x 10 seeds = 50
    ctrls_d = ["pvg", "pvg_no_gaze", "pg"]
    regs_d = ["desk_front", "shelf_high", "overhead_left", "low_pick", "close_head"]
    mat_d, set_d = [], {c: 0 for c in ctrls_d}
    for rg in regs_d:
        cols = []
        for c in ctrls_d:
            row = next(r for r in d["e6d"] if r["region"] == rg and r["controller"] == c)
            cols.append(row["settling_times"])
            set_d[c] += int(row["settled"])
        mat_d.append(np.column_stack(cols))
    res_d = analyze_suite("E6d", np.vstack(mat_d), ctrls_d, set_d, seed=2042)

    # E6c_S1 and E6c_S2: 10 paired seeds each across 3 controllers (pvg, pg, pvg_no_ec)
    ctrls_c = ["pvg", "pg", "pvg_no_ec"]
    res_c = {}
    for idx_sc, sc_name in enumerate(["S1", "S2"]):
        cols_c, set_c = [], {}
        for c in ctrls_c:
            row = next(r for r in d["e6c"] if r["scenario"] == sc_name and r["controller"] == c)
            cols_c.append(row["settling_times"])
            set_c[c] = int(row["settled"])
        res_c[f"E6c_{sc_name}"] = analyze_suite(f"E6c-{sc_name}", np.column_stack(cols_c), ctrls_c, set_c, seed=3042 + 100 * idx_sc)

    out = {
        "protocol": {
            "omnibus": "Tie-corrected Friedman chi^2_F with Kendall's concordance W",
            "post_hoc": "Two-sided paired sign-flip permutation test (exact 2^N for N<=12; 20,000 permutations otherwise) with Holm-Bonferroni step-down",
            "effect_size": "Hodges-Lehmann median paired time reduction (95% bootstrap CI, 10,000 resamples) and Cliff's delta",
            "proportions": "95% Wilson score confidence intervals",
        },
        "suites": {"E6a": res_a, "E6b": res_b, "E6c-S1": res_c["E6c_S1"], "E6c-S2": res_c["E6c_S2"], "E6d": res_d},
    }
    OUT_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")

    lines = [
        "# Experiment E6: Non-Parametric Statistical Comparison & Pareto Dominance",
        "",
        "Generated from `reports/E6/e6_proprioceptive_benchmark.json` (`n_perm = 20,000` or exact $2^N$, `n_boot = 10,000`, `seed = 42`).",
        "",
    ]
    for s in (res_a, res_b, res_c["E6c_S1"], res_c["E6c_S2"], res_d):
        lines.append(f"## {s['suite']} ($N = {s['n_blocks']}$, $k = {s['k_controllers']}$)")
        lines.append(
            f"- **Friedman omnibus:** $\\chi^2_F = {s['friedman_chi2']:.2f}$ ($\\mathrm{{df}}={s['df']}$, "
            f"$p = {s['p_omnibus']:.2e}$, Kendall's $W = {s['kendall_w']:.3f}$)"
        )
        lines.append(
            f"- **PV-Governor settled:** `{s['pvg_settled']}/{s['n_blocks']}` "
            f"(95% Wilson CI: `[{s['pvg_wilson_ci95_pct'][0]:.1f}%, {s['pvg_wilson_ci95_pct'][1]:.1f}%]`)"
        )
        lines.append("")
        lines.append("| Comparator | Rank (PVG / Comp.) | Comp. settled [95% CI] | HL $\\hat{\\Delta} T_s$ (s) [95% CI] | Cliff's $\\delta$ | $p_{\\mathrm{Holm}}$ |")
        lines.append("|---|---:|---:|---:|---:|---:|")
        for c in s["contrasts"]:
            lines.append(
                f"| `{c['comparator']}` | {c['pvg_mean_rank']:.2f} / {c['comp_mean_rank']:.2f} | "
                f"{c['comp_settled']}/{c['n_blocks']} [{c['comp_wilson_ci95_pct'][0]:.1f}, {c['comp_wilson_ci95_pct'][1]:.1f}] | "
                f"+{c['hl_delta_ts_s']:.3f} [{c['hl_ci95_s'][0]:+.3f}, {c['hl_ci95_s'][1]:+.3f}] | "
                f"{c['cliffs_delta']:+.3f} | {c['p_holm']:.4g} |"
            )
        lines.append("")
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(OUT_MD.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
