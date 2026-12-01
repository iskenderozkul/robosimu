# robosimu — Two-Phase Proprioceptive–Visual Reaching Benchmark (`v1.0.0`)

[![tests](https://github.com/iskenderozkul/robosimu/actions/workflows/tests.yml/badge.svg)](https://github.com/iskenderozkul/robosimu/actions/workflows/tests.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![3D demo](https://img.shields.io/badge/3D%20simulation-open%20in%20browser-8c3b1f)](https://iskenderozkul.github.io/robosimu/figures/human_arm_workbench_en.html)

> ### Interactive 3D Visuomotor Workbenches (No Installation)
> **English:** https://iskenderozkul.github.io/robosimu/figures/human_arm_workbench_en.html
> **Türkçe:** https://iskenderozkul.github.io/robosimu/figures/human_arm_workbench.html
>
> All interactive demos: **https://iskenderozkul.github.io/robosimu/** · Mirror: [raw.githack](https://raw.githack.com/iskenderozkul/robosimu/main/figures/human_arm_workbench_en.html)

[![3D workbench screenshot](figures/workbench_screenshot.png)](https://iskenderozkul.github.io/robosimu/figures/human_arm_workbench_en.html)

**Dil / Language:** [Türkçe](#türkçe) · [English](#english)

---

## Türkçe

### Kapsam ve Mimari Genel Bakış

`robosimu`, altı eksenli endüstriyel ve anatomik kısıtlı insansı manipülatörler için katı cisim dinamiği, motor-sürücü modelleri, benmerkezli stereo görü, örneklenmiş veri $1/e$ hız yönetimi analizi ve açık kaynaklı kıyaslama paketini içerir.

Bu sürümle (`v1.0.0`) birlikte sistem üç net akademik grupta yapılandırılmıştır:

1. **Önerilen Model (Proposed): `PV-Governor`** ([`robosimu/proprioceptive_governor.py`](robosimu/proprioceptive_governor.py), kod anahtarı `pvg`)
   - **Faz 1 (Özduyumsal Balistik Kalkış):** El kameraların görüş alanı (FOV) dışında iken (ör. gövde yanında sarkık `hanging_natural` veya baş üstü `reach_high`), eklem açıklık sınırlarına yakın doğrusal olmayan biçimde artan **kaba, 4-bit nicelenmiş eklem-sınırı gerilimi** $\psi(q) \in [-1, 1]^5$ ([`robosimu/proprioception.py`](robosimu/proprioception.py)) ve gelişimsel olarak öğrenilen bakış-eklem önyargısı $B_{\mathrm{gaze}}$ ile kolu doğrudan görüş konisine taşır. Eklem açısı (rad/derece), analitik Jacobian, metrik dünya koordinatı veya gerçek gecikme bilgisi kontrolcüye **verilmez**.
   - **Faz 2 (Görsel $1/e$ Kapanış + Eferans Kopyası Telafisi):** El kadraja girdiğinde $100\ \mathrm{ms}$'lik yumuşak kosinüs geçişiyle $\alpha(t)$, postüre göre RBF ile enterpole edilen öğrenilmiş görüntü Jacobian'ı $\hat J(\psi)$ ve paket zaman damgalarından ölçülen artık gecikme üzerine kurulu hız yasasına geçer:
     ```
     k = (1/e) / δ_eff ,    δ_eff = (1 − γ_ec) δ_obs + L + (n − 1)T/2 + h/2   (γ_ec = 0.55)
     ```
2. **Varyantlar ve Ablasyonlar (Variants and Ablations):**
   - **Görsel-Tekil 1/e Yöneticisi (`pg`):** Özduyum olmadan yalnız piksel ve zaman damgası kullanan algısal ablasyon ([`robosimu/perceptual_governor.py`](robosimu/perceptual_governor.py)).
   - **PV-Governor Bileşen ve Sensör Ablasyonları:** Bakış önyargısız (`pvg_no_gaze`), eferans-kopya telafisiz (`pvg_no_ec`), ve 3-bit gürültülü saf ölü-bölge sensörlü (`pvg_coarse3bit`).
   - **HDA (`hdap`) & HLSL (`hlsl`):** Metrik stereo-looming geri çatım, yumuşak kalkış rampası ($\phi$), genlik ölçekli hız tavanı ve proksimal-distal eklem hızı kısıtları içeren metrik varyantlar.
   - **Oracle 1/e Yöneticisi (`governor`):** Tam-durum bilgisi (metrik hata, analitik Jacobian, gerçek gecikme) ile $k = 1/(e\,\delta_{\mathrm{eff}})$ yasasını uygulayan üst metrik referans varyantı.
   - **Mekanizma Ablasyonları:** Düzgün DLS, sabit monoküler kafa, bel dönüşsüz uzanma.
3. **Mevcut Yöntemler (Baselines):**
   - **PID**, **LQR**, **Sabit Kazanç P (`fixed`)**, **Smith Öngörücüsü (`smith`)**, senaryo başına yeniden ayarlı **P\***, **SIMC P (`simc`)** ve eferans-kopya öngörücülü **Hoff–Arbib Minimum-Jerk Feedback (`mjf`)**.

### Kuramsal Temel: Örneklenmiş Döngü $1/e$ Sınırı

Gecikmeli integratörde $k\,\delta \le 1/e$ klasik salınımsızlık sınırıdır. [`robosimu/margin.py`](robosimu/margin.py) ve [`scripts/nonoscillation_bound.py`](scripts/nonoscillation_bound.py) tarafından doğrulanan örneklenmiş veri analizine göre sıfır-derece tutma (ZOH) $T/2$ katkısı zorunludur: $\delta/T \le 18$ ve $1 \le n \le \delta/T$ için $\delta_{\mathrm{eff}} = \delta + nT/2$ kesin salınımsızlık sınırıyla **%1,8 içinde** örtüşürken, ZOH'u ihmal eden $\delta + (n-1)T/2$ ifadesi sınırı **%3–24 aşar**.

### Deney E6 Temel Bulguları (`reports/E6/e6_proprioceptive_benchmark.md`)

1. **Görüş Alanı Dışı Otonom Kazanım (E6a — İnsansı Kol, `enforce_fov=True`, 10 tohum):**
   - `PV-Governor (Önerilen)`, `hanging_natural` (60/120 ms), `reach_high` (60 ms), `side_guard` (60/120 ms) ve `shelf_pre_reach` (60 ms) duruşlarının tamamında **10/10 FOV kazanımı** ($T_{\mathrm{FOV}} = 0{,}32\text{–}1{,}55\ \mathrm{s}$) ve **10/10 yerleşme** (%0,01–0,07 aşma; $e_f = 0{,}41\text{–}0{,}76\ \mathrm{mm}$) sağlar.
   - `Görsel-Tekil 1/e Yöneticisi (Ablasyon)` özduyum olmadan her görüş alanı dışı duruşta **0/10** ile kilitlenir ($e_f = 340\text{–}761\ \mathrm{mm}$).
2. **Enkodersiz Hız ve Gecikme Dayanıklılığı (E6b — 6 Eksenli Kol, 30–200 ms, her gecikmede 24 uzanma):**

| Gecikme | PV-Governor (Önerilen) | Görsel-Tekil 1/e (`pg`, Ablasyon) | Oracle 1/e (Varyant) | PID @30 ms (Baseline) |
|---|---:|---:|---:|---:|
| 30 ms  | **24/24**, $T_s = 0{,}93\ \mathrm{s}$, maks. aşma %7,82 | 24/24, $1{,}26\ \mathrm{s}$, %3,44 | 22/24, $3{,}65\ \mathrm{s}$, %18,61 | 22/24, $4{,}04\ \mathrm{s}$, %34,26 |
| 60 ms  | **24/24**, $T_s = 0{,}79\ \mathrm{s}$, maks. aşma %7,36 | 24/24, $1{,}55\ \mathrm{s}$, %2,63 | 24/24, $1{,}08\ \mathrm{s}$, %9,88 | 18/24, $4{,}70\ \mathrm{s}$, %60,47 |
| 100 ms | **24/24**, $T_s = 0{,}90\ \mathrm{s}$, maks. aşma %5,93 | 24/24, $1{,}95\ \mathrm{s}$, %1,58 | 24/24, $0{,}64\ \mathrm{s}$, %5,28 | 3/24, $4{,}99\ \mathrm{s}$, %134,82 |
| 150 ms | **24/24**, $T_s = 1{,}02\ \mathrm{s}$, maks. aşma %5,83 | 23/24, $2{,}38\ \mathrm{s}$, %0,82 | 24/24, $0{,}99\ \mathrm{s}$, %3,72 | 0/24, $5{,}00\ \mathrm{s}$, %211,09 |
| 200 ms | **24/24**, $T_s = 1{,}12\ \mathrm{s}$, maks. aşma %5,02 | 22/24, $2{,}78\ \mathrm{s}$, %0,46 | 24/24, $1{,}28\ \mathrm{s}$, %3,01 | 0/24, $5{,}00\ \mathrm{s}$, %266,43 |

`PV-Governor`, enkodersiz çalışırken `Visual-Only Governor` ablasyonuna göre **1,35–2,48 kat daha hızlı** yerleşir (insansı kolda S1/S2 senaryolarında da $1{,}65\ \mathrm{s}$ vs $2{,}50\ \mathrm{s}$ ve $1{,}90\ \mathrm{s}$ vs $3{,}00\ \mathrm{s}$, $p = 0{,}0001$).

### Tek Komutla Yeniden Üretim

```bash
git clone https://github.com/iskenderozkul/robosimu.git
cd robosimu
pip install -e ".[dev]"

# Birim ve güvenlik duvarı testleri
pytest -q tests/test_margin.py tests/test_no_oracle_reach.py tests/test_proprioceptive_governor.py

# Tüm makale tabloları ve şekilleri
python scripts/nonoscillation_bound.py                                                # Tablo 3
python -m robosimu.cli stereo-study models/six_axis_arm.json --out reports --seeds 10 # Tablo 5–6 -> reports/stereo_singularity.md
python scripts/run_v4_shelf.py                                                        # Tablo 7   -> reports/v4_shelf.md
python -m robosimu.cli benchmark models/human_arm.json --out reports --seeds 10       # Tablo 8   -> reports/academic_benchmark.md
python scripts/retune_p_baseline.py                                                   # Tablo 9 (P*) -> reports/R2/retune_p.json
python scripts/run_s4_vision_modes.py                                                 # Bölüm 4.4 S4 -> reports/R2/s4_vision_modes.json
python scripts/run_literature_models.py --seeds 10                                    # Tablo 8 (MJF, SIMC), Tablo 10–11 -> reports/R3/
python scripts/run_e6_proprioceptive.py                                               # Tablo 12–13 & Deney E6 -> reports/E6/
python scripts/make_v4_figures.py                                                     # Şekil 1–6 & grafik verileri -> figures/v4/
python scripts/make_v4_model_figures.py                                               # İki dilli (EN/TR) Şekil 1, 2, 5, 6 & chart_data_v4.json
```

---

## English

### Scope and Architecture

`robosimu` is a dependency-light rigid-body simulation and reproducible visuomotor benchmarking suite for six-axis industrial and anatomically constrained human-scale arms. Version `1.0.0` unifies coarse end-range proprioception with egocentric stereo vision and sampled-data $1/e$ delay governance under a strict three-group taxonomy:

1. **Proposed Model: `PV-Governor`** ([`robosimu/proprioceptive_governor.py`](robosimu/proprioceptive_governor.py), controller key `pvg`)
   - **Phase 1 (Proprioceptive Ballistic Launch):** When the hand starts outside the cameras' field of view (e.g., `hanging_natural`, `reach_high`, `side_guard`, `shelf_pre_reach`), coarse, 4-bit quantized end-range joint-tension feedback $\psi(q) \in [-1, 1]^5$ ([`robosimu/proprioception.py`](robosimu/proprioception.py)) paired with a learned central retinal gaze bias $B_{\mathrm{gaze}}$ autonomously drives the hand into the binocular FOV. No calibrated joint angles (rad/deg), analytic Jacobians, metric target coordinates, or true delays are exposed to the controller.
   - **Phase 2 (Visual $1/e$ Homing with Efference-Copy Latency Compensation):** Once the hand enters the FOV, a smooth $100\ \mathrm{ms}$ raised-cosine handoff $\alpha(t)$ blends control into a posture-indexed RBF image-Jacobian loop $\hat J(\psi)$ governed by the delay-derived gain law using timestamped delay observations $\delta_{\mathrm{obs}}$ and identified servo lag $L$:
     ```
     k = (1/e) / δ_eff ,    δ_eff = (1 − γ_ec) δ_obs + L + (n − 1)T/2 + h/2   (γ_ec = 0.55)
     ```
2. **Variants and Ablations:**
   - **Visual-Only $1/e$ Governor (`pg`):** Pixels-and-timestamps-only ablation without proprioception ([`robosimu/perceptual_governor.py`](robosimu/perceptual_governor.py)).
   - **PV-Governor Component & Sensor Ablations:** Without gaze-bias launch (`pvg_no_gaze`), without efference-copy latency compensation (`pvg_no_ec`), and degraded 3-bit noisy pure-deadzone sensor (`pvg_coarse3bit`).
   - **HDA (`hdap`) & HLSL (`hlsl`):** Metric stereo-looming variants isolating smooth onset ($\phi$), amplitude-scaled speed caps, and proximal-to-distal joint velocity sequencing.
   - **Oracle $1/e$ Governor (`governor`):** Step-onset privileged metric reference applying $k = 1/(e\,\delta_{\mathrm{eff}})$ with true delay and analytic Jacobian.
   - **Mechanism Ablations:** Uniform DLS, static monocular head, no trunk yaw rotation.
3. **Baselines:**
   - **PID**, **LQR**, **Fixed-Gain P (`fixed`)**, **Smith Predictor (`smith`)**, per-scenario retuned **P\***, **SIMC P (`simc`)**, and Hoff–Arbib **Minimum-Jerk Feedback with efference-copy predictor (`mjf`)**.

### Sampled-Data Theory & Exact Non-Oscillation Boundary

In [`robosimu/margin.py`](robosimu/margin.py) and [`scripts/nonoscillation_bound.py`](scripts/nonoscillation_bound.py), numerical root analysis of the sampled loop with period $T$, visual delay $\delta$, $n$-frame averaging, and zero-order hold confirms that $\delta_{\mathrm{eff}} = \delta + nT/2$ remains within **1.8 %** of the exact non-oscillation boundary across $\delta/T \le 18$ and $1 \le n \le \delta/T$, whereas omitting the zero-order hold ($\delta + (n-1)T/2$) exceeds the boundary by **3–24 %**.

### Key Experiment E6 Findings (`reports/E6/e6_proprioceptive_benchmark.md`)

1. **Out-of-FOV Autonomous Acquisition (E6a — Human-Scale Arm, `enforce_fov=True`, 10 paired seeds):**
   - `PV-Governor (Proposed)` achieves **10/10 FOV acquisition** ($T_{\mathrm{FOV}} = 0.32\text{–}1.55\ \mathrm{s}$) and **10/10 settling** across all evaluated out-of-FOV postures (`hanging_natural`, `reach_high`, `side_guard`, `shelf_pre_reach`) at 60 and 120 ms delay, with **0.01–0.07 % overshoot** and **$0.41\text{–}0.76\ \mathrm{mm}$ final error**.
   - Without proprioception, `Visual-Only 1/e Governor (Ablation)` remains **0/10** across every out-of-FOV posture ($e_f = 340\text{–}761\ \mathrm{mm}$).
   - Degrading the sensor to a 3-bit noisy pure deadzone (`pvg_coarse3bit`) preserves 10/10 success on extreme-range postures (`hanging_natural`, `side_guard`) but fails (0/10) on overhead postures (`reach_high`, `shelf_pre_reach`) where trajectory transits mid-range before FOV entry.
2. **Encoder-Free Speed & Delay Robustness (E6b — Six-Axis Arm, 30–200 ms, 24 reaches per delay):**

| Delay | PV-Governor (Proposed) | Visual-Only 1/e (`pg`, Ablation) | Oracle 1/e (Variant) | PID @30 ms (Baseline) |
|---|---:|---:|---:|---:|
| 30 ms  | **24/24**, $T_s = 0.93\ \mathrm{s}$, max OS 7.82 % | 24/24, $1.26\ \mathrm{s}$, 3.44 % | 22/24, $3.65\ \mathrm{s}$, 18.61 % | 22/24, $4.04\ \mathrm{s}$, 34.26 % |
| 60 ms  | **24/24**, $T_s = 0.79\ \mathrm{s}$, max OS 7.36 % | 24/24, $1.55\ \mathrm{s}$, 2.63 % | 24/24, $1.08\ \mathrm{s}$, 9.88 % | 18/24, $4.70\ \mathrm{s}$, 60.47 % |
| 100 ms | **24/24**, $T_s = 0.90\ \mathrm{s}$, max OS 5.93 % | 24/24, $1.95\ \mathrm{s}$, 1.58 % | 24/24, $0.64\ \mathrm{s}$, 5.28 % | 3/24, $4.99\ \mathrm{s}$, 134.82 % |
| 150 ms | **24/24**, $T_s = 1.02\ \mathrm{s}$, max OS 5.83 % | 23/24, $2.38\ \mathrm{s}$, 0.82 % | 24/24, $0.99\ \mathrm{s}$, 3.72 % | 0/24, $5.00\ \mathrm{s}$, 211.09 % |
| 200 ms | **24/24**, $T_s = 1.12\ \mathrm{s}$, max OS 5.02 % | 22/24, $2.78\ \mathrm{s}$, 0.46 % | 24/24, $1.28\ \mathrm{s}$, 3.01 % | 0/24, $5.00\ \mathrm{s}$, 266.43 % |

Across 30–200 ms, `PV-Governor` settles **1.35–2.48× faster** than `Visual-Only 1/e Governor` while eliminating all unsettled tails (`24/24` across every latency). In the human-scale S1/S2 protocol (`retracted_compact`), it achieves $T_s = 1.65 \pm 0.02\ \mathrm{s}$ vs $2.50 \pm 0.01\ \mathrm{s}$ at 60 ms and $1.90 \pm 0.03\ \mathrm{s}$ vs $3.00 \pm 0.03\ \mathrm{s}$ at 120 ms ($p = 0.0001$, paired permutation test).

### Repository Layout

| Path | Contents |
|---|---|
| `robosimu/proprioception.py` | Coarse quantized end-range tension sensor $\psi(q)$ and `ProprioceptiveObservation` firewall |
| `robosimu/proprioceptive_governor.py` | Proposed master controller `PV-Governor` (`pvg`), RBF Jacobian interpolation, developmental schema calibration |
| `robosimu/perceptual_governor.py` | Visual-only ablation `PerceptualGovernor` (`pg`, pixels + timestamps only) |
| `robosimu/margin.py` | Exact discrete sampled-data $1/e$ non-oscillation boundary analysis |
| `robosimu/simulator.py` | Two-rate plant (1 kHz joint servo, 100 Hz delayed stereo vision, `enforce_fov`, proprioceptive lag) |
| `robosimu/stereo.py`, `v43.py` | Pinhole stereo rig, looming cues, 2-DOF neck, `TimestampedObservation` firewall |
| `robosimu/controllers.py`, `literature.py` | Variant (`governor`, `hlsl`, `hdap`) and baseline (`pid`, `lqr`, `fixed`, `smith`, `simc`, `mjf`) controllers |
| `models/` | `six_axis_arm.json`, `human_arm.json` (DH parameters, masses, per-joint motor specs) |
| `scripts/` | Experiment (`run_e6_proprioceptive.py`, `run_literature_models.py`, etc.), figure, and check scripts |
| `reports/` | Reproducible outputs (`E6/`, `R2/`, `R3/`, CSV/JSON/MD) |
| `figures/` | Publication figures (`figures/v4/`) and interactive EN/TR 3D browser workbenches |
| `tests/` | Firewall, margin theory, and end-to-end acceptance gates (`test_proprioceptive_governor.py`, `test_no_oracle_reach.py`, `test_margin.py`) |

### Reproduce All Tables and Figures

```bash
git clone https://github.com/iskenderozkul/robosimu.git
cd robosimu
pip install -e ".[dev]"

pytest -q tests/test_margin.py tests/test_no_oracle_reach.py tests/test_proprioceptive_governor.py

python scripts/nonoscillation_bound.py                                                # Table 3
python -m robosimu.cli stereo-study models/six_axis_arm.json --out reports --seeds 10 # Tables 5–6 -> reports/stereo_singularity.md
python scripts/run_v4_shelf.py                                                        # Table 7   -> reports/v4_shelf.md
python -m robosimu.cli benchmark models/human_arm.json --out reports --seeds 10       # Table 8   -> reports/academic_benchmark.md
python scripts/retune_p_baseline.py                                                   # Table 9 (P*) -> reports/R2/retune_p.json
python scripts/run_s4_vision_modes.py                                                 # Sec. 4.4 S4 -> reports/R2/s4_vision_modes.json
python scripts/run_literature_models.py --seeds 10                                    # Table 8 (MJF, SIMC), Tables 10–11 -> reports/R3/
python scripts/run_e6_proprioceptive.py                                               # Tables 12–13 & Exp. E6 -> reports/E6/
python scripts/make_v4_figures.py                                                     # Figures 1–6 (EN) -> figures/v4/
python scripts/make_v4_model_figures.py                                               # Bilingual EN/TR schematics, Fig. 6 & chart_data_v4.json
```

### Limitations

* **Simulation only.** Rigid-body dynamics and datasheet motor models omit physical gear backlash, tendon compliance, rolling shutter, motion blur, and human participant testing; hardware validation remains necessary.
* **Coarse proprioceptive assumptions.** While no calibrated joint angles are exposed, `PV-Governor` requires monotonic end-range tension signals and weak mid-range sensitivity (`mid_slope = 0.35`) to recover from overhead mid-range-crossing postures (`reach_high`, `shelf_pre_reach`).
* **Uncompensated smoothness/delay mismatch.** On unconstrained in-FOV reaches with exact command tracking, the oracle minimum-jerk feedback baseline (`mjf`) remains smoother (LDLJ −8.0 vs −12.3) and more resilient to halved delay estimates.

### Citation

See [`CITATION.cff`](CITATION.cff). License: MIT ([`LICENSE`](LICENSE)).
