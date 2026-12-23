# Neural and differentiable synthesis of percussion: what was tried, what worked, what is usable

Compiled 2026-12-21. Research only: nothing installed, no datasets or weights downloaded.

**How to read the evidence tags**
- **[READ]** I read the relevant part of the paper or page itself.
- **[PART]** I keyword-searched the full text and read the matching passages, not the whole paper.
- **[ABS]** Abstract, programme entry or search snippet only.
- **[INF]** My inference. No source says it directly.

Method limit: the deep-research skill's `researcher.md` could not be read (blocked by a read setting), so its format rules were not followed.

---

## 1. Short version

1. **The planned architecture already exists in small form.** Shier et al. (NIME 2024) train a 590-parameter network that outputs *changes to a hand-made preset* of a differentiable 14-parameter 808-style snare. It learns from about 85 hits in minutes. Code and a C++ plugin are Apache-2.0. A plain *linear* map did about as well as the networks.
2. **I found nobody who does velocity + random per-hit latents for one-shot drums.** GAN, diffusion and codec one-shot models do not take velocity. The hit-to-hit part is ours to invent and test.
3. **The same lead author's group later dropped gradient descent** for a genetic algorithm plus nearest-neighbour lookup (NIME 2025). Reasons: DDSP only works with differentiable synths, and the losses were not good enough. Envelopes still mapped badly.
4. **Do not learn mode frequencies from a spectral loss.** Measure them first, share them across all hits of one drum, then learn gains, decays and noise. Several independent sources agree.
5. **Loss choice matters.** On this very 808 synth, JTFS beat every multi-scale spectral (MSS) loss on FAD and transient loudness. MSS needs sample-accurate onset alignment; once aligned it is competitive on decay. Log-magnitude compression hurt modal-plate fitting in two 2026 studies (overlapping authors).
6. **The attack is the hard part.** The only "listeners could not tell" result for drums is a sum-of-sinusoidal-peaks attack (Kirby & Sandler 2020), and only for part-synthesised sounds. No head-to-head comparison of attack methods exists.
7. **Always compare against simple sample playback / nearest neighbour.** In the closest few-shot modal study it nearly matched the learned model.

---

## 2. Differentiable DSP drum models

### 2.1 Real-time Timbre Remapping with Differentiable DSP (Shier, Saitis, Robertson, McPherson, NIME 2024) [READ]
https://arxiv.org/abs/2407.04547 : closest match to our design

| Item | Detail |
|---|---|
| Synth | 808-style snare: 2 sine oscillators with frequency and envelope FM, high-passed noise (differentiable biquad), exponential decays, tanh output. 14 parameters |
| Network input | 3 onset features (RMS, spectral centroid, flatness) over 256 samples |
| Network output | Parameter **modulations added to a preset**, not absolute values |
| Sizes | Linear; MLP 1x32 = **590 parameters**; MLP 3x64 = **9.5k parameters** |
| Data | 48 snare performances, 50-120 hits each (median **85**). One model per performance and preset (240 per variant) |
| Training | 250 epochs, Adam. Under 2 min on an RTX 2080 Ti, about 13 min on an M1 CPU |
| Loss | L1 on **feature differences** from a reference hit (median loudness): loudness, centroid, flatness, temporal centroid, split into transient and sustain |

Results (test error, preset -> linear / MLP / large MLP, with direct per-hit optimisation as the floor):

| Feature | Preset | Linear | MLP | Large | Direct |
|---|---|---|---|---|---|
| Transient loudness | 19.6 | 1.196 | 0.962 | 1.016 | 0.473 |
| Sustain loudness | 60.8 | 2.662 | 2.131 | 2.083 | 1.244 |

- The authors report the MLPs were **not significantly better than the best linear model**.
- No formal listening test. One drummer liked that it no longer sounded like a retriggered sample, but variation in the noise high-pass cutoff/Q was over-strong and felt random.
- Frequency gradients were uninformative, so frequency modulation was damped by 1e-3. Results depend strongly on the starting preset.
- **Difference from us:** its input is audio features of a real hit, not velocity plus random numbers. It reproduces variation present in the input; it does not generate variation.

