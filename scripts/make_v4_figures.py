"""Figures 1-5 of the v4 stereo-looming manuscript.

    python scripts/make_v4_figures.py
    # writes figures/v4/fig1_body_geometry.png, fig2_stereo_model.png, fig3_results_E1_E2.png,
    #        fig4_shelf_profiles.png, fig5_shelf_snapshots.png

Figs. 1-2 (scripts/make_v4_model_figures.py) draw the body/stereo-head geometry and the binocular stereo + looming
model from the simulated S1 reach (HDA, seed 0); Fig. 3 reads reports/stereo_singularity.csv (10 seeds);
Fig. 4 simulates the hanging-to-shelf reach (seed 0, 60 ms) for five controllers; Fig. 5 shows three
snapshots of the HDA run of that reach (same configuration as scripts/run_v4_shelf.py, seed 0).
"""
import sys
from pathlib import Path
from types import SimpleNamespace
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import csv, collections
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'DejaVu Serif','font.size':9,'axes.spines.top':False,'axes.spines.right':False,
                     'axes.grid':True,'grid.color':'#e3e3e3','grid.linewidth':0.6,'axes.edgecolor':'#555','axes.linewidth':0.8,
                     'legend.frameon':False,'savefig.dpi':300})
COL={'mjf':'#008a17','simc':'#ee7fac','hdap':'#257de0','hlsl':'#f47230','governor':'#00b894','pid':'#f2a600','fixed':'#ee7fac','lqr':'#008a17'}
LAB={'mjf':'Min.-jerk feedback (Hoff–Arbib)','simc':'SIMC P','hdap':'HDA (proposed)','hlsl':'HLSL','governor':'Step-onset governor','pid':'PID','fixed':'Fixed gain (P)','lqr':'LQR'}
LS={'mjf':(0,(5,1,1,1)),'simc':'-.','hdap':'-','hlsl':'-','governor':'--','pid':':','fixed':'-.','lqr':(0,(5,1,1,1))}
OUT=str(ROOT / 'figures' / 'v4') + '/'
Path(OUT).mkdir(parents=True, exist_ok=True)


def shelf_profiles():
    from robosimu.model import load_model
    from robosimu.cli import _initial_q0, _target
    from robosimu.controllers import make_controller
    from robosimu.simulator import SimConfig, simulate_reach
    mp = str(ROOT / 'models' / 'human_arm.json')
    m = load_model(mp)
    a = SimpleNamespace(model=mp, posture='hanging_natural', q0=None, target='0.45 0.0 1.10')
    q0 = _initial_q0(a, m); tgt = _target(a, m, q0)
    out = {}
    for c in ['pid', 'governor', 'hlsl', 'hdap', 'mjf']:
        ctl = make_controller(c, delay=0.06, fps=100.0, control_dt=0.01, eps=0.004, vmax=0.6)
        cfg = SimConfig(duration=4.0, delay=0.06, seed=0, eps=0.004, noise=0.0005, wn=12.0, zeta=1.0,
                        max_qd=1.5, max_qdd=5.0, singularity_avoidance=True)
        r = simulate_reach(m, q0, tgt, ctl, cfg)
        t = np.asarray(r.t); p = np.asarray(r.p)
        out[c] = dict(t=t[::5].tolist(), v=np.linalg.norm(np.gradient(p, t, axis=0), axis=1)[::5].tolist(),
                      e=np.asarray(r.error)[::5].tolist())
    return out

# ---------- Fig 4: speed and error profiles (shelf reach, seed 0) ----------
d=shelf_profiles()
fig,axs=plt.subplots(2,1,figsize=(5.6,4.6),sharex=True)
for c in ['pid','governor','hlsl','hdap','mjf']:
    t=np.array(d[c]['t']); v=np.array(d[c]['v']); e=np.array(d[c]['e'])
    axs[0].plot(t,v,color=COL[c],ls=LS[c],lw=1.6,label=LAB[c])
    axs[1].plot(t,e*1000,color=COL[c],ls=LS[c],lw=1.6,label=LAB[c])
axs[0].set_ylabel('hand speed (m/s)'); axs[0].set_title('(a) Hand speed',loc='left',fontsize=9)
axs[1].set_ylabel('distance to target (mm)'); axs[1].set_yscale('log'); axs[1].set_ylim(0.5,1200)
axs[1].axhline(4,color='#555',lw=0.8,ls='--'); axs[1].text(3.95,4.6,r'$\varepsilon$ = 4 mm',ha='right',fontsize=8,color='#555')
axs[1].set_title('(b) Remaining distance (log scale)',loc='left',fontsize=9)
axs[1].set_xlabel('time (s)'); axs[1].set_xlim(0,4)
axs[1].legend(loc='lower left',fontsize=7.5,ncol=1)
fig.tight_layout(); fig.savefig(OUT+'fig4_shelf_profiles.png'); plt.close(fig)

