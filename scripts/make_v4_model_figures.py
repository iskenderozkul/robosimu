"""Model schematic figures and exact chart data export for the v4 manuscript.

Generates:
  - figures/v4/fig1_body_geometry_{en,tr}.png  (body/stereo-head geometry, overlap-free, Times New Roman)
  - figures/v4/fig2_stereo_top_{en,tr}.png     (panels a-c of Fig. 2: pinhole model + L/R retinas)
  - figures/v4/fig2_stereo_model.png           (full composite PNG fallback for Markdown viewers)
  - figures/v4/fig5_shelf_snapshots_{en,tr}.png (3 side-view snapshots of E3 shelf reach, overlap-free)
  - figures/v4/chart_data_v4.json              (exact simulator & CSV series for native Word charts Figs. 2d-e, 3a-c, 4a-b)
"""
from __future__ import annotations

import collections
import csv
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Polygon, Rectangle

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import robosimu.benchmark as bm  # noqa: E402
from robosimu.cli import _initial_q0, _target  # noqa: E402
from robosimu.controllers import make_controller  # noqa: E402
from robosimu.kinematics import forward_kinematics  # noqa: E402
from robosimu.model import load_model, load_postures  # noqa: E402
from robosimu.simulator import SimConfig, simulate_reach  # noqa: E402
from robosimu.stereo import StereoCameraConfig, StereoCameraRig  # noqa: E402

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "font.size": 8.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.linewidth": 0.8,
    "axes.edgecolor": "#555555",
    "savefig.dpi": 300,
    "legend.frameon": False,
    "axes.grid": False,
})

BLUE, ORANGE, INK, GREY = "#257de0", "#f47230", "#222222", "#9a9a9a"
DBLUE, DORANGE = "#1b64be", "#b8541f"
LINK = ["#34445a", "#5b7392", "#8ea6c2"]
BODY = dict(fc="#efedE8", ec="#c9c4bb", lw=0.8, zorder=0)

TXT = {
    "en": {
        "L_eye": "L eye", "R_eye": "R eye", "target": "target", "hand": "hand",
        "sh_top": "shoulder (j1 vertical,\nj2 flexion)", "sagittal": "sagittal plane",
        "xlab_top": "x (m), forward", "ylab_top": "y (m), subject's left",
        "t_a": "(a) Top view: lines of sight of both eyes",
        "fov": "field of view (vertical 50°)", "opt_ax": "optical axis",
        "sh_side": "shoulder (j1, j2)", "elbow": "elbow (j3)", "wrist": "wrist (j4, j5)",
        "hand_j6": "hand (j6)",
        "depth_box": "depth along optical axis\nat $t$ = {tm:.2f} s:\n$Z_g$ = {zg:.2f} m (hand)\n$Z_t$ = {zt:.2f} m (target)",
        "head_spec": "stereo head: $f$ = 520 px, $B$ = 64 mm",
        "d1_ax": "$d_1$ = 0.90 m\n(j1 axis)",
        "start_0": "start ($t$ = 0)", "mid_t": "mid-reach ($t$ = {tm:.2f} s)",
        "ylab_side": "z (m), up", "t_b": "(b) Side view: camera, field of view and depths",
        "baseline": "baseline $B$", "img_planes": "image\nplanes", "not_scale": "not to scale",
        "f2_a": "(a) Stereo + looming model\n(camera frame, top view)",
        "f2_b": "(b) Left image (640 × 480)", "f2_c": "(c) Right image (640 × 480)",
        "hand_t0": "hand, $t$ = 0\n$s_g$ = {sg:.0f} px",
        "tgt_st": "target\n$s_t$ = {st:.0f} px",
        "s5_a": "(a) start", "s5_b": "(b) mid-reach", "s5_c": "(c) settled ($T_s$)",
        "hand_path": "hand path", "cam_fov": "camera field\nof view",
        "f6_a": "(a) Two-phase launch & proximity norm (E6, hanging)",
        "f6_b": "(b) Distance to target (log scale)",
        "f6_c": "(c) Six-axis settling time (30–200 ms)",
        "pvg_lbl": "PV-Governor (Proposed)", "pg_lbl": "Visual-Only (Ablation)",
        "hda_lbl": "HDA (Variant)", "gov_lbl": "Oracle 1/e (Variant)",
        "psi_lbl": r"$\|\psi(t)\|_\infty$ (proximity)", "tfov_lbl": r"$T_{\mathrm{FOV}}$ = %.2f s",
    },
    "tr": {
        "L_eye": "Sol göz", "R_eye": "Sağ göz", "target": "hedef", "hand": "el",
        "sh_top": "omuz (j1 düşey,\nj2 fleksiyon)", "sagittal": "sagittal düzlem",
        "xlab_top": "x (m), ileri", "ylab_top": "y (m), sol yan",
        "t_a": "(a) Üstten görünüş: iki gözün bakış çizgileri",
        "fov": "görüş alanı (düşey 50°)", "opt_ax": "optik eksen",
        "sh_side": "omuz (j1, j2)", "elbow": "dirsek (j3)", "wrist": "bilek (j4, j5)",
        "hand_j6": "el (j6)",
        "depth_box": "optik eksen derinliği\n($t$ = {tm:.2f} s):\n$Z_g$ = {zg:.2f} m (el)\n$Z_t$ = {zt:.2f} m (hedef)",
        "head_spec": "stereo başlık: $f$ = 520 px, $B$ = 64 mm",
        "d1_ax": "$d_1$ = 0,90 m\n(j1 ekseni)",
        "start_0": "başlangıç ($t$ = 0)", "mid_t": "orta uzanma ($t$ = {tm:.2f} s)",
        "ylab_side": "z (m), yukarı", "t_b": "(b) Yandan görünüş: kamera, görüş alanı ve derinlikler",
        "baseline": "taban çizgisi $B$", "img_planes": "görüntü\ndüzlemleri", "not_scale": "ölçeksiz",
        "f2_a": "(a) Stereo + görünür boyut modeli\n(kamera çerçevesi, üstten görünüş)",
        "f2_b": "(b) Sol görüntü (640 × 480)", "f2_c": "(c) Sağ görüntü (640 × 480)",
        "hand_t0": "el, $t$ = 0\n$s_g$ = {sg:.0f} px",
        "tgt_st": "hedef\n$s_t$ = {st:.0f} px",
        "s5_a": "(a) başlangıç", "s5_b": "(b) orta uzanma", "s5_c": "(c) yerleşme ($T_s$)",
        "hand_path": "el yolu", "cam_fov": "kamera görüş\nalanı",
        "f6_a": "(a) İki fazlı kalkış ve yakınlık normu (E6, sarkık)",
        "f6_b": "(b) Hedefe kalan uzaklık (log)",
        "f6_c": "(c) Altı eksenli kol yerleşme süresi (30–200 ms)",
        "pvg_lbl": "PV-Governor (Önerilen)", "pg_lbl": "Görsel-Tekil (Ablasyon)",
        "hda_lbl": "HDA (Varyant)", "gov_lbl": "Oracle 1/e (Varyant)",
        "psi_lbl": r"$\|\psi(t)\|_\infty$ (yakınlık)", "tfov_lbl": r"$T_{\mathrm{FOV}}$ = %.2f s",
    },
}


