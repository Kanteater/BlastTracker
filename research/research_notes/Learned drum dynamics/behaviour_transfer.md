# Transferring dynamic BEHAVIOUR from one sound to another

Research notes, 21 December 2026.

**How to read the evidence tags**

- **[FULL]** I read the paper's own extracted text (at least the method, results and limitations sections).
- **[PAGE]** I read the full HTML page or paper through a page-fetching helper that summarises it. Numbers come from the paper but passed through that helper, so re-check before quoting them publicly.
- **[SNIPPET]** only an abstract, search snippet or repository landing page.
- **[INFERENCE]** my own reasoning, not a source's claim.

The deep-research `researcher.md` guide could not be read (it is outside the folders this session may read), so these notes follow the brief directly.

---

## 1. Short answer

- **Nobody appears to have published the exact thing we want**: learn how timbre moves with velocity (plus hit-to-hit scatter) from several real drums, then apply it to unlike sounds, with a test on held-out drums. I searched for it from several angles and found nothing. That is an absence of search hits, not proof.
- **Each half exists separately, and the pieces fit together.**
  - *Transfer of differences*: Shier et al. map a real snare's feature differences onto an 808-style synth, with 590 parameters or fewer and about 85 hits.
  - *One sample to all velocities*: Simionato and Fasciani do it for piano with a 521-parameter network.
  - *One sample to many round robins*: Fagerström et al., tested with listeners. Better than looping, clearly short of real.
- **Few source drums is realistic only if behaviour is explicit and low-dimensional** (a handful of named curves, expressed as differences from an anchor hit). [INFERENCE from sections 2, 4 and 7] Asking a network to *discover* the identity/behaviour split in a latent space is a large-data problem: the closest recent system trained on 4,760 hours.
- **The main risk is perceptual, not technical.** Listeners do hear relative timbre changes as transposable, but the effect is moderate, and it is distorted by sounds with strong unique features, which is exactly what "impossible" sounds have.

---

## 2. Timbre remapping: the closest prior work

### 2.1 Shier, Saitis, Robertson, McPherson, NIME 2024 [FULL]