# ---------- Fig 3: stereo study (10 seeds) ----------
r=list(csv.DictReader(open(ROOT / 'reports' / 'stereo_singularity.csv')))
g=collections.defaultdict(list)
for x in r: g[(x['experiment'],x['baseline_mm'],x['disp_noise_px'],x['controller'],x['sing_mode'])].append(x)
def vals(k,f): return np.array([float(a[f]) for a in g[k]])
ctr=['hlsl','governor','pid','fixed','lqr']; gmap={'governor':'governor_per_axis'}
fig,axs=plt.subplots(1,3,figsize=(7.2,2.7))
w=0.36
for j,noise in enumerate(['0.3','0.8']):
    for i,c in enumerate(ctr):
        k=('stereo_sweep','65',noise,gmap.get(c,c),'human_wdls')
        if k not in g: k=('stereo_sweep','65',noise,c,'human_wdls')
        for ax,f in [(axs[0],'overshoot_pct'),(axs[1],'onset_accel_mps2')]:
            v=vals(k,f); ax.bar(i+(j-0.5)*w,v.mean(),w*0.92,yerr=v.std(ddof=1),color=COL[c],
                                alpha=1.0 if j==0 else 0.55,hatch=None if j==0 else '////',edgecolor='white',linewidth=0.5,
                                error_kw=dict(lw=0.8,capsize=2))
for ax,t,yl in [(axs[0],'(a) Overshoot','overshoot (%)'),(axs[1],'(b) Onset acceleration',r'peak accel., first 40 ms (m/s$^2$)')]:
    ax.set_xticks(range(len(ctr))); ax.set_xticklabels(['HLSL','Gov.','PID','Fixed','LQR'],fontsize=8); ax.set_title(t,loc='left',fontsize=9); ax.set_ylabel(yl,fontsize=8)
from matplotlib.patches import Patch
axs[0].legend(handles=[Patch(color='#777',label=r'$\sigma_d$ = 0.3 px'),Patch(facecolor='#777',alpha=0.55,hatch='////',edgecolor='white',label=r'$\sigma_d$ = 0.8 px')],fontsize=7,loc='upper left')
ax=axs[2]
for i,c in enumerate(['hlsl','pid','fixed','lqr']):
    for j,mode in enumerate(['human_wdls','plain_dls']):
        v=vals(('singularity_reach','65','0.35',c,mode),'min_manipulability')
        ax.bar(i+(j-0.5)*w,v.mean()*1000,w*0.92,yerr=v.std(ddof=1)*1000,color=COL[c],alpha=1.0 if j==0 else 0.55,
               hatch=None if j==0 else '////',edgecolor='white',linewidth=0.5,error_kw=dict(lw=0.8,capsize=2))
ax.set_xticks(range(4)); ax.set_xticklabels(['HLSL','PID','Fixed','LQR'],fontsize=8)
ax.set_ylabel(r'min. manipulability $w_{min}$ ($\times10^{-3}$)',fontsize=8); ax.set_title('(c) Boundary reach',loc='left',fontsize=9)
ax.legend(handles=[Patch(color='#777',label='torque/limit-weighted DLS'),Patch(facecolor='#777',alpha=0.55,hatch='////',edgecolor='white',label='uniform DLS')],fontsize=7,loc='upper right')
fig.tight_layout(); fig.savefig(OUT+'fig3_results_E1_E2.png'); plt.close(fig)

# ---------- Fig 1 (body / stereo-head geometry) and Fig 2 (binocular stereo + looming model) ----------
import make_v4_model_figures as mm  # noqa: E402  (scripts/ is on sys.path when run as a script)
m_, rig_, st_, tgt_, t_, P_, Q_, E_, Ts_ = mm.simulate_s1()
mm.figure1(Path(OUT) / 'fig1_body_geometry.png', m_, rig_, tgt_, t_, P_, Q_, E_)
mm.figure2(Path(OUT) / 'fig2_stereo_model.png', rig_, st_, tgt_, t_, P_, E_, Ts_)
mm.figure5(Path(OUT) / 'fig5_shelf_snapshots.png', rig_)
mm.figure6(Path(OUT) / 'fig6_pv_governor.png', ROOT / 'reports' / 'E6' / 'e6_proprioceptive_benchmark.json')
print('ok')