def simulate_s1():
    mp = str(ROOT / "models" / "human_arm.json")
    m = load_model(mp)
    q0 = np.radians(load_postures(mp).get("retracted_compact"))
    sc = {s.id: s for s in bm.BENCHMARK_SCENARIOS}["S1_nominal_binocular"]
    st = StereoCameraConfig(baseline_m=0.064, focal_px=520.0, cam_pos=(-0.10, 0.0, 1.12), look_at=(0.35, 0.0, 0.85),
                            pixel_noise_px=sc.pixel_noise_px, disparity_noise_px=sc.disparity_noise_px,
                            vision_mode="binocular", mono_scale_bias=sc.mono_scale_bias,
                            neck_parallax_amp_m=0.038, neck_parallax_freq_hz=2.2, neck_pitch_amp_m=0.012)
    c = make_controller("hdap", delay=0.06, fps=100.0, control_dt=0.01, eps=0.004, vmax=0.60)
    c.per_axis = True
    cfg = SimConfig(duration=sc.duration_s, delay=0.06, control_dt=0.01, eps=0.005, max_qd=1.8, max_qdd=6.0,
                    noise=0.0, singularity_avoidance=True, intermittent_gaze=False, stereo=st, seed=0)
    tgt = np.asarray(sc.target, float)
    r = simulate_reach(m, q0, tgt, c, cfg)
    rig = StereoCameraRig(StereoCameraConfig(baseline_m=0.064, focal_px=520.0, cam_pos=(-0.10, 0.0, 1.12),
                                             look_at=(0.35, 0.0, 0.85)))
    return m, rig, st, tgt, np.asarray(r.t), np.asarray(r.p), np.asarray(r.q), np.asarray(r.error), float(r.metrics["settling_time_s"])


def project(rig, p, W):
    pc = rig.world_to_cam(np.asarray(p, float))
    f, B = rig.cfg.focal_px, rig.cfg.baseline_m
    cx, cy = 0.5 * rig.cfg.image_width, 0.5 * rig.cfg.image_height
    z = float(pc[2])
    return dict(uL=cx + f * (pc[0] + B / 2) / z, uR=cx + f * (pc[0] - B / 2) / z, v=cy + f * pc[1] / z,
                z=z, s=f * W / z, d=f * B / z)


def joints(m, q):
    _, fr = forward_kinematics(m, q)
    J = np.array([F[:3, 3] for F in fr])
    return J[[1, 2, 3, 6]]


def draw_arm(ax, pts, ix, iz, ghost=False):
    for k in range(3):
        ax.plot(pts[k:k + 2, ix], pts[k:k + 2, iz], color=GREY if ghost else LINK[k], lw=2 if ghost else 5,
                ls=(0, (3, 2)) if ghost else "-", solid_capstyle="round", zorder=3)
    for k in range(3):
        ax.add_patch(Circle((pts[k, ix], pts[k, iz]), 0.009 if ghost else 0.016, fc="white",
                            ec=GREY if ghost else INK, lw=1.0 if ghost else 1.3, zorder=4))
    ax.add_patch(Circle((pts[3, ix], pts[3, iz]), 0.012 if ghost else 0.021, fc="#c9d9ef" if ghost else BLUE,
                        ec="white", lw=0.8, zorder=5))


