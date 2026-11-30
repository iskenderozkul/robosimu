# robosimu — Ayrıcalıklı bilgi kullanmadan görsel uzanma · Oracle-free visual reaching

[![tests](https://github.com/iskenderozkul/robosimu/actions/workflows/tests.yml/badge.svg)](https://github.com/iskenderozkul/robosimu/actions/workflows/tests.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![3D demo](https://img.shields.io/badge/3B%20sim%C3%BClasyon-taray%C4%B1c%C4%B1da%20a%C3%A7-8c3b1f)](https://iskenderozkul.github.io/robosimu/figures/human_arm_workbench.html)

> ### ▶ 3B robot simülasyonunu tarayıcıda açın · Open the 3D robot simulation in your browser
> **Türkçe:** https://iskenderozkul.github.io/robosimu/figures/human_arm_workbench.html
> **English:** https://iskenderozkul.github.io/robosimu/figures/human_arm_workbench_en.html
>
> Kurulum gerekmez. Tüm demolar: **https://iskenderozkul.github.io/robosimu/**
> Yedek bağlantı (GitHub Pages kapalıysa) · mirror: [raw.githack](https://raw.githack.com/iskenderozkul/robosimu/main/figures/human_arm_workbench.html)

[![3B laboratuvar ekran görüntüsü · 3D workbench screenshot](figures/workbench_screenshot.png)](https://iskenderozkul.github.io/robosimu/figures/human_arm_workbench.html)

*Tarayıcıdaki 3B laboratuvar: sol göz · sağ göz · 3B sahne, altta üstten ve yandan görünüş ve ayar sekmeleri. Görsele tıklayınca canlı simülasyon açılır.*
*The browser 3D workbench: left eye · right eye · 3D scene, with top and side views and the settings tabs below. Click the image to open the live simulation.*

**Dil / Language:** [Türkçe](#türkçe) · [English](#english)

---

## Türkçe

### Bu proje ne yapıyor?

Bir insan bardağa uzanırken eklem açılarını enkoderden okumaz, bardağa olan
mesafeyi santimetreyle hesaplamaz, kendi görme gecikmesini bir sayı olarak
bilmez. Görür, hareket eder, tekrar bakar, düzeltir.

Bu depo, aynı koşullarda çalışan bir robot kontrolcüsünü ve onu adil biçimde
sınayan bir simülatörü içerir. **İskender Governor** (bizim model; Algısal 1/e
Hız Yöneticisi, kodda `PerceptualGovernor`, `pg`) yalnızca iki kameradaki el ve hedefin **piksel koordinatlarını**
ve **zaman damgalarını** alır. Eklem açısını, analitik Jacobian'ı, metrik
mesafeyi ve gerçek gecikmeyi **hiç görmez**. Bu bir testle tip düzeyinde
denetlenir. Kendi görüntü Jacobian'ını ve servo gecikmesini 2,6 saniyelik bir
öz-tanılama hareketiyle (İng. *motor babbling*) öğrenir ve şu kazancı uygular:

```
k = (1/e) / δ_eff ,    δ_eff = δ_obs + L + (n−1)T/2 + T/2
```

`δ_obs` zaman damgalarından ölçülen gecikme, `L` öğrenilen servo gecikmesi,
`(n−1)T/2` n karelik algısal ortalamanın grup gecikmesi, `T/2` örnekleme
tutmasıdır.

### Neden 1/e? (v6 teorisi)

Gecikmeli bir integratörde `k·δ ≤ 1/e`, aşmasız (monoton) yaklaşımın klasik
sınırıdır. v6'da bunu örneklenmiş döngü için **kesin olarak** hesapladık
([`robosimu/margin.py`](robosimu/margin.py),
[`reports/v6_margin_theory.md`](reports/v6_margin_theory.md)):

* n = 1 için kesin sınır `g* = dᵈ/(d+1)ᵈ⁺¹`'dir ve `k*(dT + T/2) → 1/e`.
* 8 karelik ortalamayla, kesin sınır ile yasanın kazancı 30–200 ms aralığında
  **%1,2 içinde** örtüşür (`k*·δ_eff = 0,364–0,369`). Yani `δ_eff` keyfi değildir:
  yasayı kesin sınırın **üzerine** yerleştirir.
* Öğrenilen Jacobian hatalıysa her mod, `M = J·Ĵ⁺` matrisinin bir özdeğeri λ
  ile ölçeklenir. **λ > 1 aşma**, **λ < 1 yavaş eksen** demektir. Bu tek
  mekanizma, gecikme terimi kaldırıldığında gözlenen aşmayı öngörür
  (60 ms: tahmin %12,2, gözlenen %11,6; 150 ms: %46,7 ve %41,9).

![v6 teori](figures/v6/fig_v6_margin.png)

### Ana sonuç (6 eksenli kol, 12 bağımsız hedef × 2 gürültü tohumu)

| gecikme | ① İskender Governor (bizim model) | ② ayrıcalıklı bilgili 1/e yöneticisi (referans) | ③ 30 ms'de ayarlı PID |
|---|---|---|---|
| 30 ms  | %100 yerleşme, en büyük aşma %3,5 | %92, %18,6 | %83, %29,7 |
| 60 ms  | %100, %2,8 | %100, %9,9 | %58, %53 |
| 100 ms | %100, %2,0 | %100, %5,3 | %17, %135 |
| 150 ms | %100, %0,9 | %100, %3,7 | %0, %211 |
| 200 ms | %92 (iki tohumda aynı hedef, 6,1–6,3 mm), %0,6 | %100, %3,0 | %0, %251 |

**Bedeli:** İskender Governor 60–200 ms'de ayrıcalıklı bilgili 1/e yöneticisinden 1,9–3,1 kat
yavaştır. **Dürüst karşılaştırma:** bu kol için ayrı hedeflerde yeniden ayarlanan
sabit kazanç (k = 1,5 s⁻¹, ayrıcalıklı bilgi girdili) de aynı güvenilirlikte ve daha
hızlıdır. Zayıflığı bitkidir: servo 5 rad/s'ye yavaşlatılınca başarısı %75–88'e
düşer, İskender Governor ise gecikmesini yeniden öğrenip %100'de kalır. Kesintili
(sakkadik) bakışta ayrıcalıklı bilgili 1/e yöneticisi %69'a kadar aşar, İskender Governor
efferent-kopya ileri modeliyle %3,1'in altında kalır.

### Kamera hızı (fps) artarsa ulaşma kalitesi artar mı? (v8)

Evet, ama bir noktaya kadar ([`reports/v8_framerate.md`](reports/v8_framerate.md), 480 uzanma, `python scripts/run_v8_framerate.py`).

| fps | öğrenilen servo gecikmesi L | başarı (60 / 150 ms) | en büyük aşma (60 / 150 ms) |
|---|---|---|---|
| 15 | 0 ms | %79 / %50 | %31,9 / %34,0 |
| 30 | 10 ms | %100 / %100 | %6,6 / %6,1 |
| 60 | 25 ms | %100 / %100 | %7,0 / %6,6 |
| 100 | 50 ms | %100 / %96 | %2,6 / %0,8 |
| 200 | 50 ms | %100 / %100 | %3,6 / %2,6 |

15 fps'de bir kare (67 ms) servo gecikmesinden (50 ms) uzundur; gecikme öğrenilemez ve kazanç fazla seçilir. 30 fps'den itibaren tüm uzanmalar başarılıdır; en az aşma servo gecikmesinin doğru öğrenildiği 100–200 fps'dedir. 100 → 200 fps az şey değiştirir: etkin gecikmenin %85–95'i görüntü gecikmesi ve servo gecikmesidir.

### Neyi neyle karşılaştırıyoruz?

| Model | Grup | Kısa açıklama |
|---|---|---|
| ① **İskender Governor** (`pg`, Algısal 1/e Hız Yöneticisi) | **Bu çalışma (bizim model)** | Yalnız piksel ve zaman damgası alır; gecikmeyi ve kendi kolunu kendisi öğrenir |
| ② Ayrıcalıklı bilgili 1/e yöneticisi (`governor`) | Referans | Literatürde bilinen 1/e gecikme sınırı k = 1/(e·δ); metrik hata, analitik Jacobian ve gerçek gecikmeyle çalışır |
| HLSL, İnsan-HDA, Biyo-Pulse | Benmerkezli stereo + gecikme yönetimli modellerimiz | HLSL: İnsansı Stereo Yaklaşma Algısı. HDA: İnsansı Dinamik Yaklaşım. Benmerkezli stereo + görünür boyut füzyonuna yumuşak başlangıç rampası, genlik ve evre ölçekli hız tavanları ekler; v0.9.0 benmerkezli görsel-motor uzanma makalesinde değerlendirilir (aşağıya bakın) |
| PID, LQR, Sabit kazanç P | Literatür (rakip) | PID: Oransal–İntegral–Türevsel kontrolcü. LQR: Doğrusal Karesel Düzenleyici. P: görsel servonun klasik oransal yasası |

### 3B simülasyon (tarayıcıda)

| demo | ne gösterir |
|---|---|
| [**İnsansı kol 3B laboratuvarı**](https://iskenderozkul.github.io/robosimu/figures/human_arm_workbench.html) | Sol göz · sağ göz · 3B sahne; üstten ve yandan görünüş; gövde dönüşü, bilek yönelimi, tek/çift göz, hareketli baş ve hareket paralaksı, tekillik ölçüsü; makale deneylerini toplu oynatan benchmark, animasyonlu 3B örnek ve açıklamalı matematik kartları |
| [Altı eksenli kol görüntüleyici](https://iskenderozkul.github.io/robosimu/figures/arm_viewer.html) | Makalenin ana kolu, eklem kaydırıcıları |
| [Ayrıcalıklı bilgi kullanmayan 1/e laboratuvarı (2B)](https://iskenderozkul.github.io/robosimu/figures/v5_oracle_free_lab.html) | Gecikme terimi, öğrenilen gecikme, Broyden ve c kazancıyla canlı ablasyon |

**Makale deneylerini izleyin.** Laboratuvarın 5. sekmesindeki *Makale deneylerini izle* kartı (üstteki *📊 Akademik Benchmark* düğmesi de oraya götürür) makalenin rastgele çalışma hacmi protokolünü (§8.11, Tablo 14) aynı hedefler, başlangıç duruşları ve gürültü tohumlarıyla toplu olarak oynatır. Çalışma hacmi dört bölgeye ayrılır: Z1 yakın, Z2 orta, Z3 sınır ve Z4 erişilemez. Kol rastgele bir duruştan bölgedeki rastgele bir hedefe uzanır ve her hedef dört kontrolcüyle art arda denenir. Üç set seçilebilir: iki göz ve 60 ms ile 48 animasyonlu uzanma, tek göz ve 150 ms ile 48 animasyonlu uzanma, ya da Tablo 13'ün tam protokolü olan 2304 uzanmanın animasyonsuz hızlı hesabı. Başlat, Duraklat, Durdur ve Atla düğmeleri ile hız seçeneği vardır. Sonuçlar makaledeki değerlerin yanında birikir ve CSV olarak indirilebilir.

Aynı sayfadaki *3B örnek* paneli, İskender Governor'ın (bizim model) sabit bir uzanmasını otomatik canlandırır. İki göz ve görüş çizgileri sahnede görünür; sağdaki denklemler (δ<sub>eff</sub>, k, retinal hata, q̇, w(q)) her karede yeniden hesaplanır.

![3B örnek: İskender Governor (bizim model) uzanması ve canlı hesap](figures/kin3d_example.png)

**Python render'ı (GIF) hakkında.** Aşağıdaki animasyon tarayıcı laboratuvarından değil, Python simülatörünün
çevrimdışı çiziminden gelir (`python -m robosimu simulate models/human_arm.json --posture hanging_natural --target "0.45 0.0 1.10" --controller governor --delay 0.06`).
Kullanılan kontrolcü **ayrıcalıklı bilgili 1/e yöneticisi (referans)**'dır (metrik hata ve gerçek gecikme alır); bizim model İskender Governor **değildir**.
Yalnızca insansı kol modelinin sarkık duruştan rafa uzanmasını ve bitki dinamiğini göstermek içindir.

![Python render: ayrıcalıklı bilgili 1/e yöneticisi (referans), insansı kol, 60 ms](figures/human_reach_shelf.gif)

Laboratuvardaki diğer kontrolcüler metrik 3B geri çatım, gerçek gecikme ve eklem
açısı alır; tork ve enerji gibi bazı göstergeler basitleştirilmiş modellerdir.
Keşif içindir; makaledeki sayılar Python betiklerinden gelir.

### Tek komutla yeniden üretim

```bash
git clone https://github.com/iskenderozkul/robosimu.git
cd robosimu
pip install -e ".[dev]"
python scripts/run_v5.py                 # devam ettirilebilir; reports/v5_results.jsonl
python scripts/make_v5_figures.py        # figures/v5/*.png, reports/v5_summary_table.csv
python scripts/verify_margin_theory.py   # v6 teori şekli ve raporu (simülatör gerekmez)
pytest tests/test_margin.py tests/test_no_oracle_reach.py   # kabul kapısı
```

### Benmerkezli stereo görü ve gecikmeden türetilen hız yönetimi makalesi (`v0.9.0`): tüm tablo ve şekillerin yeniden üretimi

*"Reflecting human-like visuomotor behavior in robotic reaching via egocentric stereo vision and delay-derived speed governance: sampled-data analysis and simulation benchmark"* başlıklı çalışmada; benmerkezli stereo başlık (disparite + görünür boyut füzyonu ve boyun ötelemeli tek göz kalibrasyonu), örneklenmiş veri salınımsızlık analizi (`δ_eff = δ + nT/2`), HDA kontrolcüsü ve tork/sınır ağırlıklı DLS eşlemesi değerlendirilir. Makaledeki her tablo ve şekil aşağıdaki komutlarla bire bir yeniden üretilir:

```bash
python scripts/nonoscillation_bound.py                                                # Tablo 3  (kesin örneklenmiş salınımsızlık sınırı)
python -m robosimu.cli stereo-study models/six_axis_arm.json --out reports --seeds 10 # Tablo 5–6 -> reports/stereo_singularity.md
python scripts/run_v4_shelf.py                                                        # Tablo 7   -> reports/v4_shelf.md
python -m robosimu.cli benchmark models/human_arm.json --out reports --seeds 10       # Tablo 8   -> reports/academic_benchmark.md
python scripts/retune_p_baseline.py                                                   # Tablo 9 (P*) -> reports/R2/retune_p.json
python scripts/run_s4_vision_modes.py                                                 # Bölüm 4.4 S4 10-tohum görü kipi -> reports/R2/s4_vision_modes.json
python scripts/run_literature_models.py --seeds 10                                    # Tablo 8 (MJF, SIMC), Tablo 10–11 -> reports/R3/
python scripts/make_v4_figures.py                                                     # Şekil 1–5 ve grafik verileri -> figures/v4/
```

Yazılımdaki kontrolcü karşılıkları: HDA = `hdap`, HLSL = `hlsl`, basamak başlangıçlı yönetici = `governor`, minimum sarsıntılı geri besleme (Hoff–Arbib + eferans kopyası öngörücüsü) = `mjf`, SIMC P = `simc`, Smith öngörücüsü = `smith`, senaryo başına yeniden ayarlı P\* = `fixed` (`--k`). **Ardıl modele geçiş gerekçesi:** Aynı bilgiyi alan eferans kopyası öngörücülü `mjf` referansı HDA'dan daha pürüzsüz ve eksik tahmin edilen gecikmeye karşı daha dayanıklı çıkmış (`reports/R3/`); bu bulgular, gecikmeyi zaman damgalarından ölçen, servo gecikmesini öğrenen ve eferans kopyası ileri modeli kullanan ayrıcalıklı bilgisiz İskender Governor'a (`robosimu/perceptual_governor.py`) geçişi motive etmiştir. Tarayıcı laboratuvarındaki beş senaryolu kıyaslama bu protokolün basitleştirilmiş bir karşılığıdır; makaledeki tüm sayılar yukarıdaki Python komutlarından gelir.

### Dürüst sınırlar

* **Yalnız simülasyon.** Motor modelleri katalog düzeyindedir; sürtünme ve
  boşluk (backlash) bir test düzeneğinden tanımlanmamıştır.
* Kesin sınır skaler, doğrusal bir döngü içindir. Gerçek bitkide hız/ivme
  sınırları ve Jacobian hatası vardır; teori bir **mekanizma** verir, ispat değil.
* Eklem sınırları ele alınmıyor: sınıra çarpan eklem öğrenilen Jacobian'ı geçersiz kılar.
* Tek göz, ancak boyut oranı biliniyorsa çalışır; %5 hata derinliği yanlış öğretir.

---

## English

### What this is

A person reaching for a cup does not read joint angles, does not compute the
distance in centimetres and does not know their own visual latency as a number.
This repository contains a controller that works under the same restrictions,
and a simulator that tests it fairly.

**İskender Governor** (our model; the perceptual 1/e speed governor, `robosimu/perceptual_governor.py`, `pg`) receives
**only** the pixel coordinates of hand and target in two cameras plus
capture/arrival timestamps (`TimestampedObservation`). It never reads joint
angles, the analytic Jacobian, metric distances or the true delay; a test checks
the packet type and the controller interface. It learns its image Jacobian and
servo lag from a 2.6 s babbling routine and commands

```
k = (1/e) / δ_eff ,    δ_eff = δ_obs + L + (n−1)T/2 + T/2
```

### Why 1/e (v6 theory)

`k·δ ≤ 1/e` is the classical boundary between monotone and oscillatory decay of
a delayed integrator. v6 computes the **exact** boundary of the sampled loop
(`robosimu/margin.py`, `reports/v6_margin_theory.md`):

* for n = 1 the exact gain is `g* = d^d/(d+1)^(d+1)` and `k*(dT + T/2) → 1/e`;
* with 8-frame averaging the exact boundary and the law agree **within 1.2 %**
  over 30–200 ms (`k*·δ_eff = 0.364–0.369`), so `δ_eff` puts the law on the
  exact boundary rather than below it;
* a wrong body schema scales each closed-loop mode by an eigenvalue λ of
  `M = J Ĵ⁺`: **λ > 1 predicts overshoot, λ < 1 predicts a slow axis**. This
  single mechanism predicts the removed-delay ablation (60 ms: 12.2 % predicted
  vs 11.6 % observed; 150 ms: 46.7 % vs 41.9 %).

### Main result (six-axis arm, 12 independent targets × 2 noise seeds, 0.25 px noise)

| delay | ① İskender Governor (our model) | ② oracle 1/e governor (reference) | ③ PID tuned @30 ms |
|---|---|---|---|
| 30 ms  | 100 % settle, max OS 3.5 % | 92 %, 18.6 % | 83 %, 29.7 % |
| 60 ms  | 100 %, 2.8 % | 100 %, 9.9 % | 58 %, 53 % |
| 100 ms | 100 %, 2.0 % | 100 %, 5.3 % | 17 %, 135 % |
| 150 ms | 100 %, 0.9 % | 100 %, 3.7 % | 0 %, 211 % |
| 200 ms | 92 % (same target fails on both seeds, 6.1–6.3 mm), 0.6 % | 100 %, 3.0 % | 0 %, 251 % |

**Price:** 1.9–3.1× slower than the oracle 1/e governor at 60–200 ms.
**Honest comparison:** a fixed gain retuned for this arm on separate tuning
targets (k = 1.5 s⁻¹, oracle inputs) is just as reliable (100 %, max overshoot
4.6–6.0 %) and faster. Its weakness is the plant: with the joint servo slowed to
5 rad/s and no retuning it drops to 75–88 % success and 11–14 % overshoot, while
İskender Governor re-learns its lag (75 ms) and keeps 100 %. With intermittent,
saccade-like vision the oracle 1/e governor overshoots up to 69 %; İskender
Governor with its efference-copy forward model stays at or below 3.1 %.
Details: `reports/v5_summary.md`, `reports/v5_tune_fixed.jsonl`,
`reports/v5_plant_shift.jsonl`, `reports/v5_intermittent_gaze.jsonl`.

### Does a faster camera (higher fps) improve reaching? (v8)

Yes, but only up to a point ([`reports/v8_framerate.md`](reports/v8_framerate.md), 480 reaches, `python scripts/run_v8_framerate.py`).

| fps | identified servo lag L | success (60 / 150 ms) | max overshoot (60 / 150 ms) |
|---|---|---|---|
| 15 | 0 ms | 79 % / 50 % | 31.9 % / 34.0 % |
| 30 | 10 ms | 100 % / 100 % | 6.6 % / 6.1 % |
| 60 | 25 ms | 100 % / 100 % | 7.0 % / 6.6 % |
| 100 | 50 ms | 100 % / 96 % | 2.6 % / 0.8 % |
| 200 | 50 ms | 100 % / 100 % | 3.6 % / 2.6 % |

At 15 fps one frame (67 ms) is longer than the servo lag (50 ms), so the lag cannot be identified and the gain is set too high. From 30 fps on every reach succeeds; the lowest overshoot comes at 100–200 fps, where the lag is identified correctly. 100 → 200 fps changes little: 85–95 % of the effective delay is image delay and servo lag.

### What is compared with what?

| Model | Group | In short |
|---|---|---|
| ① **İskender Governor** (`pg`, perceptual 1/e speed governor) | **This work (our model)** | Pixels and timestamps only; learns its delay and its arm itself |
| ② Oracle 1/e governor (`governor`) | Reference | The 1/e delay bound known from the literature, k = 1/(e·δ), given metric error, analytic Jacobian and true delay |
| HLSL, Human-HDA, Bio-Pulse | Egocentric stereo + delay-governed models | HLSL: human-like stereo looming; HDA: human-like dynamic approach; combine egocentric stereo + looming fusion with smooth onset, amplitude-scaled caps, and proximal-to-distal joint limits; evaluated in the v0.9.0 egocentric visuomotor reaching manuscript (see below) |
| PID, LQR, Fixed gain P | Literature (baselines) | PID: proportional–integral–derivative; LQR: linear quadratic regulator; P: classical proportional visual-servo law |

### Interactive 3D simulation

| demo | what it shows |
|---|---|
| [**Human-like arm 3D workbench**](https://iskenderozkul.github.io/robosimu/figures/human_arm_workbench.html) | left eye · right eye · 3D scene; top and side views; trunk yaw, wrist orientation, one or two eyes, moving head with motion parallax, singularity measure; batch replay of the paper's experiments, animated 3D example, annotated maths cards |
| [Six-axis arm viewer](https://iskenderozkul.github.io/robosimu/figures/arm_viewer.html) | the paper's main arm with joint sliders |
| [Oracle-free 1/e lab (2D)](https://iskenderozkul.github.io/robosimu/figures/v5_oracle_free_lab.html) | toggle the delay term, learned lag, Broyden and the gain c to see the ablation live |

**Watch the paper's experiments.** The *Makale deneylerini izle* card in tab 5 of the workbench (also reached with the *📊 Akademik Benchmark* button) replays the randomised-workspace protocol of the paper (§8.11, Table 14) with the same targets, start postures and noise seeds. The workspace is split into four shells: Z1 near, Z2 middle, Z3 boundary and Z4 unreachable. The arm reaches from a random posture to a random target in a shell, and each target is tried by four controllers in a row. Three sets are available: 48 animated reaches with two eyes at 60 ms, 48 animated reaches with one eye at 150 ms, or a fast, non-animated run of the full 2304-reach Table 13 protocol. Start, pause, stop, skip and speed controls are provided; results accumulate next to the paper's values and can be exported as CSV.

The *3D example* panel animates a fixed reach of İskender Governor (our model) with both eyes and their sight lines; the equations beside it (δ<sub>eff</sub>, k, retinal error, q̇, w(q)) are recomputed every frame.

**About the GIF.** The animation below is an offline render of the Python simulator, not the browser
workbench. Its controller is the **oracle 1/e governor** (reference; metric error and true delay), **not** our model İskender Governor;
it only illustrates the human-like arm model reaching from a hanging posture to a shelf.

![Python render: oracle 1/e governor (reference), human-like arm, 60 ms](figures/human_reach_shelf.gif)

The workbench is available in Turkish and English. Its other controllers receive metric 3D
reconstructions, the true delay and joint angles, and some displayed quantities
(torque, energy) use simplified models; it is meant for exploration. Numbers in
the paper come from the Python scripts. `figures/human_arm_workbench.html` is the maintained
version of the workbench; the generator template in `robosimu/workbench_html.py` is older and does
not yet contain the randomised-workspace benchmarks, so do not overwrite the HTML by regenerating it.

### Reproduce

```bash
git clone https://github.com/iskenderozkul/robosimu.git
cd robosimu
pip install -e ".[dev]"
python scripts/run_v5.py                 # resumable; writes reports/v5_results.jsonl
python scripts/make_v5_figures.py        # writes figures/v5/*.png and reports/v5_summary_table.csv
python scripts/verify_margin_theory.py   # v6 theory figure and report (no simulator needed)
pytest tests/test_margin.py tests/test_no_oracle_reach.py   # acceptance gate
```

Robustness, plant-shift, intermittent-gaze and encoderless runs:
`scripts/run_v5_robustness.py`, `scripts/run_v6_encoderless.py`.

### Repository layout

| path | content |
|---|---|
| `robosimu/perceptual_governor.py` | the oracle-free controller |
| `robosimu/margin.py` | exact-boundary theory (v6), pure NumPy |
| `robosimu/simulator.py` | two-rate plant: 1 kHz joint servo, 100 Hz delayed stereo vision; encoderless drive mode |
| `robosimu/stereo.py`, `v43.py` | pinhole stereo rig, neck, `TimestampedObservation` firewall |
| `robosimu/controllers.py` | fixed, adaptive, Smith, Broyden, PID, LQR, governor baselines |
| `robosimu/literature.py` | literature reference controllers (`SimcProportional`, Hoff–Arbib `MinimumJerkFeedback` + efference-copy predictor) and `ldlj` smoothness metric |
| `robosimu/pulse_look.py` | look–pulse–brake controller for the encoderless plant |
| `models/` | `six_axis_arm.json`, `human_arm.json` (DH, masses, per-joint motors) |
| `scripts/` | experiment, figure and theory scripts |
| `reports/` | raw results (CSV/JSONL), summaries, statistics |
| `figures/` | paper figures and the interactive HTML simulations |
| `docs/` | design notes (Turkish): theory, assumptions, human speed profiles |

### The simulator in brief

Dependency-light (NumPy + Pillow; no ROS, PyBullet or SciPy): DH forward and
inverse kinematics; link-Jacobian Newton–Euler inverse dynamics; DC, BLDC and
stepper drive models with gearbox, current limit, torque ramp and regeneration;
a two-rate plant (1 kHz joint servo under a 15–100 Hz visual loop); delayed,
noisy stereo pixels; academic scenarios (delay, frame rate, anisotropic noise,
jitter, delay jumps, Fitts) with bootstrap and Wilson intervals, paired
permutation tests and Holm correction. Every joint of a model may carry a
different motor; see `models/README.md` for the JSON format.

```bash
python -m robosimu validate models/six_axis_arm.json
python -m robosimu simulate models/human_arm.json --posture hanging_natural \
    --target "0.45 0.0 1.10" --controller governor --delay 0.06 --gif figures/reach.gif
python -m robosimu scenarios models/six_axis_arm.json --out reports --seeds 5 --reaches 6 --jobs 8
python -m robosimu motor-compare models/six_axis_arm.json --out reports
```

### Egocentric stereo visuomotor reaching manuscript (`v0.9.0`): full reproduction of tables and figures

The manuscript *"Reflecting human-like visuomotor behavior in robotic reaching via egocentric stereo vision and delay-derived speed governance: sampled-data analysis and simulation benchmark"* evaluates an egocentric stereo head (binocular disparity + apparent-size fusion and monocular neck-translation scale calibration), sampled-data non-oscillation bounds (`δ_eff = δ + nT/2`), the HDA controller, and torque/limit-weighted DLS across six-axis industrial and human-scale arms. Every table and figure is reproduced by:

```bash
python scripts/nonoscillation_bound.py                                                # Table 3  (exact sampled non-oscillation boundary)
python -m robosimu.cli stereo-study models/six_axis_arm.json --out reports --seeds 10 # Tables 5–6 -> reports/stereo_singularity.md
python scripts/run_v4_shelf.py                                                        # Table 7   -> reports/v4_shelf.md
python -m robosimu.cli benchmark models/human_arm.json --out reports --seeds 10       # Table 8   -> reports/academic_benchmark.md
python scripts/retune_p_baseline.py                                                   # Table 9 (P*) -> reports/R2/retune_p.json
python scripts/run_s4_vision_modes.py                                                 # Sec. 4.4 S4 10-seed vision modes -> reports/R2/s4_vision_modes.json
python scripts/run_literature_models.py --seeds 10                                    # Table 8 (MJF, SIMC), Tables 10–11 -> reports/R3/
python scripts/make_v4_figures.py                                                     # Figures 1–5 & chart data -> figures/v4/
```

Controller identifiers in the package: HDA = `hdap`, HLSL = `hlsl`, step-onset governor = `governor`, minimum-jerk feedback (Hoff–Arbib + efference-copy predictor) = `mjf`, SIMC P = `simc`, Smith predictor = `smith`, per-scenario retuned P\* = `fixed` (`--k`). **Why this stage motivated the oracle-free successor:** given identical inputs, the literature reference (`mjf`) achieved smoother trajectories and higher robustness to underestimated latency (`reports/R3/`), motivating the oracle-free İskender Governor (`robosimu/perceptual_governor.py`, v5–v8) which measures latency from timestamps, identifies servo lag via motor babbling, and incorporates an efference-copy forward model. The five-scenario benchmark in the browser workbench is a simplified exploration counterpart; all manuscript numbers are generated by the Python commands above.

### Limitations

* **Simulation only.** Motor models are datasheet-level; friction and backlash
  are not identified from a rig. No hardware validation is claimed.
* The exact boundary is for a scalar linear loop; the plant adds rate and
  acceleration limits and schema error. The theory gives a mechanism, not a proof.
* Joint limits are not handled: a joint at its limit invalidates the learned Jacobian.
* One-eye reaching works only when the size ratio is known; a 5 % error converges to the wrong depth.

### Citation

See [`CITATION.cff`](CITATION.cff). License: MIT ([`LICENSE`](LICENSE)).