[Paper](https://nime.org/proceedings/2024/nime2024_55.pdf) · [arXiv 2407.04547](https://arxiv.org/abs/2407.04547) · [training code](https://github.com/jorshi/ddsp-timbre-remap) · [plugin](https://github.com/jorshi/torchdrum-plugin)

**Idea.** Measure how a hit differs from a fixed anchor hit, then find synth parameter changes that produce the *same difference* from the synth preset. The loss is the L1 distance between the two feature-difference vectors, so absolute sound is never matched.

| Item | Value |
|---|---|
| Features (7) | Loudness (LKFS), spectral centroid, spectral flatness, each for transient and sustain, plus temporal centroid |
| Scaling | Perceptual: K-weighted dB; centroid -34.61·x^(-0.1621)+21.2985; temporal centroid 0.03·x^1.864; flatness in dB (no perceptual literature found for flatness) |
| Synth | Differentiable 808-style snare: 2 sines with pitch envelopes, high-passed noise, tanh. 14 parameters |
| Input to network | 3 onset features (RMS, centroid, flatness) from 256 samples |
| Networks | Linear; MLP with 32 units (590 parameters); 3x64 MLP (9.5k parameters) |
| Data | 48 snare performances, 50-120 hits each (median 85), one mic. **One performance = one training set** |
| Runs | 48 performances x 5 presets = 240 models per variant |
| Anchor | The hit with median transient loudness |
| Training time | Under 2 min on an RTX 2080 Ti, about 13 min on an M1 Pro CPU |

**Results** (feature-difference error on held-out hits *of the same performance*, lower is better; 256-sample input):

| Feature | Static preset | Direct optimisation (ceiling) | Linear | 590-param MLP | 9.5k MLP |
|---|---|---|---|---|---|
| Loudness, transient | 19.6 | 0.473 | 1.196 | 0.962 | 1.016 |
| Loudness, sustain | 60.8 | 1.244 | 2.662 | 2.131 | 2.083 |
| Centroid, transient | 12.7 | 0.120 | 0.166 | 0.129 | 0.130 |
| Flatness, transient | 48.4 | 1.392 | 3.211 | 2.307 | 2.354 |
| Temporal centroid | 22.7 | 1.907 | 2.771 | 2.264 | 2.215 |

- The MLPs were "not significantly better than the best linear model". The bigger MLP brought no clear gain.
- **No unseen-drum test, and no formal listening test.** Evaluation was one informal session with one professional drummer. He liked the subtle changes; presets heavy in filtered noise felt random because small high-pass changes were perceptually large.
- The key assumption, that equal difference vectors sound alike from different starting points, is stated by the authors as needing more perceptual testing.
- Gradient descent on oscillator frequency was unreliable; frequency changes had to be damped by 1e-3.

**Licence.** I checked both LICENSE files: training code is [Apache-2.0](https://raw.githubusercontent.com/jorshi/ddsp-timbre-remap/main/LICENSE) and the plugin is [Apache-2.0](https://raw.githubusercontent.com/jorshi/torchdrum-plugin/main/LICENSE). Usable.

### 2.2 Shier, Constanzo, Saitis, Robertson, McPherson, NIME 2025 [FULL]

[Paper](https://nime.org/proceedings/2025/nime2025_66.pdf) · [project page](https://jordieshier.com/projects/nime2025/)

Replaces gradient descent with a genetic algorithm so *any* synth can be the target (808 snare, chaotic synth, physical-modelling VST, FM, Eurorack).

- Search: population 100, 25 generations, about 21 minutes, 2,500 evaluated presets. Only about **40%** of target hits got a unique solution on the 808 snare with a 267-hit dataset.
- A small network predicts 100 ms or 250 ms features from a 5.8 ms onset window (trained on 1,233 hits, tested on 650 hits *from the same drum*). Error for spectral shape at 250 ms: 0.12 versus 0.40 without it.

**What failed or disappointed** (most useful part for us):

- **Time-varying shape transferred poorly.** Amplitude and timbre evolution "were poorly mapped"; the authors had to patch envelopes by hand.
- **Derivative features were not robust**, even for identical repeated synth sounds.
- **MFCCs sometimes mapped backwards**: rim clicks went to darker presets instead of brighter ones.
- **The 808 snare gave unexpected results** because of pitch volatility and excess noise. The chaotic synth worked well, probably because its parameters are less tied to pitch and loudness.
- Best results needed **hand-tuned parameter ranges**.

**What worked**

- Simple spectral-shape features gave the most balanced mapping.
- **Loudness handled separately and directly** was "broadly beneficial".
- Their success criteria are worth stealing: *consistent but not too consistent; repeatable; perceptually aligned; plausible*.

### 2.3 Later and earlier work in the same line

- **AIMC 2026**, Shier et al., [arXiv 2609.08587](https://arxiv.org/html/2609.08587v1) [PAGE]: a four-month co-design study with one percussionist. Timbre remapping is one tool (eight mappable parameters); the paper reports little evaluation of it.
- **No PhD thesis or journal version found.** Shier's [publication list](https://jordieshier.com/publications/) [PAGE] shows the 2024, 2025 and 2026 papers above and only a 2021 Master's thesis. A PhD thesis may be imminent; worth re-checking.
- **Stowell, QMUL PhD 2010** ([thesis](https://theses.eurasip.org/wp-content/uploads/stowell-dan-making-music-through-real-time-voice-timbre-analysis-machine-learning-and-timbral-control.pdf)) [FULL for chapters 5-6]: coined timbre remapping (voice to synth).
  - Argues source and target have *different ranges*, so the brightest source should map to the brightest the target can do, not to the same absolute brightness.
  - Self-organising maps were "severely hampered" by alignment problems; nearest-neighbour with warping gave only a small gain; a paired regression tree did best numerically.
  - User test (4 solo beatboxers): **"no strong systematic differences"** with remapping on versus off, on an early version of the method.
  - Also found spectral crest and delta-MFCC features poorly robust, which agrees with the 2025 finding.

---

## 3. Do timbre differences transfer perceptually between unlike sounds?

**Yes, moderately, and best along simple dimensions such as brightness and loudness.**

| Study | Finding | Tag |
|---|---|---|
| Wessel and Ehresman, reported in [Wessel's timbre space article](https://opencourses.ionio.gr/modules/document/file.php/DMS110/%CE%92%CE%99%CE%92%CE%9B%CE%99%CE%9F%CE%93%CE%A1%CE%91%CE%A6%CE%99%CE%91/%CE%91%CE%9D%CE%91%CE%93%CE%9D%CE%A9%CE%A3%CE%9C%CE%91%CE%A4%CE%91/SPACE%20IN%20ELECTROACOUSTIC%20MUSIC/timbre%20space.html) (1979) | 9 listeners, 40 analogies, 4 options each. The option closest to the ideal "parallel" point was ranked best 42.2% of the time (chance 25%); the farthest was ranked last 49.7% | PAGE |
| McAdams and Cunibile 1992, summarised by McAdams in [The Psychology of Music, 3rd ed.](https://www.mcgill.ca/mpcl/files/mpcl/mcadams_2013_psychologymusic.pdf) | Overall supports the vector model, "much stronger for electroacoustic composers than for nonmusicians". Listeners found it hard. Not all comparisons followed the prediction | FULL (chapter section); original paper not accessible |
| Same chapter | Sounds with strong unique features ("specificities") **distort** the vectors. McAdams suggests timbral intervals may end up limited to synthesised or blended sounds | FULL |
| [McDermott, Lehr, Oxenham 2008](https://pmc.ncbi.nlm.nih.gov/articles/PMC2841133) | Listeners recognise transposed *brightness* and *loudness* contours well above chance, and match contours across dimensions, but only with the natural polarity (up = brighter = louder). Reversed polarity fell to chance | PAGE |
| [McDermott et al. 2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC2981111) | Brightness and loudness interval thresholds were about 2-3 times the basic just-noticeable difference (pitch: about 8 times) | PAGE |
| [Weinzierl et al. 2018](https://api-depositonce.tu-berlin.de/server/api/core/bitstreams/d7d0f7af-e49b-4b86-8e7d-4293aef0440a/content) | 40 instruments, 3,482 notes. Without any loudness information, spectral skewness, spectral flatness and attack slope classified pp versus ff correctly 85% of the time | FULL |

**Weinzierl is the best evidence that a shared "played harder" direction exists.** The timbre-only model explained 72% of variance with one rule for all instruments, rising to 89% when each instrument got its own offset. That is a direct argument for *shared slopes plus a per-instrument offset*. Limits: acoustic analysis, not a listening test; mostly sustained orchestral instruments (timpani, harp and guitar are included, no drum kit); one player per instrument.

**A real contradiction for snares.** [Danielsen et al. 2015](https://pure-oai.bham.ac.uk/ws/files/44723836/Danielsen_et_al_2015.pdf) [FULL for the relevant sections]: 10 drummers playing grooves. Of 79 significant loudness-versus-attack-centroid correlations, **68 were negative**, and in 8 of 10 drummers every significant correlation was negative: louder strokes were *darker*. The authors suspect stroke position, stick angle and rebound. So "harder = brighter" holds when only force changes; in real playing, technique changes with it. Behaviour learned from grooves and behaviour learned from controlled velocity sweeps are different things.

**Dynamics matter even when crude.** In the [E-GMD listening test](https://arxiv.org/abs/2004.00188) [FULL], outputs with predicted velocity beat fixed velocity 919 to 456, using a SoundFont where, by the authors' account, velocity typically just scales volume.

**Gap:** I found no study testing whether *velocity behaviour* transplanted from one percussion sound onto another is heard as natural.

---

## 4. One sample to many velocities

### 4.1 Neural Sample-Based Piano Synthesis, Simionato and Fasciani, DAFx 2025 [FULL]

[Paper](https://dafx25.dii.univpm.it/wp-content/uploads/2025/07/DAFx25_paper_32.pdf) · [code](https://github.com/RiccardoVib/NeuralSample-basedPiano)

The most directly relevant result on velocity. A tiny network acts as a velocity-controlled filter on one recording.

- **521 parameters**, about 606 operations per sample, sample-by-sample processing.
- Data: 88 keys x 10 velocities, two pianos, trained per piano.
- **Hard-to-soft beats soft-to-hard.** Starting from the loudest recording was better in the listening test (20 trained listeners, p = 0.013 overall; p = 1.71e-8 for the velocity farthest from the source). It is easier to remove energy than to invent it.
- One network per key beat one network for all 88 keys.
- Weakness: too much high-frequency energy left in soft notes; worst at high pitches and low velocities.
- **No unseen-piano test.**
- **Licence: LGPL-3.0** per the repository page. **Not on our allowed list**; reimplement the idea, do not reuse the code.

### 4.2 Kirby and Sandler: drum modes against strike intensity

[DAFx 2020](https://dafx2020.mdw.ac.at/proceedings/papers/DAFx2020_paper_66.pdf) [FULL] · [JASA 2021](https://pubs.aip.org/asa/jasa/article/150/1/202/606515/The-evolution-of-drum-modes-with-strike-intensity) [PAGE, last 15% unread]

- One tom, 67 distinct intensities. The fundamental's amplitude and pitch glide evolve **smoothly** with loudness; glide is negligible below -36 LUFS, then widens to about 45 Hz.
- Interpolating the fundamental between sparse velocities fooled listeners: 20 people, 1,200 trials, **50.0% correct**. Even with only **5 source velocities** it was 52.5% (p = 0.147).
- Caveat: only the fundamental was synthesised, inside an otherwise real sample, on one drum.
- The 2020 paper examined 32 toms at 13 velocities (416 samples from a commercial library) and reports consistent features across them; the curve fit itself is only shown for one tom. A good sign for low-dimensional behaviour curves, not proof.

### 4.3 Piano analogues

- [Physics-informed piano, 2023](https://www.frontiersin.org/journals/signal-processing/articles/10.3389/frsip.2023.1276748/full) [PAGE]: interpolates an unseen velocity on one piano, 168 notes. Errors grow with velocity; hammer noise missing.
- [Sines-transient-noise piano](https://arxiv.org/html/2409.06513v3) [PAGE]: separate small networks (7,601 / 5,589 / 484 parameters) for the three parts. **The attack is where most error sits**, and listeners could tell it from the real piano.
- DDSP-Piano code is [Apache-2.0](https://raw.githubusercontent.com/lrenault/ddsp-piano/main/LICENSE) (LICENSE checked).
- [Beyond Piano, 2026](https://arxiv.org/html/2608.08985v1) [PAGE]: a piano-trained *velocity estimator* applied unchanged to guitar beat a flat-velocity baseline (loudness correlation 0.769 versus 0.737 on one set, 0.740 versus 0.714 on another). Some of "how hard was this played" crosses instruments, but the gain is small.

### 4.4 Older model-based approach

Hahn and Röbel (IRCAM) built source-filter models with smooth curves over pitch, *global intensity* and time, to transform one sample to other intensities. [DAFx 2013 record](https://dafx.de/paper-archive/details/4d5w45qgFtsyMIOm62nqXA), [2015 thesis record](https://theses.hal.science/tel-01331028) [SNIPPET: both full texts were unreachable]. Conceptually very close to our "behaviour curves"; worth obtaining by hand.

### 4.5 Products

- [Fazertone Neural Drumkit](https://www.fazertone.com/plugin/neuraldrumkit) [PAGE]: "neural interpolations" between a soft and a loud sound. You make the soft one yourself, for instance by filtering a copy.
- [Neutone Terra](https://blog.dubspot.com/neutone-terra-2026) (2026) [PAGE, third-party article]: flow-matching drum synth; velocity can step through up to 16 map points per pad, plus jitter. No claim of learned real-drum behaviour.
- I found no product claiming to generate velocity layers *learned from real drums* from one sample.

---

## 5. Hit-to-hit variation (round robins)

### 5.1 One-to-Many Conversion for Percussive Samples, DAFx 2021 [FULL]

[Paper](https://acris.aalto.fi/ws/portalfiles/portal/67780224/DAFx20in21_paper_22.pdf) · [audio](https://research.spa.aalto.fi/publications/papers/dafx21-one2many/)

**The best evidence on the machine-gun effect.** 21 listeners rated 20-hit sequences with loudness and timing equalised, so only timbre varied.

| Sequence | Median realism (0-100) |
|---|---|
| 20 real hits | 100 |
| Same real hits, shuffled | close to the real sequence, more spread |
| One hit looped | **0** ("very unrealistic") for every sound |
| Best filter method (random sparse filter + low shelf) | **40-60 band** ("slightly realistic") |

- So listeners clearly notice exact repetition (at least when comparing with a varied sequence), and **order does not matter much**, but generic random filtering gets only about halfway.
- Not statistically better than an older random 10-band EQ method; it is 77% cheaper.
- Real variation (30 hits each of hi-hat, snare, tom; same force and position) was **frequency-dependent and different per drum**: mid-focused for hi-hat and snare, extending to highs for tom, with fine resonant detail that broad EQ misses.
- The authors suspect hi-hat variation is mostly in the *time* domain, which a filter cannot reproduce.
- Test weakness they admit: similarity to a reference was partly what listeners scored.

### 5.2 Others

- [Lloyd, Raghuvanshi, Govindaraju 2011](https://www.microsoft.com/en-us/research/?p=309038) [PAGE, abstract level]: modal model plus residual from one recording, varied on the fly; shipped in Crackdown 2. Found that extracted mode envelopes beat fitted exponentials.
- [SpecSinGAN 2021](https://arxiv.org/pdf/2110.07311) [FULL for the study]: a GAN trained on **one** sound. 30 listeners: more plausible than procedural presets in most comparisons, but clearly below real recordings in plausibility and variation. Not real time.
- Kirby and Sandler 2020 suggest drawing attack components from a measured *distribution*, so each hit is new but in character. Proposed, not tested.
- [DrumGizmo, LAC 2020](https://lac2020.sciencesconf.org/316448/LAC_20.pdf) [FULL for the first half]: free drum sampler authors argue against gain-scaling samples (sounds less natural) and against fixed round-robin order (audible patterns); they select by measured power with a recency penalty.

**Gap:** I found **no published model of how features co-vary across repeated hits** (for example, whether a brighter hit also decays faster). We would be measuring this ourselves.

---

## 6. Separating identity from behaviour

| Approach | Example | Lesson for us | Tag |
|---|---|---|---|
| Explicit difference vectors | Shier 2024, 2025 | Works with tens of hits | FULL |
| Physics split: identity = linear modes, behaviour = learned nonlinearity | [Zheleznov et al. 2026](https://arxiv.org/html/2601.10453v3), [MIT code](https://github.com/victorzheleznov/jaes-modal-node) | Trained on 60 simulated strings, held up on *unseen physical parameters* with errors of the same order as training. Synthetic only; displacement range had to stay similar | PAGE |
| Action/object split | Aramaki, Kronland-Martinet and colleagues, [morphing solids](https://dl.acm.org/doi/10.1145/2820903.2820914) | Same philosophy as ours: action cues and object cues controlled independently, including objects that change mid-sound. Could not reach listening results | SNIPPET |
| Real-time neural timbre transfer | [BRAVE 2025](https://arxiv.org/html/2503.11562v2) | Drum-trained model needed 2 h 50 min of audio; attacks "a bit soft or smeared"; loudness follows better than in RAVE. **Licence CC BY-NC 4.0: not usable** | PAGE |
| In-context cloning, velocity separated from timbre | [AnySynth 2026](https://arxiv.org/html/2607.11143) | 481M parameters, 4,760 hours, no drums, and no velocity-accuracy test | PAGE |
| Codec model over pitch and velocity | [Nercessian et al. 2024](https://arxiv.org/html/2407.15641) | Keeping timbre consistent across velocity is called "a major challenge"; expressivity traded against consistency | PAGE |
| Descriptor-controlled GAN | [StyleWaveGAN 2022](https://arxiv.org/abs/2204.00907) | Brightness control accurate, even a little outside the training range. "Depth" and "warmth" were harder where data was sparse | FULL for that section |
| MIDI-to-drum audio, 2026 | [Expressive drum grids](https://arxiv.org/html/2605.10281v1), [Break-the-Beat](https://arxiv.org/html/2605.14555v1) | First: velocity in, but no velocity-fidelity test, no unseen kits, larger models were worse. Second: **velocity deliberately excluded** from the input | PAGE |
| Drum separation with one-shots | [Inverse Drum Machine](https://arxiv.org/html/2505.03337), [Apache-2.0 code](https://github.com/bernardo-torres/inverse-drum-machine) | Velocity acts mainly as volume; no per-hit timbre variation | PAGE |

**Pattern:** recent large drum models treat velocity as volume, or do not evaluate it. Nobody is competing directly on this feature. [INFERENCE]

---

## 7. How many source instruments?

**There is no direct answer in the literature.** I found no study that varies the number of drums and tests velocity behaviour on unseen ones. The nearest evidence:

| Case | Sources | Unseen test | Result |
|---|---|---|---|
| Snare to 808 (Shier 2024) | **1 performance**, about 85 hits | Same drum only | A linear map is nearly enough |
| Piano velocity filter (2025) | 1 piano | Same piano only | Per-key models beat one shared model |
| Dynamics direction (Weinzierl) | 40 instruments | None held out | 72% shared, 89% with per-instrument offsets |
| Nonlinear string (2026) | 60 simulated strings | Unseen parameters | Same order of error |
| [Guitar amps, ISMIR 2024](https://arxiv.org/html/2407.10646v1) [PAGE] | **9 amps** | 2 unseen amps | Low-gain unseen: 1-2 times seen loss. High-gain unseen: about 2 times |
| [Tabla strokes, TISMIR](https://transactions.ismir.net/articles/10.5334/tismir.150) [PAGE] | 10 tabla sets | Unseen sets | F-score 86.7 (recognition, not synthesis) |

The amp case is the best analogue (a dynamic, nonlinear response generalised from few devices): it works in the mild regime and degrades in the extreme one. Expect the same: mid velocities will transfer; hardest hits and unusual drums will not. [INFERENCE]

---

## 8. What this suggests for the design [INFERENCE throughout]

1. **Represent behaviour as named curves of change from an anchor hit**, in perceptual units: level (dB), brightness, attack time, pitch glide (cents), decay per band (ratio), noise-to-tone balance (dB). Not MFCCs, not derivatives, not a free latent space.
2. **Author the target sound at its hardest hit and derive softer ones.** Supported by the piano result. Anchor for *learning* can stay mid-level.
3. **Fit shared curves plus a small per-drum offset and scale** (a mixed-effects model). Works with a handful of drums, says honestly how much drums disagree, and gives a "which drum's behaviour" control for free.
4. **Scale to what the target can do** (Stowell's point), and cap extremes. Let the user set the range.
5. **Keep loudness on its own direct path.**
6. **Treat attack and body separately.** Attack is where every neural approach here is weakest; pitch glide and body amplitude are smooth and easy.
7. **Hit-to-hit variation: sample correlated deviations from measured scatter**, including small time and decay changes, not just random EQ. The measured target to beat is the 40-60 realism band.
8. **Start linear or with a few hundred parameters.** Larger networks did not help in the 2024 study.
9. **Collect velocity sweeps with fixed position separately from groove playing**, because of the snare loud-is-darker result.

**Cheapest decisive experiments**

- *Leave-one-drum-out*: learn curves from all drums but one, predict the held-out drum's soft layers from its loudest hit, compare with (a) volume only, (b) volume plus a simple low-pass. If learned curves do not beat (b), stop.
- *Cross-sound listening test*: put snare behaviour on a non-drum sound at equalised loudness and ask which of two hits was struck harder. This tests the claim nobody has published.

**Is it realistic with few source drums?** For explicit curves within one family (kicks, or snares): **likely yes**. For one behaviour model across all percussion, learned end to end: **not supported by anything I found**. For applying drum behaviour to clearly non-drum sounds: **plausible, untested**.

---

## 9. Licence table

| Code | Licence | How checked | Use? |
|---|---|---|---|
| ddsp-timbre-remap | Apache-2.0 | LICENSE file | Yes |
| torchdrum-plugin | Apache-2.0 | LICENSE file | Yes |
| ddsp-piano | Apache-2.0 | LICENSE file | Yes |
| jaes-modal-node | MIT | Repository page | Yes, after reading the file |
| inverse-drum-machine | Apache-2.0 | Repository page; weights licence unstated | Code yes, weights unclear |
| NeuralSample-basedPiano | **LGPL-3.0** | Repository page | No (reimplement) |
| BRAVE | **CC BY-NC 4.0** | LICENSE file | No |
| drumblender | None stated | Repository page; no LICENSE at the usual path | No, unless the author clarifies |
| SP-Tools / Data Knot | None stated on the SP-Tools page | Repository page | No, unless clarified |

Patent note: a US patent titled "Neural synthesis of sound effects using deep generative models" ([12,420,192](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12420192)) covers generating a variation of an input sound effect by encoding it and adding noise, with a flow or diffusion model [SNIPPET; claims not read]. Relevant only if we go generative for variation.

---

## 10. What I could not reach

- McAdams and Cunibile 1992 original, Hahn thesis and DAFx 2013 paper, Aramaki group papers: blocked by bot protection or unresponsive servers. I did not try to get around those blocks.
- Fabiani and Friberg 2011 on perceived dynamics: only a secondary description, not used above.
- The tail of the DAFx 2026 programme page; the part I read had no paper on drum velocity or drum one-shots.