def draw_body_side(ax, rig, lang="en", labels=True, reach=0.95):
    L = TXT[lang]
    ax.add_patch(FancyBboxPatch((-0.20, 0.42), 0.22, 0.52, boxstyle="round,pad=0,rounding_size=0.05", **BODY))
    ax.add_patch(Rectangle((-0.20, 0.0), 0.16, 0.42, **BODY))
    ax.add_patch(Rectangle((-0.20, 0.94), 0.08, 0.10, **BODY))
    ax.add_patch(Circle((-0.165, 1.12), 0.075, fc="#f6f4f0", ec="#c9c4bb", lw=0.8, zorder=0.5))
    fv = rig.R_cam_to_base[:, 2][[0, 2]]
    fv = fv / np.linalg.norm(fv)
    half_v = np.arctan(0.5 * rig.cfg.image_height / rig.cfg.focal_px)

    def rot(v, a):
        return np.array([v[0] * np.cos(a) - v[1] * np.sin(a), v[0] * np.sin(a) + v[1] * np.cos(a)])
    c2 = rig.origin[[0, 2]]
    w1, w2 = c2 + reach * rot(fv, half_v), c2 + reach * rot(fv, -half_v)
    ax.add_patch(Polygon([c2, w1, w2], closed=True, fc="#edf3fb", ec="none", zorder=0.3))
    ax.plot(*zip(c2, w1), color="#b9cbe3", lw=0.7, zorder=0.4)
    ax.plot(*zip(c2, w2), color="#b9cbe3", lw=0.7, zorder=0.4)
    ax.annotate("", xy=c2 + 0.92 * reach * fv, xytext=c2,
                arrowprops=dict(arrowstyle="->", lw=0.9, color="#5c7ba3", ls="--"))
    if labels:
        ax.text(w1[0] - 0.02, w1[1] + 0.025, L["fov"], fontsize=7.2, color="#4a6890", ha="right")
        ax.text(*(c2 + 0.88 * fv + np.array([0.02, -0.055])), L["opt_ax"], fontsize=7.2, color="#4a6890", ha="center")
    ax.add_patch(Circle(c2, 0.015, fc="white", ec=INK, lw=1.3, zorder=6))
    return c2, fv


def figure1(path, m, rig, tgt, t, P, Q, E, lang="en"):
    L = TXT[lang]
    i_mid = int(np.argmin(np.abs(E - 0.5 * E[0])))
    J0, Jm = joints(m, Q[0]), joints(m, Q[i_mid])
    eL, eR = rig.left_eye_base, rig.right_eye_base
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 4.3), gridspec_kw=dict(width_ratios=[1.0, 1.25]))

    ax = axs[0]
    ax.add_patch(FancyBboxPatch((-0.20, -0.22), 0.22, 0.44, boxstyle="round,pad=0,rounding_size=0.08", **BODY))
    ax.add_patch(Circle((-0.165, 0.0), 0.075, fc="#f6f4f0", ec="#c9c4bb", lw=0.8, zorder=0.5))
    for e in (eL, eR):
        for p, cl in ((tgt, ORANGE), (Jm[3], BLUE)):
            ax.plot([e[0], p[0]], [e[1], p[1]], color=cl, lw=0.7, ls="--", zorder=1.5)
    draw_arm(ax, J0, 0, 1, ghost=True)
    draw_arm(ax, Jm, 0, 1)
    for e, lab, dy in ((eL, L["L_eye"], 0.038), (eR, L["R_eye"], -0.052)):
        ax.add_patch(Circle((e[0], e[1]), 0.011, fc="white", ec=INK, lw=1.2, zorder=6))
        ax.text(e[0] - 0.03, e[1] + dy, lab, fontsize=7.2, ha="center")
    ax.annotate("", xy=(-0.265, eL[1]), xytext=(-0.265, eR[1]), arrowprops=dict(arrowstyle="<->", lw=0.7, shrinkA=0, shrinkB=0))
    ax.text(-0.275, 0.0, "$B$ = 64 mm", rotation=90, ha="right", va="center", fontsize=7.2)
    ax.plot(tgt[0], tgt[1], "o", ms=9, mfc=ORANGE, mec="white", zorder=6)
    ax.text(tgt[0] + 0.03, tgt[1] + 0.02, L["target"], fontsize=7.6, color=DORANGE)
    ax.text(Jm[3, 0] + 0.025, Jm[3, 1] + 0.028, L["hand"], fontsize=7.6, color=DBLUE)
    ax.text(Jm[0, 0] + 0.015, Jm[0, 1] + 0.035, L["sh_top"], fontsize=7.0)
    ax.annotate("", xy=(0.03, Jm[0, 1]), xytext=(0.03, 0.0), arrowprops=dict(arrowstyle="<->", lw=0.7))
    ax.text(0.042, 0.095, "0.19 m" if lang == "en" else "0,19 m", fontsize=7.2, va="center", bbox=dict(fc="white", ec="none", pad=0.5))
    ax.plot([-0.30, 0.65], [0, 0], color="#bbbbbb", lw=0.5, ls=":", zorder=0.2)
    ax.text(0.62, -0.018, L["sagittal"], fontsize=6.8, color="#777777", ha="right", va="top")
    ax.set_xlim(-0.34, 0.66); ax.set_ylim(-0.27, 0.36); ax.set_aspect("equal")
    ax.set_xlabel(L["xlab_top"]); ax.set_ylabel(L["ylab_top"])
    ax.set_title(L["t_a"], loc="left", fontsize=9.0, fontweight="bold")

    ax = axs[1]
    c2, _ = draw_body_side(ax, rig, lang=lang, labels=True)
    ax.plot([0, 0], [0.0, 0.90], color=INK, lw=0.8, ls=(0, (1, 2)), zorder=2)
    draw_arm(ax, J0, 0, 2, ghost=True)
    draw_arm(ax, Jm, 0, 2)
    ax.plot(tgt[0], tgt[2], "o", ms=9, mfc=ORANGE, mec="white", zorder=6)
    zs = {}
    for p, col, nm in ((Jm[3], BLUE, "g"), (tgt, ORANGE, "t")):
        ax.plot([c2[0], p[0]], [c2[1], p[2]], color=col, lw=0.8, ls="--", zorder=2)
        zs[nm] = float(rig.world_to_cam(p)[2])

    # Clean, collision-free link & joint labels with subtle white halo boxes
    halo = dict(fc="white", ec="none", alpha=0.85, pad=0.6)
    mid2 = 0.5 * (Jm[0] + Jm[1])
    ax.text(mid2[0] - 0.030, mid2[2] + 0.015, "$L_2$ = 0.31 m" if lang == "en" else "$L_2$ = 0,31 m",
            fontsize=7.0, color="#2c3a4d", ha="right", va="center", bbox=halo)
    ax.text(0.20, 0.625, "$L_3$ = 0.26 m" if lang == "en" else "$L_3$ = 0,26 m",
            fontsize=7.0, color="#2c3a4d", ha="left", va="top", bbox=halo)
    ax.text(0.34, 0.815, "$L_h$ = 0.12 m" if lang == "en" else "$L_h$ = 0,12 m",
            fontsize=7.0, color="#2c3a4d", ha="center", va="bottom", bbox=halo)
    ax.text(Jm[0, 0] + 0.025, Jm[0, 2] + 0.022, L["sh_side"], fontsize=7.0)
    ax.text(Jm[1, 0] + 0.035, Jm[1, 2] - 0.065, L["elbow"], fontsize=7.0, ha="center")
    ax.text(Jm[2, 0] - 0.015, Jm[2, 2] + 0.048, L["wrist"], fontsize=7.0, ha="right", va="bottom", bbox=halo)
    ax.text(Jm[3, 0] + 0.030, Jm[3, 2] - 0.055, L["hand_j6"], fontsize=7.3, color=DBLUE)
    ax.text(tgt[0] + 0.03, tgt[2] + 0.025, L["target"], fontsize=7.4, color=DORANGE)

    dtxt = L["depth_box"].format(tm=t[i_mid], zg=zs["g"], zt=zs["t"])
    if lang == "tr":
        dtxt = dtxt.replace(".", ",")
    ax.text(0.78, 0.50, dtxt, fontsize=6.9, ha="right", va="top",
            bbox=dict(fc="white", ec="#cccccc", lw=0.6, boxstyle="round,pad=0.32"))
    ax.annotate("", xy=(0.0, 1.235), xytext=(c2[0], 1.235), arrowprops=dict(arrowstyle="<->", lw=0.7, shrinkA=0, shrinkB=0))
    ax.text(-0.05, 1.245, "0.10 m" if lang == "en" else "0,10 m", ha="center", va="bottom", fontsize=7.0)
    ax.plot([c2[0], c2[0]], [c2[1], 1.245], color="#bbbbbb", lw=0.5, ls=":")
    ax.plot([0, 0], [0.90, 1.245], color="#bbbbbb", lw=0.5, ls=":")
    ax.annotate("", xy=(-0.25, 0.90), xytext=(-0.25, 1.12), arrowprops=dict(arrowstyle="<->", lw=0.7, shrinkA=0, shrinkB=0))
    ax.text(-0.26, 1.01, "0.22 m" if lang == "en" else "0,22 m", fontsize=7.0, va="center", ha="right")
    ax.plot([-0.27, c2[0]], [1.12, 1.12], color="#bbbbbb", lw=0.5, ls=":")
    ax.plot([-0.27, 0.0], [0.90, 0.90], color="#bbbbbb", lw=0.5, ls=":")
    ax.text(-0.39, 1.31, L["head_spec"], ha="left", va="center", fontsize=7.0)
    ax.text(0.015, 0.06, L["d1_ax"], fontsize=7.0, color="#444444")
    mid_lbl = L["mid_t"].format(tm=t[i_mid])
    if lang == "tr":
        mid_lbl = mid_lbl.replace(".", ",")
    ax.plot([], [], color=GREY, lw=2, ls=(0, (3, 2)), label=L["start_0"])
    ax.plot([], [], color=LINK[0], lw=4, label=mid_lbl)
    ax.legend(loc="lower right", fontsize=7.2)
    ax.set_xlim(-0.40, 0.80); ax.set_ylim(0, 1.36); ax.set_aspect("equal")
    ax.set_xlabel(L["xlab_top"]); ax.set_ylabel(L["ylab_side"])
    ax.set_title(L["t_b"], loc="left", fontsize=9.0, fontweight="bold")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return t[i_mid]


