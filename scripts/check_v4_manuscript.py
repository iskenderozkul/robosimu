"""Check that the numbers in the v4 manuscript (R4 markdown) match the repository reports.

    python scripts/check_v4_manuscript.py ../makale/manuscript/main_v4_stereo_looming.md

Checks Table 5 and 6 (reports/stereo_singularity.csv), Table 7 (reports/v4_shelf.json),
Table 8 (reports/academic_benchmark.json, reports/R3/literature_models.json, reports/R2/retune_p.json),
Table 10 (reports/R3/robustness_S1.json) and Table 11 (reports/R3/shelf_smoothness.json).
Prints every mismatch; exit code 1 if any.
"""
import csv
import collections
import json
import re
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "reports"
bad = []


def table(md, num):
    i = md.index(f"Table: Table {num}.")
    rows = []
    for line in md[i:].split("\n")[1:]:
        if not line.strip():
            if rows:
                break
            continue
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if set("".join(cells)) <= set("-: "):
            continue
        rows.append(cells)
    return rows[1:]


def num(x):
    m = re.search(r"-?\d+(\.\d+)?", x.replace("−", "-"))
    return float(m.group(0)) if m else None


def close(a, b, tol, what):
    if a is None or b is None or abs(a - b) > tol:
        bad.append(f"{what}: manuscript {a} vs report {b}")