### 2.2 Designing Percussive Timbre Remappings (Shier, Constanzo, Saitis, Robertson, McPherson, NIME 2025) [READ]
https://nime.org/proc/nime2025_66/ (PDF: https://instrumentslab.org/data/andrew/shier_nime2025.pdf)

- Replaced gradient descent with a **genetic algorithm** (population 100, 25 iterations, about 2,500 synth renders, about 20 min) and nearest-neighbour corpus lookup. Works with any synth.
- Unique solutions for only about 40% of 267 target hits.
- Players want consistency, but not too much of it: noisy mappings and too little variation were both disliked.
- The 808 snare gave surprising results because of volatile pitch and excess noise.
- **Tying output loudness directly to input loudness helped broadly.**
- **Time-varying shape (envelopes) mapped poorly.** Good results needed hand-tuned parameter ranges.

### 2.3 DrumBlender: Differentiable Modelling of Percussive Audio with Transient and Spectral Synthesis (Shier et al., Forum Acusticum 2023) [READ]
https://arxiv.org/abs/2309.06649

- Sines (up to 64, from **non-learned** peak tracking) + filtered noise (learned encoder, 128 bands) + transient (FiLM-conditioned TCN: 8 blocks, 32 channels, 128-d embedding).
- Data: 25k commercial one-shots, 48 kHz, 2 s. MR-STFT loss. Up to 48 h on a V100. I found no parameter count.

| All sounds | MSS | LSD | Onset (flux) error |
|---|---|---|---|
| Sines + noise | 0.92 | **1.20** | 152.6 |
| TCN(sines) + noise | **0.85** | 1.36 | 128.8 |
| TCN(sines) + sines + noise | 0.86 | 1.39 | **123.4** |

- The TCN improved onsets for kick (470.4 -> 364.6), snare (84.0 -> 54.4) and tom (185.0 -> 167.0), but made log-spectral distance worse. Informal listening found comb-filter-like artefacts in the decay.
- **For cymbals, plain sines + noise was best** (onset error 10.3).
- No formal listening test, no velocity. Not fully differentiable, because sinusoid frequencies come from analysis.
- **Repository and weights have no licence: not usable.**

### 2.4 The Inverse Drum Machine (Torres, Peeters, Richard, 2025) [READ]
https://arxiv.org/abs/2505.03337

- White noise -> FiLM TCN (12 layers, 48 channels, about 1.3 s receptive field) x learned exponential envelope, conditioned on kit and drum class. Whole model 542.1K parameters, 44.1 kHz.
- **Velocity only scales volume.** No hit-to-hit variation. LSD: kick 1.84, snare 1.83.
- D-Composer (Oct 2026) criticises it for poor generalisation and no variation within a class. https://arxiv.org/abs/2610.22535 [PART]

### 2.5 Sines, Transient, Noise Neural Modeling of Piano Notes (Simionato & Fasciani) [READ]
https://arxiv.org/abs/2409.06513 : piano, but the best evidence for velocity-conditioned STN on tiny data

- **One model per key, 7 recorded velocities per note**, the middle velocity held out. Parts separated beforehand and trained separately.
- Sizes: quasi-harmonic 7,601; transient 5,589; noise 484 parameters. 24 kHz.
- Transient: velocity -> **1,300-point DCT vector** -> inverse DCT, trained with MR-STFT in the DCT domain.
- MUSHRA with 20 trained musicians: **clearly distinguishable from the real piano** (large effect, |d| = 1.00), and only slightly better than the anchor on single notes (0.25).
- Most of the error was in the **attack**, and DCT prediction got worse at high frequencies.
- Code is LGPL-3.0, so take the idea only.

### 2.6 Rescuing Performance from the Demo (Shier et al., AIMC 2026) [PART]
https://arxiv.org/abs/2609.08587 : gesture recognition and mapping, not synthesis. Uses very small networks and nearest-neighbour lookup for timbre. No licence in the repository.