def _draw_fig2_abc(axs, rig, st, tgt, t, P, E, lang="en"):
    L = TXT[lang]
    Wg, Wt = st.gripper_real_size_m, st.target_real_size_m
    i_mid = int(np.argmin(np.abs(E - 0.5 * E[0])))
    H = [project(rig, p, Wg) for p in P]
    T = project(rig, tgt, Wt)

    # (a) schematic, camera frame, top view — Z_g and Z_t arrows cleanly separated!
    ax = axs[0]
    hb, f, Zg, Zt = 0.6, 0.9, 3.4, 5.0
    OL, OR = np.array([-hb, 0.0]), np.array([hb, 0.0])
    G, Tt = np.array([0.55, Zg]), np.array([-0.35, Zt])
    for O in (OL, OR):
        ax.plot([O[0], O[0]], [0, Zt + 0.4], color="#cfcfcf", lw=0.6, ls=":", zorder=0)
        ax.plot([O[0] - 0.45, O[0] + 0.45], [f, f], color="#777777", lw=1.8, solid_capstyle="butt", zorder=2)
        for X, col in ((G, BLUE), (Tt, ORANGE)):
            ax.plot([O[0], X[0]], [O[1], X[1]], color=col, lw=0.75, ls="--", zorder=1)
            u = O[0] + (X[0] - O[0]) * f / X[1]
            ax.plot(u, f, "o", ms=3.6, color=col, mec="white", mew=0.4, zorder=6)
        ax.add_patch(Circle(O, 0.09, fc="white", ec=INK, lw=1.1, zorder=5))
    ax.text(OL[0], -0.28, "$O_L$", ha="center", va="top", fontsize=8.2)
    ax.text(OR[0], -0.28, "$O_R$", ha="center", va="top", fontsize=8.2)
    ax.text(OL[0] - 0.47, f + 0.14, "$u_L$", fontsize=7.8, ha="left")
    ax.text(OR[0] + 0.47, f + 0.14, "$u_R$", fontsize=7.8, ha="right")
    ax.add_patch(Circle(G, 0.30, fc=BLUE, ec="white", lw=0.8, zorder=6))
    ax.add_patch(Circle(Tt, 0.26, fc="white", ec=ORANGE, lw=2.0, zorder=6))
    for X, r, nm, col in ((G, 0.30, "g", DBLUE), (Tt, 0.26, "t", DORANGE)):
        ax.annotate("", xy=(X[0] + r, X[1] + r + 0.18), xytext=(X[0] - r, X[1] + r + 0.18),
                    arrowprops=dict(arrowstyle="<->", lw=0.6, color=col, shrinkA=0, shrinkB=0))
        ax.text(X[0], X[1] + r + 0.26, f"$W_{nm}$", fontsize=7.8, color=col, ha="center", va="bottom")
    ax.text(G[0] + 0.38, G[1] - 0.05, L["hand"], fontsize=7.8, color=DBLUE, va="center")
    ax.text(Tt[0] + 0.34, Tt[1] - 0.05, L["target"], fontsize=7.8, color=DORANGE, va="center")
    ax.annotate("", xy=(OR[0], -0.82), xytext=(OL[0], -0.82), arrowprops=dict(arrowstyle="<->", lw=0.7, shrinkA=0, shrinkB=0))
    ax.text(0, -0.94, L["baseline"], ha="center", va="top", fontsize=7.6)
    ax.annotate("", xy=(1.25, f), xytext=(1.25, 0), arrowprops=dict(arrowstyle="<->", lw=0.6, shrinkA=0, shrinkB=0))
    ax.text(1.33, f / 2, "$f$", fontsize=8.2, va="center")
    ax.text(1.33, f + 0.08, L["img_planes"], fontsize=6.8, color="#666666", va="bottom")
    # Separated x-positions (-1.18 and -1.82) so Z_g text never touches Z_t arrow!
    for x, Z, nm, col in ((-1.18, Zg, "g", DBLUE), (-1.82, Zt, "t", DORANGE)):
        ax.annotate("", xy=(x, Z), xytext=(x, 0), arrowprops=dict(arrowstyle="<->", lw=0.65, color=col, shrinkA=0, shrinkB=0))
        ax.plot([x - 0.04, (G if nm == "g" else Tt)[0]], [Z, Z], color=col, lw=0.4, ls=":")
        ax.text(x - 0.08, 0.52 * Z, f"$Z_{nm}$", fontsize=8.4, color=col, ha="right", va="center")
    ax.text(1.85, 5.75, L["not_scale"], fontsize=6.8, color="#888888", ha="right", va="top", style="italic")
    ax.set_xlim(-2.35, 1.95); ax.set_ylim(-1.45, 5.85); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(L["f2_a"], loc="left", fontsize=8.8, fontweight="bold")

    for k, (key, title) in enumerate((("uL", L["f2_b"]), ("uR", L["f2_c"]))):
        ax = axs[k + 1]
        ax.add_patch(Rectangle((0, 0), 640, 480, fc="#f7f7f5", ec="#999999", lw=0.8))
        ax.plot([320, 320], [0, 480], color="#e0e0e0", lw=0.5); ax.plot([0, 640], [240, 240], color="#e0e0e0", lw=0.5)
        ax.plot([h[key] for h in H], [h["v"] for h in H], color=BLUE, lw=1.0, alpha=0.85)
        for i, a in ((0, 0.35), (i_mid, 1.0)):
            h = H[i]
            ax.add_patch(Circle((h[key], h["v"]), h["s"] / 2, fc=BLUE, ec="white", alpha=a, zorder=5))
        ax.add_patch(Circle((T[key], T["v"]), T["s"] / 2, fc="none", ec=ORANGE, lw=1.8, zorder=6))
        ax.text(H[0][key] + 36, H[0]["v"] + 5, L["hand_t0"].format(sg=H[0]["s"]), fontsize=7.0, color=DBLUE, va="center")
        tm_lbl = f"$t$ = {t[i_mid]:.2f} s"
        if lang == "tr":
            tm_lbl = tm_lbl.replace(".", ",")
        ax.text(H[i_mid][key] + 34, H[i_mid]["v"] + 4, tm_lbl, fontsize=7.0, color=DBLUE, va="center")
        ax.text(T[key] + 32, T["v"] - 6, L["tgt_st"].format(st=T["s"]), fontsize=7.0, color=DORANGE, va="center")
        ax.set_xlim(0, 640); ax.set_ylim(480, 0); ax.set_aspect("equal")
        ax.set_xticks([0, 320, 640]); ax.set_yticks([0, 240, 480])
        ax.tick_params(labelsize=7.0)
        ax.set_xlabel(("$u_L$" if key == "uL" else "$u_R$") + " (px)", fontsize=7.5); ax.set_ylabel("v (px)", fontsize=7.5)
        ax.set_title(title, loc="left", fontsize=8.8, fontweight="bold")

    return H, T, i_mid