def main(md_path):
    md = Path(md_path).read_text(encoding="utf-8")
    # Table 8
    rows = {(r["scenario_id"][:2], r["controller"]): r for r in json.load(open(R / "academic_benchmark.json"))["rows"]}
    lit = {(r["scenario"][:2], r["controller"]): r for r in json.load(open(R / "R3" / "literature_models.json"))}
    # Accept both legacy and 3-group taxonomy labels in Tables 5-11
    name = {"HDA": "hdap", "HDA (var.)": "hdap", "HLSL": "hlsl", "HLSL (var.)": "hlsl",
            "Governor (step onset)": "governor", "Oracle 1/e governor (var.)": "governor",
            "Smith predictor": "smith", "PID": "pid", "LQR": "lqr", "Fixed gain ($k$ = 10)": "fixed",
            "HDA, uniform DLS": "hdap_plain_dls", "HLSL = governor": "hlsl", "HLSL = oracle 1/e": "hlsl",
            "HDA, neck translation": "hdap", "HDA, static head (abl.)": "hdap_mono_static",
            "HDA, trunk rotation": "hdap", "HDA, no trunk rotation (abl.)": "hdap_no_waist",
            "MJF (literature)": "mjf", "SIMC P (literature)": "simc",
            "MJF (baseline)": "mjf", "SIMC P (baseline)": "simc"}
    sc = None
    for c in table(md, 8):
        sc = c[0] or sc
        if c[1].startswith("P\\*"):
            continue
        key = (sc, name[c[1]])
        r = lit.get(key) or rows[key]
        close(num(c[2]), round(r["final_error_mm_mean"], 2), 0.06, f"T8 {key} e_f")
        close(num(c[3]), round(r["overshoot_pct_mean"], 2), 0.006, f"T8 {key} overshoot")
        close(num(c[4].split("/")[0]), round(r["settled_rate_pct"] / 10), 0, f"T8 {key} settled")
        if c[5] != "—":
            close(num(c[5]), round(r["settling_time_s_mean"], 2), 0.006, f"T8 {key} Ts")
        close(num(c[6]), round(r["fitts_tp_bps_mean"], 2), 0.006, f"T8 {key} TP")
    # Table 9 / P*
    rp = {(r["scenario"][:2], r["k"]): r for r in json.load(open(R / "R2" / "retune_p.json"))}
    for c in table(md, 9):
        s = "S" + re.search(r"S(\d)", c[0]).group(1)
        r = rp[(s, float(c[1]))]
        close(num(c[2].split("/")[0]), round(r["ts"], 2), 0.006, f"T9 {s} Ts")
        close(num(c[3].split("/")[0]), round(r["os"], 2), 0.006, f"T9 {s} overshoot")
    # Table 10
    rb = {(r["condition"], r["controller"]): r for r in json.load(open(R / "R3" / "robustness_S1.json"))}
    cond = {"Nominal": "nominal", "Slow servo": "servo_wn5", "Delay estimate × 0.5": "delay_x0.5", "Delay estimate × 2": "delay_x2"}
    cn = {"HDA": "hdap", "Governor": "governor", "MJF": "mjf", "SIMC P": "simc"}
    cur = None
    for c in table(md, 10):
        if c[0]:
            cur = next(v for k, v in cond.items() if c[0].startswith(k))
        r = rb[(cur, cn[c[1]])]
        close(num(c[2].split("/")[0]), round(r["settled_rate_pct"] / 10), 0, f"T10 {cur} {c[1]} settled")
        close(num(c[3]), round(r["overshoot_pct_mean"], 2), 0.006, f"T10 {cur} {c[1]} overshoot")
        close(num(c[4]), round(r["final_error_mm_mean"], 2), 0.006, f"T10 {cur} {c[1]} e_f")
    # Table 11
    sm = json.load(open(R / "R3" / "shelf_smoothness.json"))
    cn11 = {"HDA": "hdap", "HLSL": "hlsl", "Governor (step onset)": "governor", "MJF (literature)": "mjf",
            "SIMC P (literature)": "simc", "PID": "pid", "Fixed gain": "fixed"}
    for c in table(md, 11):
        r = sm[cn11[c[0]]]
        close(num(c[1]), r["ts"][0], 0.006, f"T11 {c[0]} Ts")
        close(num(c[4]), round(r["ldlj"][0], 1), 0.06, f"T11 {c[0]} LDLJ")
        close(num(c[5]), round(r["peak_fraction"][0], 2), 0.006, f"T11 {c[0]} peak fraction")
    # Table 7
    sh = {(r["controller"], round(r["delay_s"] * 1000)): r for r in json.load(open(R / "v4_shelf.json"))}
    nm7 = {"HDA": "hdap", "HLSL": "hlsl", "Step-onset governor": "governor"}
    for c in table(md, 7):
        r = sh[(nm7[c[0]], int(num(c[1])))]
        close(num(c[2]), r["settling_time_s"][0], 0.006, f"T7 {c[0]} Ts")
        close(num(c[3]), round(r["overshoot_pct"][0], 2), 0.006, f"T7 {c[0]} overshoot")
    # Tables 5 and 6
    g = collections.defaultdict(list)
    for x in csv.DictReader(open(R / "stereo_singularity.csv")):
        g[(x["experiment"], x["baseline_mm"], x["disp_noise_px"], x["controller"], x["sing_mode"])].append(x)
    nm5 = {"HLSL": "hlsl", "Step-onset governor": "governor_per_axis", "PID": "pid", "Fixed gain": "fixed", "LQR": "lqr"}
    for c in table(md, 5):
        v = g[("stereo_sweep", "65", c[0], nm5[c[1]], "human_wdls")]
        close(num(c[3]), round(st.mean(float(a["overshoot_pct"]) for a in v), 2), 0.006, f"T5 {c[0]} {c[1]} overshoot")
        close(num(c[5]), round(st.mean(float(a["onset_accel_mps2"]) for a in v), 2), 0.006, f"T5 {c[0]} {c[1]} onset")
    nm6 = {"HLSL": "hlsl", "PID": "pid", "Fixed gain": "fixed", "LQR": "lqr"}
    for c in table(md, 6):
        mode = "human_wdls" if c[0].startswith("Weighted") else "plain_dls"
        v = g[("singularity_reach", "65", "0.35", nm6[c[1]], mode)]
        close(num(c[4]), round(st.mean(float(a["peak_torque_nm"]) for a in v), 1), 0.06, f"T6 {mode} {c[1]} torque")
    # S4 inline 10-seed vision-mode check
    s4v_path = R / "R2" / "s4_vision_modes.json"
    if s4v_path.exists():
        s4v = json.loads(s4v_path.read_text(encoding="utf-8"))["seeds_10"]
        for k, expected in [("binocular", "0.59 ± 0.30"), ("mono_left", "1.77 ± 0.53"),
                            ("mono_right", "2.17 ± 0.39"), ("mono_static_left", "171.24 ± 0.78")]:
            got = f"{s4v[k]['ef_mean_mm']:.2f} ± {s4v[k]['ef_sd_pop_mm']:.2f}"
            if got != expected or expected not in md:
                bad.append(f"S4 vision mode {k}: report {got} vs expected {expected}")
    # Table 12 & Table 13 (E6 PV-Governor benchmark)
    e6_path = R / "E6" / "e6_proprioceptive_benchmark.json"
    if e6_path.exists() and "Table: Table 12." in md:
        e6 = json.loads(e6_path.read_text(encoding="utf-8"))
        e6a = {(r["posture"], round(r["delay_s"], 3), r["controller"]): r for r in e6["e6a"]}
        cn12 = {
            "PV-Governor (proposed)": "pvg",
            "Visual-only 1/e (abl.)": "pg",
            "No gaze bias (abl.)": "pvg_no_gaze",
            "No efference copy (abl.)": "pvg_no_ec",
            "Degraded 3-bit deadzone (abl.)": "pvg_coarse3bit",
        }
        cur_p, cur_d = None, None
        for c in table(md, 12):
            if c[0]:
                cur_p = c[0].strip().strip("`")
            if c[1]:
                cur_d = round(num(c[1]) / 1000.0, 3)
            r = e6a[(cur_p, cur_d, cn12[c[2]])]
            close(num(c[3].split("/")[0]), r["fov_acquired"], 0, f"T12 {cur_p} {cur_d} {c[2]} fov")
            if c[4] != "—":
                close(num(c[4]), round(r["time_to_fov_s_mean"], 2), 0.01, f"T12 {cur_p} {cur_d} {c[2]} T_fov")
            close(num(c[5].split("/")[0]), r["settled"], 0, f"T12 {cur_p} {cur_d} {c[2]} settled")
            close(num(c[6]), round(r["settling_time_s_mean"], 2), 0.01, f"T12 {cur_p} {cur_d} {c[2]} Ts")
            close(num(c[7]), round(r["overshoot_pct_mean"], 2), 0.01, f"T12 {cur_p} {cur_d} {c[2]} OS")
            close(num(c[8]), round(r["final_error_mm_mean"], 2), 0.02, f"T12 {cur_p} {cur_d} {c[2]} ef")
    if e6_path.exists() and "Table: Table 13." in md:
        e6 = json.loads(e6_path.read_text(encoding="utf-8"))
        e6b = {(round(r["delay_s"], 3), r["controller"]): r for r in e6["e6b"]}
        cn13 = {
            "PV-Governor (proposed)": "pvg",
            "Visual-only 1/e (abl.)": "pg",
            "Oracle 1/e (var.)": "governor",
            "PID @30 ms (base.)": "pid30",
            "Retuned P* k=1.5 (base.)": "fixed_tuned",
        }
        cur_d = None
        for c in table(md, 13):
            if c[0]:
                cur_d = round(num(c[0]) / 1000.0, 3)
            r = e6b[(cur_d, cn13[c[1]])]
            close(num(c[2].split("/")[0]), r["settled"], 0, f"T13 {cur_d} {c[1]} settled")
            close(num(c[3]), round(r["settling_time_s_mean"], 2), 0.01, f"T13 {cur_d} {c[1]} Ts")
            close(num(c[4]), round(r["overshoot_pct_max"], 2), 0.01, f"T13 {cur_d} {c[1]} maxOS")
            close(num(c[5]), round(r["final_error_mm_mean"], 2), 0.02, f"T13 {cur_d} {c[1]} ef")
    # Table 14 (E6c human-scale S1/S2 summary)
    if e6_path.exists() and "Table: Table 14." in md:
        e6 = json.loads(e6_path.read_text(encoding="utf-8"))
        e6c = {(r["scenario"], r["controller"]): r for r in e6["e6c"]}
        cn14c = {
            "PV-Governor (proposed)": "pvg",
            "Visual-only 1/e (abl.)": "pg",
            "No efference copy (abl.)": "pvg_no_ec",
        }
        for c in table(md, 14):
            if c[1] not in cn14c:
                continue
            sc = c[0].strip().split()[0]
            r = e6c[(sc, cn14c[c[1]])]
            close(num(c[2].split("/")[0]), r["settled"], 0, f"T14 {sc} {c[1]} settled")
            close(num(c[3].split("±")[0]), r["settling_time_s_mean"], 0.01, f"T14 {sc} {c[1]} Ts")
            close(num(c[4].split("±")[0]), r["overshoot_pct_mean"], 0.01, f"T14 {sc} {c[1]} OS")
            close(num(c[5].split("±")[0]), r["final_error_mm_mean"], 0.02, f"T14 {sc} {c[1]} ef")
    # Table 15 (E6 non-parametric statistical comparison)
    e6s_path = R / "E6" / "e6_statistical_comparison.json"
    if e6s_path.exists() and "Table: Table 15." in md:
        e6s = json.loads(e6s_path.read_text(encoding="utf-8"))["suites"]
        cn15s = {
            "Visual-only 1/e": "pg",
            "No gaze bias": "pvg_no_gaze",
            "No efference copy": "pvg_no_ec",
            "Degraded 3-bit": "pvg_coarse3bit",
            "Oracle 1/e (var.)": "governor",
            "PID @30 ms (base.)": "pid30",
            "Retuned P* (base.)": "fixed_tuned",
        }
        cur_s = None
        for c in table(md, 15):
            if c[0]:
                cur_s = c[0].strip().split()[0]
            comp_key = cn15s[c[1]]
            row = next(r for r in e6s[cur_s]["contrasts"] if r["comparator"] == comp_key)
            rk_parts = [num(x) for x in c[2].split("/")]
            close(rk_parts[0], row["pvg_mean_rank"], 0.02, f"T15 {cur_s} {comp_key} pvg_rank")
            close(rk_parts[1], row["comp_mean_rank"], 0.02, f"T15 {cur_s} {comp_key} comp_rank")
            close(num(c[3].split("/")[0]), row["comp_settled"], 0, f"T15 {cur_s} {comp_key} comp_settled")
            close(num(c[4].split("[")[0]), row["hl_delta_ts_s"], 0.005, f"T15 {cur_s} {comp_key} HL_dTs")
            close(num(c[5]), row["cliffs_delta"], 0.005, f"T15 {cur_s} {comp_key} cliffs_delta")
    # Table 16 (E6f unreachable-boundary ablation)
    e6f_path = R / "E6" / "e6f_boundary_ablation.json"
    if e6f_path.exists() and "Table: Table 16." in md:
        e6f = {(r["target"], r["controller"]): r for r in json.loads(e6f_path.read_text(encoding="utf-8"))["rows"]}
        cn16 = {
            "PV-Governor (proposed)": "pvg",
            "Projection only (no arrest)": "pvg_proj_only",
            "Unprojected + unarrested PVG": "pvg_unproj",
            "Visual-only 1/e (abl.)": "pg",
        }
        cur_t = None
        for c in table(md, 16):
            if c[0]:
                cur_t = c[0].strip().strip("`")
            r = e6f[(cur_t, cn16[c[1]])]
            close(num(c[2].split("/")[0]), r["fov_acquired"], 0, f"T16 {cur_t} {c[1]} fov")
            close(num(c[3].split("/")[0]), r["arrested_count"], 0, f"T16 {cur_t} {c[1]} arrest")
            close(num(c[4].split("±")[0]), r["final_error_mm_mean"], 0.02, f"T16 {cur_t} {c[1]} ef")
            close(num(c[5]), r["tail_max_qd_rads_mean"], 0.0005, f"T16 {cur_t} {c[1]} tail_qd")
            close(num(c[6]), r["tail_drift_mm_mean"], 0.02, f"T16 {cur_t} {c[1]} tail_drift")
    # Prose consistency checks
    if "non-synthetic" in md.lower():
        bad.append("Prose check: 'non-synthetic' should be replaced by 'physically motivated, simulation-evaluated'")
    if "across five sub-studies" in md.lower():
        bad.append("Prose check: E6 now has six sub-studies (E6a-E6f)")
    if "1.38" in md and "1.57" in md and ("1.38–1.57" in md or "1.38\\text{--}1.57" in md):
        bad.append("Prose check: stale E6c 1.38–1.57 s found; canonical is 1.30–1.49 s")

    print("checked; mismatches:", len(bad))
    for b in bad:
        print("  ", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