---

## 3. Modal, resonator and physical approaches

### 3.1 Kirby & Sandler: classical, but the most drum-specific strike-strength work
**Advanced Fourier decomposition for realistic drum synthesis (DAFx 2020)** [READ]
https://dafx2020.mdw.ac.at/proceedings/papers/DAFx2020_paper_66.pdf

- Modes as chirps (pitch glide) + attack as a **sum of sinusoidal peaks**, each with height, width and centre.
- ABX, 5 drummers x 25 trials: tom with synthetic fundamental 62/125 correct (49.6%); floor tom with synthetic content above 2 kHz 67/125 (53.6%, p = 23.7%). Low-passed anchor: 123/125.
- **Caveat:** only *part* of each sound was synthetic. This is not proof that a fully synthetic drum passes.
- **Attack-peak parameters are modelled as probability distributions, so new attacks can be drawn per hit** to avoid the machine-gun effect. This is the nearest published precedent for our per-hit randomness.
- They call filtered noise bursts only a first-order approximation of an attack.

**The evolution of drum modes with strike intensity (JASA 2021)** [ABS]
https://qmro.qmul.ac.uk/xmlui/handle/123456789/98182 (DOI 10.1121/10.0005509)
- One tom struck at **67 intensities**; modal parameters interpolated to unseen velocities and checked with null tests. I could not get the PDF. **Worth obtaining: it is the most relevant paper I could not read.**

**Developing an interactive drum model (2022)** [ABS] https://qmro.qmul.ac.uk/xmlui/handle/123456789/98560 : maps parameter evolution to one strike-intensity control.

### 3.2 Objects as Audio-Visual Modal Sound Fields (AV-MSF, 2026) [PART]
https://arxiv.org/abs/2608.05145 : not drums, but the best evidence on fitting modal sounds from 5-10 real hits

- **Frequencies and dampings are global to the object; only the gains change with hit position.** Plus static filtered noise as residual.
- Data: 20% of 30-50 hits per object, or 4 training hits (leave-one-out over 5).
- Fitting is highly non-convex. Without measured initial values, L1 rose from 0.019 to **0.045** and training could collapse. Without the noise residual, log-L1 rose from 0.927 to 5.764.
- Loss: multi-scale STFT on the full sound **plus the same loss on the early segment**.
- **Nearest-neighbour playback was very close:** L1 0.014 vs 0.013, and *better* on log-L1 (0.930 vs 0.951). The authors attribute this to symmetrical objects.
- Force was normalised out, so strike strength was **not** modelled.

### 3.3 DAFx26 Parameter Estimation Challenge (synthetic plates) [READ overview]
https://dafx26.mit.edu/assets/papers/DAFx26_challenge_76.pdf

- Physical parameters were solved to machine precision twice: neural network + short particle-swarm refinement, and CMA-ES (no training data).
- Modal parameters: frequencies (error 0.013) and decays (0.058) were recovered well, but **no method recovered individual mode gains** (every entry above 0.83). Where modes overlap, no unique answer exists.
- **[INF]** For kick and toms, fit the few low, well-separated modes. Treat dense high-frequency content (snare wires, cymbals) as noise bands, not hundreds of modes.

### 3.4 Others
- **Rigid-Body Sound Synthesis with Differentiable Modal Resonators** (Diaz et al., ICASSP 2023): network -> biquad bank, 32 modes, synthetic objects only. https://arxiv.org/abs/2210.15306 [PART]
- **Interactive Neural Resonators** (NIME 2023): real-time follow-up; user study only planned. https://arxiv.org/abs/2305.14867 [PART]
- **Fast Differentiable Modal Simulation** (Diaz & Sandler, DAFx25): strings, membranes, plates in JAX. Physical parameters are compact but more sensitive to initial values. Code is **GPL-3.0**. https://arxiv.org/abs/2505.05940 [PART]
- **Differentiable Karplus-Strong** (DAFx26): spectral losses give no useful gradient for onset time. Training on synthetic parameters alone generalised poorly to real guitar. https://arxiv.org/abs/2610.28043 [PART]
- **DiffSound**: uses optimal transport because non-overlapping peaks give zero gradient. https://arxiv.org/abs/2409.13486 [PART]
- I found no neural or differentiable *drum synthesis* paper in the DAFx25 or DAFx26 programmes (scan of titles/abstracts). https://dafx26.mit.edu/program/ , https://dafx25.dii.univpm.it/detailed-program/