def figure2_top(path, rig, st, tgt, t, P, E, lang="en"):
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.55), gridspec_kw=dict(width_ratios=[0.95, 1.0, 1.0], wspace=0.30))
    H, T, i_mid = _draw_fig2_abc(axs, rig, st, tgt, t, P, E, lang=lang)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return H, T, i_mid


def simulate_e3():
    mp = str(ROOT / "models" / "human_arm.json")
    m = load_model(mp)
    a = SimpleNamespace(model=mp, posture="hanging_natural", q0=None, target="0.45 0.0 1.10")
    q0 = _initial_q0(a, m)
    tgt = np.asarray(_target(a, m, q0), float)
    c = make_controller("hdap", delay=0.06, fps=100.0, control_dt=0.01, eps=0.004, vmax=0.6)
    cfg = SimConfig(duration=4.0, delay=0.06, seed=0, eps=0.004, noise=0.0005, wn=12.0, zeta=1.0,
                    max_qd=1.5, max_qdd=5.0, singularity_avoidance=True)
    r = simulate_reach(m, q0, tgt, c, cfg)
    return m, tgt, np.asarray(r.t), np.asarray(r.p), np.asarray(r.q), np.asarray(r.error), float(r.metrics["settling_time_s"])


def figure5(path, rig, lang="en"):
    L = TXT[lang]
    m, tgt, t, P, Q, E, Ts = simulate_e3()
    i_mid = int(np.argmin(np.abs(E - 0.5 * E[0])))
    i_end = int(np.argmin(np.abs(t - Ts))) if np.isfinite(Ts) else len(t) - 1
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 3.1), sharey=True)
    for ax, i, lab in zip(axs, (0, i_mid, i_end), (L["s5_a"], L["s5_b"], L["s5_c"])):
        draw_body_side(ax, rig, lang=lang, labels=False, reach=0.80)
        ax.plot([0, 0], [0.0, 0.90], color=INK, lw=0.6, ls=(0, (1, 2)), zorder=2)
        ax.plot(P[: i + 1, 0], P[: i + 1, 2], color=BLUE, lw=0.95, alpha=0.60, zorder=2)
        draw_arm(ax, joints(m, Q[i]), 0, 2)
        ax.plot(tgt[0], tgt[2], "o", ms=8, mfc=ORANGE, mec="white", zorder=6)
        ttl = f"{lab}, $t$ = {t[i]:.2f} s\n$|e|$ = {1000 * E[i]:.1f} mm"
        if lang == "tr":
            ttl = ttl.replace(".", ",")
        ax.set_title(ttl, loc="left", fontsize=8.2, fontweight="bold")
        ax.set_xlim(-0.30, 0.68); ax.set_ylim(0, 1.32); ax.set_aspect("equal")
        ax.set_xlabel("x (m)", fontsize=7.8); ax.tick_params(labelsize=7.2)
    axs[0].set_ylabel("z (m)", fontsize=7.8)
    axs[0].text(tgt[0] - 0.02, tgt[2] + 0.055, L["target"], fontsize=7.4, color=DORANGE, ha="center")
    axs[0].text(0.06, 0.12, L["hand_path"], fontsize=7.2, color=DBLUE)
    # Placed inside upper-right wedge away from the dashed optical axis!
    axs[0].text(0.46, 0.96, L["cam_fov"], fontsize=6.9, color="#4a6890", ha="center", va="center")
    fig.tight_layout(w_pad=0.6)
    fig.savefig(path)
    plt.close(fig)


def export_chart_data(out_dir: Path, rig, st, tgt, t_s1, P_s1, Ts_s1):
    """Export exact numerical series for all native Word charts (Figs. 2d-e, 3a-c, 4a-b)."""
    Wg, Wt = st.gripper_real_size_m, st.target_real_size_m
    H = [project(rig, p, Wg) for p in P_s1]
    T = project(rig, tgt, Wt)
    # Subsample S1 (t <= 1.20 s, every 2 steps = 20 ms -> 61 points, smooth & compact)
    mask = t_s1 <= 1.2001
    idx = np.where(mask)[0][::2]
    fig2_data = {
        "t": [round(float(t_s1[i]), 3) for i in idx],
        "d_hand": [round(float(H[i]["d"]), 4) for i in idx],
        "d_target": round(float(T["d"]), 4),
        "rho_s": [round(float(T["z"] / H[i]["z"]), 5) for i in idx],
        "Ts": round(float(Ts_s1), 3),
    }

    # Fig 3: exact means & sample SDs (ddof=1) from reports/stereo_singularity.csv
    rows = list(csv.DictReader(open(ROOT / "reports" / "stereo_singularity.csv")))
    g = collections.defaultdict(list)
    for x in rows:
        g[(x["experiment"], x["baseline_mm"], x["disp_noise_px"], x["controller"], x["sing_mode"])].append(x)

    def msd(key, field, scale=1.0):
        arr = np.array([float(a[field]) for a in g[key]], float) * scale
        return round(float(arr.mean()), 4), round(float(arr.std(ddof=1)), 4)

    ctr_e1 = [("hlsl", "governor_per_axis", "pid", "fixed", "lqr")]
    e1_keys = ["hlsl", "governor_per_axis", "pid", "fixed", "lqr"]
    fig3_a = {"0.3": [msd(("stereo_sweep", "65", "0.3", c, "human_wdls"), "overshoot_pct") for c in e1_keys],
              "0.8": [msd(("stereo_sweep", "65", "0.8", c, "human_wdls"), "overshoot_pct") for c in e1_keys]}
    fig3_b = {"0.3": [msd(("stereo_sweep", "65", "0.3", c, "human_wdls"), "onset_accel_mps2") for c in e1_keys],
              "0.8": [msd(("stereo_sweep", "65", "0.8", c, "human_wdls"), "onset_accel_mps2") for c in e1_keys]}
    e2_keys = ["hlsl", "pid", "fixed", "lqr"]
    fig3_c = {"human_wdls": [msd(("singularity_reach", "65", "0.35", c, "human_wdls"), "min_manipulability", 1000.0) for c in e2_keys],
              "plain_dls": [msd(("singularity_reach", "65", "0.35", c, "plain_dls"), "min_manipulability", 1000.0) for c in e2_keys]}

    # Fig 4: exact E3 shelf reach trajectories (seed 0, 60 ms, sampled every 50 ms = 81 points)
    mp = str(ROOT / "models" / "human_arm.json")
    m = load_model(mp)
    a = SimpleNamespace(model=mp, posture="hanging_natural", q0=None, target="0.45 0.0 1.10")
    q0 = _initial_q0(a, m); tgt_e3 = _target(a, m, q0)
    fig4_data = {"t": None, "controllers": {}}
    for c in ["pid", "governor", "hlsl", "hdap", "mjf"]:
        ctl = make_controller(c, delay=0.06, fps=100.0, control_dt=0.01, eps=0.004, vmax=0.6)
        cfg = SimConfig(duration=4.0, delay=0.06, seed=0, eps=0.004, noise=0.0005, wn=12.0, zeta=1.0,
                        max_qd=1.5, max_qdd=5.0, singularity_avoidance=True)
        r = simulate_reach(m, q0, tgt_e3, ctl, cfg)
        t = np.asarray(r.t); p = np.asarray(r.p)
        v = np.linalg.norm(np.gradient(p, t, axis=0), axis=1)
        e_mm = np.maximum(np.asarray(r.error) * 1000.0, 0.501)  # positive for log10 axis
        sl = slice(None, None, 5)
        if fig4_data["t"] is None:
            fig4_data["t"] = [round(float(x), 3) for x in t[sl]]
        fig4_data["controllers"][c] = {
            "speed_mps": [round(float(x), 5) for x in v[sl]],
            "dist_mm": [round(float(x), 4) for x in e_mm[sl]],
        }

    # Fig 6: E6 two-phase proprioceptive-visual trace + six-axis speedup
    e6_path = ROOT / "reports" / "E6" / "e6_proprioceptive_benchmark.json"
    fig6_data = None
    if e6_path.exists():
        e6 = json.loads(e6_path.read_text(encoding="utf-8"))
        tr_h = e6["trace_hanging"]
        sl6 = slice(None, None, 5)  # 50 ms step -> 60 points over 3.0 s
        by_6b = {(round(r["delay_s"], 3), r["controller"]): r for r in e6["e6b"]}
        delays_s = [0.03, 0.06, 0.10, 0.15, 0.20]
        fig6_data = {
            "trace": {
                "t": [round(float(x), 3) for x in tr_h["t"][sl6]],
                "speed_pvg": [round(float(x), 4) for x in tr_h["speed_pvg"][sl6]],
                "speed_pg": [round(float(x), 4) for x in tr_h["speed_pg"][sl6]],
                "speed_hda": [round(float(x), 4) for x in tr_h["speed_hda"][sl6]],
                "err_mm_pvg": [round(max(float(x), 0.501), 4) for x in tr_h["err_mm_pvg"][sl6]],
                "err_mm_pg": [round(max(float(x), 0.501), 4) for x in tr_h["err_mm_pg"][sl6]],
                "err_mm_hda": [round(max(float(x), 0.501), 4) for x in tr_h["err_mm_hda"][sl6]],
                "psi_inf_pvg": [round(float(x), 4) for x in tr_h["psi_inf_pvg"][sl6]],
                "time_to_fov_s": round(float(tr_h["time_to_fov_s"]), 3),
                "ts_pvg": round(float(tr_h["settling_time_pvg_s"]), 3),
            },
            "e6b": {
                "delays_ms": [int(round(dl * 1000)) for dl in delays_s],
                "ts_pvg": [[round(by_6b[(dl, "pvg")]["settling_time_s_mean"], 4), round(by_6b[(dl, "pvg")]["settling_time_s_sd"], 4)] for dl in delays_s],
                "ts_pg": [[round(by_6b[(dl, "pg")]["settling_time_s_mean"], 4), round(by_6b[(dl, "pg")]["settling_time_s_sd"], 4)] for dl in delays_s],
                "ts_gov": [[round(by_6b[(dl, "governor")]["settling_time_s_mean"], 4), round(by_6b[(dl, "governor")]["settling_time_s_sd"], 4)] for dl in delays_s],
                "ts_fixed": [[round(by_6b[(dl, "fixed_tuned")]["settling_time_s_mean"], 4), round(by_6b[(dl, "fixed_tuned")]["settling_time_s_sd"], 4)] for dl in delays_s],
            },
        }

    payload = {"fig2": fig2_data, "fig3": {"overshoot": fig3_a, "onset_acc": fig3_b, "manip_x1e3": fig3_c}, "fig4": fig4_data, "fig6": fig6_data}
    (out_dir / "chart_data_v4.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")