---

## 4. How was the attack handled?

| Method | Evidence for | Evidence against | Cost for us |
|---|---|---|---|
| Sum of sinusoidal peaks (Kirby 2020) | ABX at chance for content above 2 kHz; can be randomised per hit | Part-synthetic only; 5 listeners; hand analysis | Computed once per hit |
| DCT vector from small net (Simionato) | 5.6k parameters, learned from about 6 velocities | Attack still the main error; listeners heard it; weak highs | Once per hit |
| TCN over sines/noise (DrumBlender) | Clear onset gain on kick, snare, tom | Damages decay; artefacts; worse on cymbals | Audio-rate network |
| tanh waveshaper (Shier 2024) | Authors found it useful for shaping transients | No ablation | Trivial |
| Filtered noise burst | Simple; best with sines for cymbals | First-order approximation only (Kirby) | Trivial |
| Real sampled attack layer | No paper found that tests it for drums | Repeats unless varied | Trivial |

**There is no head-to-head comparison.** [INF] The DCT/peak approach fits "network runs once per hit" best. A real recorded attack plus synthetic body is the sensible baseline to beat.

---

## 5. End-to-end generators

**None of the one-shot generators conditions on velocity.** StyleWaveGAN lists velocity control as future work.

| Model | Data | Output | Notes | Source |
|---|---|---|---|---|
| Neural Drum Machine 2019 | - | real-time on CPU | WAE + spectrogram inversion; called blurry by CRASH authors | https://arxiv.org/abs/1907.02637 [PART] |
| NeuroDrum 2020 | 10k Freesound, about 5k kicks | 16 kHz, 1 s | Waveform loss alone lost highs; adding STFT loss helped | https://arxiv.org/abs/1911.11853 [PART] |
| DrumGAN 2020 | about 300k proprietary | 16 kHz, 1 s | 7 timbre controls | https://arxiv.org/abs/2008.12073 [PART] |
| DrumGAN VST 2022 | 300k proprietary | 44.1 kHz, 0.55 s | FAD 1.49 (CRASH 1.91, real 0.09); descriptor controls dropped as inconsistent; variation by moving the latent | https://arxiv.org/abs/2206.14723 [PART] |
| CRASH 2021 | 300k proprietary | 44.1 kHz, about 0.48 s | Diffusion; **variations by partly re-noising a sound**; 27,000 sounds in 1.5 h on an RTX 3090 | https://arxiv.org/abs/2106.07431 [PART] |
| StyleWaveGAN 2022 | **350 real samples augmented to about 120k** | 44.1 kHz, 1.5 s, 52 sounds/s on GTX 1080 | **Fixed measured envelope per class cut FAD 6.65 -> 3.62** | https://arxiv.org/abs/2204.00907 [PART] |
| Adversarial drum synthesis 2020 | - | - | Not read | https://dafx2020.mdw.ac.at/proceedings/papers/DAFx2020_paper_45.pdf [ABS] |
| DOSE 2025 | - | codec tokens | Extra loss on the onset tokens improved results | https://arxiv.org/abs/2504.18157 [PART] |