def figure6(path: Path, e6_json_path: Path, lang: str = "en") -> None:
    if not e6_json_path.exists():
        return
    L = TXT[lang]
    e6 = json.loads(e6_json_path.read_text(encoding="utf-8"))
    tr_h = e6["trace_hanging"]
    t = np.asarray(tr_h["t"], float)
    by_6b = {(round(r["delay_s"], 3), r["controller"]): r for r in e6["e6b"]}
    delays = [0.03, 0.06, 0.10, 0.15, 0.20]

    fig, axs = plt.subplots(1, 3, figsize=(7.4, 2.75))
    # (a) Hand speed + psi_inf
    ax = axs[0]
    ax.plot(t, tr_h["speed_pvg"], color="#c2410c", lw=1.8, label=L["pvg_lbl"])
    ax.plot(t, tr_h["speed_pg"], color="#7c3aed", lw=1.4, ls="--", label=L["pg_lbl"])
    ax.plot(t, tr_h["speed_hda"], color="#257de0", lw=1.3, ls="-.", label=L["hda_lbl"])
    ax.axvline(tr_h["time_to_fov_s"], color="#0f766e", lw=1.0, ls=":")
    ax.text(tr_h["time_to_fov_s"] + 0.06, 0.14, (L["tfov_lbl"] % tr_h["time_to_fov_s"]).replace(".", "," if lang == "tr" else "."),
            fontsize=7.0, color="#0f766e", bbox=dict(fc="white", ec="none", alpha=0.82, pad=0.8))
    ax2 = ax.twinx()
    ax2.plot(t, tr_h["psi_inf_pvg"], color="#0f766e", lw=1.0, alpha=0.80, label=L["psi_lbl"])
    ax2.set_ylim(0, 1.15); ax2.tick_params(labelsize=6.8, colors="#0f766e")
    ax2.set_ylabel(L["psi_lbl"], fontsize=6.9, color="#0f766e")
    ax2.spines["top"].set_visible(False)
    ax.set_xlim(0, 3.0); ax.set_ylim(0, 1.48)
    ax.set_xlabel("zaman (s)" if lang == "tr" else "time (s)", fontsize=7.6)
    ax.set_ylabel("el hızı (m/s)" if lang == "tr" else "hand speed (m/s)", fontsize=7.6)
    ax.set_title(L["f6_a"], loc="left", fontsize=8.0, fontweight="bold")
    ax.legend(loc="upper right", fontsize=6.2)
    ax.tick_params(labelsize=7.0)

    # (b) Distance to target (log)
    ax = axs[1]
    ax.plot(t, np.maximum(tr_h["err_mm_pvg"], 0.5), color="#c2410c", lw=1.8, label=L["pvg_lbl"])
    ax.plot(t, np.maximum(tr_h["err_mm_pg"], 0.5), color="#7c3aed", lw=1.4, ls="--", label=L["pg_lbl"])
    ax.plot(t, np.maximum(tr_h["err_mm_hda"], 0.5), color="#257de0", lw=1.3, ls="-.", label=L["hda_lbl"])
    ax.axhline(5.0, color="#666666", lw=0.8, ls="--")
    ax.text(0.10, 5.7, "5 mm", fontsize=6.8, color="#555555")
    ax.set_yscale("log"); ax.set_ylim(0.4, 1200); ax.set_xlim(0, 3.0)
    ax.set_xlabel("zaman (s)" if lang == "tr" else "time (s)", fontsize=7.6)
    ax.set_ylabel("kalan mesafe (mm)" if lang == "tr" else "remaining gap (mm)", fontsize=7.6)
    ax.set_title(L["f6_b"], loc="left", fontsize=8.0, fontweight="bold")
    ax.tick_params(labelsize=7.0)

    # (c) Six-axis Ts across 30-200 ms
    ax = axs[2]
    x = np.arange(len(delays)); w = 0.26
    for j, (ck, lbl, col) in enumerate([
        ("pvg", L["pvg_lbl"], "#c2410c"),
        ("pg", L["pg_lbl"], "#7c3aed"),
        ("governor", L["gov_lbl"], "#257de0"),
    ]):
        vals = [by_6b[(dl, ck)]["settling_time_s_mean"] for dl in delays]
        ax.bar(x + (j - 1) * w, vals, width=w * 0.92, color=col, label=lbl, edgecolor="white", lw=0.4)
    ax.set_xticks(x); ax.set_xticklabels([str(int(dl * 1000)) for dl in delays], fontsize=7.0)
    ax.set_ylim(0, 4.45)
    ax.set_xlabel("gecikme (ms)" if lang == "tr" else "delay (ms)", fontsize=7.6)
    ax.set_ylabel("yerleşme süresi $T_s$ (s)" if lang == "tr" else "settling time $T_s$ (s)", fontsize=7.6)
    ax.set_title(L["f6_c"], loc="left", fontsize=8.0, fontweight="bold")
    ax.legend(loc="upper right", fontsize=6.2)
    ax.tick_params(labelsize=7.0)

    fig.tight_layout(w_pad=0.9)
    fig.savefig(path)
    plt.close(fig)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "figures" / "v4"
    out.mkdir(parents=True, exist_ok=True)
    m, rig, st, tgt, t, P, Q, E, Ts = simulate_s1()
    e6_json = ROOT / "reports" / "E6" / "e6_proprioceptive_benchmark.json"
    for lg in ("en", "tr"):
        figure1(out / f"fig1_body_geometry_{lg}.png", m, rig, tgt, t, P, Q, E, lang=lg)
        figure2_top(out / f"fig2_stereo_top_{lg}.png", rig, st, tgt, t, P, E, lang=lg)
        figure5(out / f"fig5_shelf_snapshots_{lg}.png", rig, lang=lg)
        figure6(out / f"fig6_pv_governor_{lg}.png", e6_json, lang=lg)
    # Also keep default English PNG names for Markdown readers
    import shutil
    shutil.copyfile(out / "fig1_body_geometry_en.png", out / "fig1_body_geometry.png")
    shutil.copyfile(out / "fig5_shelf_snapshots_en.png", out / "fig5_shelf_snapshots.png")
    if (out / "fig6_pv_governor_en.png").exists():
        shutil.copyfile(out / "fig6_pv_governor_en.png", out / "fig6_pv_governor.png")
    export_chart_data(out, rig, st, tgt, t, P, Ts)
    print("Generated EN+TR schematics, fig6, and chart_data_v4.json successfully.")