**2026 models that take velocity make loops, not single hits,** and are offline, GPU-scale:
- Expressive drum grids -> codec tokens (E-GMD, velocity lane). https://arxiv.org/abs/2605.10281 [PART]
- Sec2Drum-DAC https://arxiv.org/abs/2605.13404 [ABS] ; Break-the-Beat https://arxiv.org/abs/2605.14555 [ABS]
- MiDiff enhances degraded drum audio using MIDI. Real velocities helped; corrupted MIDI was worse than none. https://arxiv.org/abs/2610.38619 [PART]
- **Data warning:** E-GMD audio was re-recorded from a Roland TD-17 electronic module (https://magenta.tensorflow.org/datasets/e-gmd [ABS]). [INF] Models trained on it learn the module's velocity response, not an acoustic drum's.

**Commercial: Neutone Terra** (early access 2 December 2026, $99) [web pages, vendor-style claims]
- Neural drum synth said to use flow matching plus classic synthesis, on CPU, with no stored samples and small variations per hit. Under 200 MB. Velocity can pick different map points; the page does not say velocity drives the model itself.
- https://blog.dubspot.com/neutone-terra-2026 , https://www.synthtopia.com/content/2026/11/23/neutone-terra-explores-new-territory-in-neural-drum-synthesis-sneak-preview/
- Reported to be trained on hundreds of thousands of one-shots [ABS: https://themusic.tech/company/neutone]. No independent technical test found.

**RAVE on percussion:** I found no published evidence for small percussion sets, and its licence is non-commercial.

---

## 6. Losses

### 6.1 Direct evidence on the same 808 synth: SCRAPL (Feb 2026) [READ]
https://arxiv.org/abs/2602.11145 : 681 real TR-808 one-shots, 14-parameter Shier synth. Lower is better. "Shifted" = random offsets up to +/-46 ms.

| Training loss | JTFS dist, aligned / shifted | FAD (EnCodec), aligned / shifted |
|---|---|---|
| **JTFS** | **490 / 523** | **0.78 / 1.04** |
| MSS linear | 779 / 1471 | 1.22 / 3.33 |
| MSS log + linear | 1264 / 1394 | 2.14 / 3.01 |
| MSS "revisited" | 870 / 1248 | 2.02 / 2.21 |
| MSS random | 1407 / 1504 | 7.03 / 6.65 |
| SCRAPL (cheap JTFS) | 1054 / 1109 | 2.43 / 2.42 |

- **Alignment is decisive for MSS.** With shifted onsets it fails to match the transient: transient loudness error for MSS linear went from 381 to 2,513, while JTFS moved from 137 to 158. SCRAPL keeps the transient but loses the quiet decay.
- **With aligned hits the gap is smaller and mixed.** JTFS still won clearly on transient loudness (137 vs 330-584 for MSS). But MSS variants matched or beat it on some measures: decay loudness (MSS "revisited" 279 vs JTFS 315), transient flatness (MSS log+linear 916 vs 1,202) and plain MSS distance (596 vs 617).
- JTFS distance naturally favours the JTFS-trained model, so FAD and the loudness errors are the fairer evidence. JTFS used only 4 seeds, the others 40.
- These are metrics only. The paper offers listening samples but I saw no listening test for the 808 task.
- In a separate granular-synth test, embedding losses (MS-CLAP 166, PANNs 159) were well behind JTFS (42.4), though ahead of MSS linear (370).

### 6.2 Linear or log magnitude?
- **Park, Yi, Kim (Oct 2026)** [READ] https://arxiv.org/abs/2610.22962 : modal plate error 0.036 linear, 0.218 log, 0.221 log+linear. **The usual log+linear mix was best in none of three systems.** Log won for reverb. Seven experts preferred linear for plate (+15.7, p = 0.016) and synth (+6.9, p = 0.033). Offers a **training-free check** of whether a loss ranks candidates correctly.
- **DAFx26 CMA-ES entry** [READ loss section] https://dafx26.mit.edu/assets/papers/DAFx26_challenge_83.pdf : recovery rate **100%** with uncompressed L1-STFT, **0%** with log, 2% with log multi-scale, 40% with log(1+x). Overlapping authors with the paper above, and synthetic in-domain targets, so not independent confirmation.
- [INF] Linear loss mostly sees the loud part. Add a separate decay/envelope term so quiet tails are not ignored.

### 6.3 No universal winner
- Salimi et al. https://arxiv.org/abs/2506.22628 [PART], https://arxiv.org/abs/2608.27698 [READ]: the best loss depends on the synth. Plain L1 log-spectrogram was often last. DTW on envelopes suited amplitude modulation; JTFS suited smooth pitch movement. Metrics and listeners agreed on the top loss in 5 of 7 cases. Listeners were the 4 authors.
- PNP loss https://arxiv.org/abs/2311.14213 [PART]: approximates JTFS cheaply for synthetic targets with known parameters, including a drum physical model. Only fits pre-training on our own synth's renders.
- Feature-based supervision: a 2026 velocity-estimation paper argues audio losses waste effort on fixed timbre mismatch, and supervises loudness and onset features instead. https://arxiv.org/abs/2608.08985 [PART] This supports Shier's feature-*difference* loss.

### 6.4 Frequency gradients: the known problem and the fixes

| Fix | Result | Source |
|---|---|---|
| Damped complex-exponential surrogate | Beats real sinusoids for 2/8/32 components; 50k-100k steps | https://arxiv.org/abs/2210.14476 [READ] |
| Spectral optimal transport | Raw pitch accuracy mean 75.0% vs 20.2% (MSS linear) and 1.4% (log+linear); sensitive to init; transients untested | https://arxiv.org/abs/2312.14507 [READ] |
| Measure frequencies first | Used by DrumBlender and AV-MSF | sections 2.3, 3.2 |
| Damp frequency learning by 1e-3 | Used by Shier 2024 | section 2.1 |

[INF] For a kick or tom, pitch glide is part of the strike-strength effect. Measure the glide curve per hit and regress its few parameters on velocity, rather than learning it from audio.

---

## 7. Very small datasets

| Evidence | Data | Outcome |
|---|---|---|
| Shier 2024 | median 85 hits | Works with 590 parameters; linear about as good |
| Simionato | about 6 velocities per note | Interpolates, but clearly not real |
| AV-MSF | 4-10 hits per object | Works only with measured initial values; nearest neighbour nearly ties |
| NoiseBandNet https://arxiv.org/abs/2307.08007 [PART] | one sound of about 1 s | 464K-parameter model resynthesises it; variation by randomising band amplitudes. Its code is **AGPL-3.0** |
| StyleWaveGAN | 350 samples | Needed heavy augmentation to about 120k |
| Karplus-Strong DAFx26 | synthetic pre-training | Poor transfer to real recordings |

- **Pre-train then fine-tune:** good when real sounds match what the synth can make (DAFx26 challenge), risky otherwise (Karplus-Strong).
- **Auto-decoders, hypernetworks, meta-learning:** I found no percussion paper using them. Search only, so weak evidence of absence.
- [INF] The simplest version of a "per-hit latent" is: fit synth parameters to every hit, regress them on velocity, then model the **leftovers** (for example PCA + Gaussian). That gives realistic, correlated variation from a few hundred hits with almost no overfitting risk.

---

## 8. Code and licences

Checked in the repository's own LICENSE file unless noted. Not legal advice.

**Usable**

| Project | Licence | Use |
|---|---|---|
| https://github.com/jorshi/ddsp-timbre-remap | Apache-2.0 | Differentiable 808 snare, feature losses, training |
| https://github.com/jorshi/torchdrum-plugin | Apache-2.0 (its own code) | C++ JUCE reference. Pulls in **JUCE and LibTorch, which have their own licences**; pinned to torch 2.1.1 |
| https://github.com/christhetree/scrapl | MIT | JTFS / SCRAPL loss |
| https://github.com/kymatio/kymatio | BSD-3 | Scattering transforms |
| https://github.com/csteinmetz1/auraloss | Apache-2.0 | MR-STFT losses |
| https://github.com/superstem000/compression-analysis | MIT (own code; audio under source terms) | Loss-ranking check |
| https://github.com/bernardo-torres/1d-spectral-optimal-transport | Apache-2.0 | SOT loss |
| https://github.com/ben-hayes/sinusoidal-gradient-descent | Apache-2.0 | Frequency surrogate |
| https://github.com/bernardo-torres/inverse-drum-machine | Apache-2.0 | One-shot TCN synth |
| https://github.com/jatinchowdhury18/RTNeural | BSD-3 | Small-net inference in C++ |
| https://github.com/torchsynth/torchsynth , https://github.com/magenta/ddsp , https://github.com/fcaspe/ddx7 , https://github.com/rodrigodzf/physmodjax | Apache-2.0 | Reference DSP |

**Not usable**

| Project | Reason |
|---|---|
| jorshi/drumblender (and its weights) | No licence |
| jorshi/aimc26-drum-gesture | No licence file |
| lylyhan/perceptual_neural_physical | No licence file |
| SoMA-group/ADS, SoMA-group/style-drumsynth, pc2752/percussive_synthesis | No licence file |
| SonyCSLParis/NeuralDrumMachine, simonrouard/CRASH | No licence (GitHub API) |
| SonyCSLParis/DrumGAN | LICENSE file is empty (1 byte) |
| RiccardoVib/STN_Neural | LGPL-3.0 |
| rodrigodzf/jaxdiffmodal | GPL-3.0 |
| adrianbarahona/noisebandnet | AGPL-3.0 |
| acids-ircam/RAVE | CC BY-NC 4.0 (non-commercial) |

**Pre-trained weights:** I found none that are both relevant and clearly licensed for us. TorchDrum releases include some trained models, but I did not check their terms.

**Data licences seen in passing**
- Snare Drum Data Set (used by Shier 2024): **licence not found**. Listing: https://aes.org/publications/elibrary-page/?id=20912
- 29kSamplesDrumsDataset, CC BY 4.0, one drum kit, 8 microphones. The record mentions no strike-strength labels. https://zenodo.org/records/4958592
- IDMT-SMT-Drums, CC BY-NC-ND: unusable. https://zenodo.org/records/7544164

---

## 9. What this suggests for the design [INF]

1. **Start without a neural network.** Align onsets, measure modes, fit parameters per hit, then regress on velocity (linear, then low-order curve). Only add an MLP if held-out hits show it wins.
2. **Predict offsets from a preset,** and keep frequencies shared per drum with a small measured velocity glide.
3. **Tie loudness directly to velocity** rather than leaving it to the network.
4. **Sample the leftovers for randomness,** with a user amount control. Keep pitch and noise-filter variation small: both were complaints in Shier's studies.
5. **Attack:** test three options blind: recorded attack, DCT/peak model, filtered noise.
6. **Loss:** JTFS + linear MR-STFT on aligned hits, plus an early-window term, an envelope term and feature differences. Run the loss-ranking check on our own synth before training.
7. **Hold out whole velocities, not random hits,** and compare with (a) nearest recorded hit scaled in volume and (b) the linear model. Finish with a blind listening test, since most papers here never ran one.
8. **Keep CMA-ES or a genetic algorithm in reserve** for parameters whose gradients fail.

---

## 10. Biggest uncertainties

- **Realism.** No fully synthetic, velocity-controlled acoustic drum has passed a formal listening test in anything I read. The closest analogue (piano) clearly failed.
- **How drums change with strike strength.** The key paper (JASA 2021) was not readable, and it covers one tom only.
- **Snares.** Wire noise and wire/head interaction are barely covered. All the 808-snare results are for an electronic sound.
- **Is the network worth it?** Linear maps and nearest neighbour nearly tied with learned models in two studies.
- **Absence claims** (no velocity + latent one-shot work, no small-data RAVE percussion, no hypernetwork percussion) rest on arXiv and web searches, not a systematic review.
- **JTFS on real acoustic hits** is untested. The evidence is TR-808 recordings matched by an 808-style synth.
