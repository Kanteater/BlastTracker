# Products and patents: drums whose timbre responds by modelling

Research date: 21 December 2026. Awareness research, **not legal advice**. Nothing here is a freedom-to-operate opinion.

## How to read this

Evidence labels:

- **[CLAIMS READ]** I read the claim text myself, on the USPTO page image or in the Google Patents page.
- **[PAGE]** The page was opened and read through a page-reading helper that summarises it. Reliable for substance; check the page before quoting it.
- **[SNIPPET]** Search-result summary only. Treat as a lead.
- **[MAKER]** The manufacturer's own claim, not independently tested.

Patent dates: "nominal expiry" is **my arithmetic** (20 years from the earliest US/PCT filing, plus any term adjustment printed on the front page). It ignores unpaid renewal fees, terminal disclaimers and court rulings. Where I did not see an official status I say "status not confirmed".

Limits of this search:

- Google Patents began refusing my scripted searches as automated traffic, and later returned errors (503) to the page tool too. I stopped the scripted searches; later page-tool tries failed as well. So there was **no systematic classification or assignee search**. Discovery relied on general web search.
- Justia, FreePatentsOnline, the EPO Register and WIPO Patentscope refused the page tool (403). J-PlatPat (Japan) was not searched.
- Applications less than about 18 months old are normally unpublished, so nobody can see them yet.
- vdrums.com and VI-Control pages were blocked, so forum opinion from there is snippet level.

---

## 1. Short answer

1. **No product found does the whole idea**: behaviour learned from real drums, continuous velocity-to-timbre, learned per-hit variation, applied to arbitrary sounds, played from MIDI. Each piece exists somewhere.
2. **The closest prior work is academic, not commercial**: TorchDrum / "Real-time Timbre Remapping with Differentiable DSP" (Queen Mary University of London, 2024). It trains small networks on real snare performances and drives an 808-style synth.
3. **Two directly adjacent products appeared this month**: Neutone Terra (neural, endless variation) and Audio Modeling SWAM Percussion Designer (physical model, ringing body carries over between hits).
4. **The core mechanism is old and its patent is expired by date**: US 5,880,392 (Berkeley, 1995) describes a neural network, trained on recordings, that outputs an amplitude and a decay time for each partial of a percussive sound, plus noise-band levels.
5. **The one live patent to design around with care is Roland US 11,127,387**: stored sine envelopes plus a stored residual, at two or more strike conditions, resynthesised according to the hit.

---

## 2. Product landscape

### 2.1 Modelled drums

| Product | What is modelled | Velocity and variation | Reception | Status |
|---|---|---|---|---|
| **IK MODO DRUM 1.5** | Kick, snare, toms by "modal synthesis". Hats, cymbals and extra percussion are sampled. IK gives few technical details; the reviewer *speculates* the 6 GB install means sample data is involved ([SOS, Dec 2019](https://www.soundonsound.com/reviews/ik-multimedia-modo-drum)) [PAGE] | IK claims "infinite" velocities and round robin [MAKER]. SOS ran a 1-127 ramp and heard **stepped** tone changes. A long run of 32nds showed **no audible cycling**. Variation comes from random strike position inside a user-set circle [PAGE] | Praised for editing. Criticised as stuck between sample library and synth: too limited for hypothetical drums, not real enough to beat libraries ([KVR user, Feb 2021](https://www.kvraudio.com/forum/viewtopic.php?p=8047591)) [PAGE]. Machine-gun-like snare rolls and sampled cymbals are complaints on [VI-Control](https://vi-control.net/community/threads/modo-drum.120475/) [SNIPPET] | Listed by retailers at about $199.99 [SNIPPET]; IK's own page would not load |
| **Roland TD-50 / TD-50X "Prismatic Sound Modeling"** | Head, body, wires, overtones handled as separate elements. Engineer Shun Takai: it "does not use sampled waveforms"; recordings are for analysis, sometimes over fifty hits ([Roland, Aug 2021](https://articles.roland.com/roland-engineering-understanding-prismatic-sound-modeling/)) [PAGE, MAKER] | Elements are mixed differently per situation, contrasted with round robin as "simple sample waveform rotation". No explanation of the velocity mapping [PAGE, MAKER] | Users disagree on how it works. Liked for playability and tuning; disliked for lacking "crack"; one says machine-gunning is masked rather than removed ([VDrums](https://www.vdrums.com/forum/general/the-lounge/1195035-modeling-and-the-roland-sound)) [SNIPPET] | Superseded as flagship by V71 (2024) |
| **Roland V71 / V51 / V31** | **Moved back toward samples.** SOS says the V51 replaces Prismatic with high-resolution multi-layer samples made with Drum Workshop, with some "behavioural modelling" ([SOS, June 2026](https://www.soundonsound.com/reviews/roland-td516)) [PAGE] | Round robin plus "behavior modeling" for smooth transitions; "over 16,000 variations in dynamic response" on digital pads ([Roland](https://www.roland.com/us/products/v71/)) [PAGE, MAKER] | Called realistic and enjoyable ([MusicRadar, Sept 2024](https://www.musicradar.com/drums/electronic-drums/roland-td-716-review)). SOS notes that editing is **less dramatic** because the samples are pre-engineered [PAGE] | Current |
| **Audio Modeling SWAM Percussion Designer** | Exciter into four tuned modal filters, then a coupled resonator network. No samples. Skin, bar, plate, tube or physically impossible hybrids ([maker](https://audiomodeling.com/products/swam-percussion-designer)) [PAGE, MAKER] | **Each hit adds energy to a body that is still ringing**, so rolls and flams develop. Velocity handling is not described on the pages read | Early demo users: less suited to wild sound design than Chromaphone or Objekt; repeated hits good, soft swells hard ([VI-Control](https://vi-control.net/community/threads/swam-percussion-designer.177246/)) [SNIPPET] | New, [Dec 2026](https://synthtopia.com/content/2026/12/05/audio-modeling-swam-percussion-designer-uses-physical-modeling-to-create-percussion), $149 intro / $249 |
| **AAS Chromaphone 3** | Mallet and noise into one or two coupled resonators, including drumhead, membrane, plate, tubes ([manual](https://www.applied-acoustics.com/chromaphone-3/manual/)) [PAGE] | Velocity can move mallet force, stiffness, noise and hit position. Hit position also takes a **random** amount. **All hand-assigned** | Seen as experimental sound design, not a kit replacement ([KVR, 2022](https://www.kvraudio.com/forum/viewtopic.php?p=8430222)) [PAGE] | Current |
| **reFX Rippler** | 12 resonator types including drumhead and djembe; a sample can be the exciter ([Sonicstate, July 2026](https://sonicstate.com/news/2026/07/30/refx-release-rippler-physical-modeling-synth)) [PAGE] | Not described | None found | New in 2026 |
| **Sampleson Haptic Perc** | Modelled bars, membranes, metals; can be excited by incoming audio ([SOS, Aug 2024](https://www.soundonsound.com/reviews/sampleson-haptic-perc)) [PAGE] | Responds to MIDI velocity | "Nice to have"; reviewer wanted a wider sound range | Not checked |
| **Softube Heartbeat** | Modelled analogue-style drums [SNIPPET] | Velocity can change pitch, attack and decay as well as level ([BPB](https://bedroomproducersblog.com/2016/05/27/softube-heartbeat-review/)) [SNIPPET] | Still sounds like a drum machine, not acoustic drums | Not checked |
| **FXpansion Tremor** | Oscillator partials tuned like drumhead modes [SNIPPET] | Not established | Still missed by users in a [2026 KVR thread](https://www.kvraudio.com/forum/viewtopic.php?p=9228317) [PAGE] | [Discontinued](https://fxpansion.com/products/tremor) [SNIPPET] |
| **Korg Wavedrum** | The real head/rim signal feeds DSP algorithms, some physically modelled ([SOS](https://www.soundonsound.com/reviews/korg-wavedrum)) [SNIPPET] | Dynamics come free from using the audio itself rather than a velocity number | Loved for feel; editing awkward | Retailers list it as unavailable [SNIPPET] |

Mainly sample-based, so outside the modelling group [SNIPPET unless noted]: Yamaha DTX-PRO ([Yamaha](https://au.yamaha.com/products/musical_instruments/drums/el_drums/trigger_modules/dtxpro/index.html)), Pearl Mimic Pro (Steven Slate library, [no longer available](https://www.zzounds.com/item--PEAMIMP24B)), Zildjian ALCHEM-E ([Zildjian](https://www.zildjian.com/pages/alchem-e-electronic-drum-kits)), Aerodrums ([recorded drums](https://aerodrums.com/new-drum-samples2)).

Not established: ATV, 2box, EFNOTE. One weak retail page calls EFNOTE "physical modeling"; do not rely on it. I found no drum-specific modelled product from Madrona Labs, Physical Audio or Xfer, but did not check their sites one by one.

### 2.2 Neural / AI drum tools

| Product | Method | Velocity-responsive? | Varies each hit? |
|---|---|---|---|
| **Neutone Terra** (new, Dec 2026) | Neural network trained on "hundreds of thousands" of drum hits, percussion and Foley recorded in-house from hardware, analogue classics to modern devices ([maker](https://neutone.jp/terra), [manual](https://neutone.jp/terra/manual)) [PAGE, MAKER]. Dubspot calls it flow matching plus classic synthesis ([article](https://blog.dubspot.com/neutone-terra-2026)) [PAGE] | **Only as a selector.** In "Vel" direction soft hits play the first steps and hard hits the last. The manual does not say whether velocity otherwise changes level or tone | **Yes.** "Jitter" gives endless micro-variations, Lo or Hi, plus Orbit, Path and Drift |
| **Fazertone Neural Drumkit** | Local generative model with a "Neural Editor" ([KVR](https://www.kvraudio.com/product/neural-drumkit-by-fazertone)) [PAGE] | **Yes, by interpolation.** Make one variation for soft and one for loud, blend between, shape the curve. The user makes the soft version | Not described. Listed as beta 0.10 |
| **Audialab Emergent Drums 2** | Server-side generation of samples, including variations of your own ([Bonedo](https://www.bonedo.de/artikel/audialab-emergent-drums-2-test/)) [SNIPPET] | None found | Makes sets of similar samples, not live per-hit synthesis |
| **Audialab Humanize** (alpha, 2023) | One sample in, about 30 s online, roughly 8-9 variations out ([BPB](https://bedroomproducersblog.com/2023/10/17/audialab-releases-humanize-alpha-one-free-copy-inside/)) [PAGE] | Velocity layers not mentioned | Yes, a round-robin pool. Some had a reversed noise tail |
| **Steinberg Backbone + DrumGAN** (Sony CSL) | GAN drum generator inside a resynthesis drum designer; splits tonal and noise ([SOS, 2021](https://www.soundonsound.com/reviews/steinberg-backbone)) [PAGE] | Hand-assigned velocity on filter, resynthesis "Purity" and more | No round-robin or variation feature mentioned |
| **Sonic Charge Synplant 2** | Machine learning finds synth settings that match a sample ([KVR](https://www.kvraudio.com/news/sonic-charge-releases-synplant-2-58889)) [SNIPPET] | Not learned, as far as found | No |
| **Splice Variations** (Apr 2026) | Five AI versions of a Splice sample ([MusicRadar](https://www.musicradar.com/music-tech/splice-launches-generative-ai-tools-that-fairly-compensate-sample-creators)) [SNIPPET] | No | Offline |
| **Sunhouse Sensory Percussion 2** | ML recognises *where* a real drum was hit; velocity, timbre and speed can be assigned to almost any knob ([manual](https://help.sunhou.se/v2/software-overview/software-concepts/)) [PAGE] | Yes, but **the user builds every mapping** | From the drummer's own playing |
| **XLN XO, Algonaut Atlas 2** | Similarity maps of existing samples | Ordinary sampler velocity | Not generative |

Audialab status: `audialab.com` did not resolve when I tried it on 21 Dec 2026. [Native Instruments](https://www.native-instruments.com/products/emergent-drums-2) and Plugin Boutique still list the product [SNIPPET]. I found no closure report. **Status not confirmed.**

Terra price: the maker's page showed $69, down from $99. Early users on [KVR](https://www.kvraudio.com/forum/viewtopic.php?p=9348955) are enthusiastic, though that is the developer's own announcement thread [PAGE].

Not covered: Output, and Native Instruments' own tools. I found no velocity-generating drum feature from either, but did not check them closely.

### 2.3 Tools that turn one sample into many

| Tool | Method | Real velocity timbre? |
|---|---|---|
| Audialab Humanize | Generative AI, small pool | Not found |
| [Rast Sound Naturaliser 2](https://www.kvraudio.com/news/rast-sound-releases-naturaliser-2-micro-variation-effect-plug-in-64618) [SNIPPET] | Random spectral, transient and colour changes per time slice | No, random only |
| [Klevgrand OneShot](https://klevgrand.com/products/oneshot) [SNIPPET] | "Humanize" amount per trigger, plus normal round robin and layers | Only if you supply layers |
| Steinberg Backbone | Velocity assigned by hand to resynthesis controls | Hand-made |
| Any sampler | Velocity to filter cutoff, random pitch and start point ([VI-Control thread](https://vi-control.net/community/threads/how-to-create-round-robin-with-a-single-sample.141296/)) [SNIPPET] | Crude; the usual advice |

**I found no shipped tool that derives realistic soft-to-hard timbre from one sample using behaviour learned from real drums.** Absence in this search is not proof.

---

## 3. Is anyone already putting real-drum dynamics on arbitrary sounds?

Ranked by closeness.

1. **TorchDrum (research plug-in).** [Paper](https://arxiv.org/html/2407.04547v1), [project](https://instrumentslab.org/project/torchdrum). [PAGE]
   - Same: small networks (linear, about 590, or about 9,500 parameters) trained on **real snare performances** (48 performances, 50-120 hits each) set 14 parameters of an 808-style DSP synth. It learns *differences between hits*, so the pattern of variation carries over to a preset.
   - Different: input is **live audio**, not MIDI velocity. Variation comes from the player, not from random values. The target is one 808 snare design with five presets. One model per performance.
   - Useful results: non-linear networks matched features better overall but were **not significantly better than the best linear one**. Frequency parameters gave poor gradients and had to be damped. Evaluation was one drummer, informal.
   - Follow-ups: [NIME 2025](https://nime.org/proc/nime2025_66/) extends to black-box synths and VSTs; [AIMC 2026](https://arxiv.org/html/2609.08587) works with a percussionist on gesture mapping.
2. **Neutone Terra.** Same: neural, endless per-hit variation, non-acoustic sounds. Different: velocity chooses between points rather than driving a learned response, and stated training sources are electronic hardware, not a drum played soft to hard.
3. **SWAM Percussion Designer.** Same: impossible instruments with physical hit-to-hit behaviour. Different: hand-designed physics, nothing learned from recordings.
4. **Sunhouse Sensory Percussion.** Same goal: real drumming expression on any sound. Different: needs a real drum and sensor, and the user designs the response.
5. **Fazertone Neural Drumkit.** Same: soft-to-loud timbre change on generated sounds. Different: blends two user-chosen sounds; no learned rule for what "softer" means.

**The gap:** learned rather than hand-assigned response, driven by plain MIDI velocity, transferable to sounds that are not drums, with learned rather than uniform randomness.

**What the reception suggests**

- Users punish "half real". MODO DRUM is criticised as neither realistic enough nor free enough. Aiming at novel sounds avoids that comparison.
- Audible steps and repeated-sounding rolls are the usual complaints. Test a 1-127 ramp and a long 32nd-note run, as SOS did.
- Roland, with decades of modelling, returned to samples for its flagship acoustic sounds. Realism of *acoustic* drums is a hard place to compete.
- Carry-over from a still-ringing hit is now a selling point (SWAM).

---

## 4. Patents

### 4.1 Granted and possibly in force

**Roland US 11,127,387 B2: the closest live patent** [CLAIMS READ, [USPTO copy](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11127387)]

- *Sound source for electronic percussion instrument and sound production control method thereof.* Priority 21 Sept 2016 (JP), PCT filed 20 July 2017, granted 21 Sept 2021.
- Status: granted; current fee status **not confirmed** (the first US renewal fee fell due around 2025). Nominal expiry about **21 Sept 2038** (includes 428 days' adjustment). JP/EP/CN relatives not confirmed.
- Claim 1 in plain words: the sound source of an electronic percussion instrument *that has a struck surface and a strike sensor*. It **stores** data for two or more strike conditions. For each condition it holds pitch and amplitude envelopes for sine components separated from a recording, **and the leftover residual**. It rebuilds the sines according to the detected hit and adds the residual. Claim 11 is the method version. Dependent claims add weighted blending between conditions, start phase, hit strength and hit position.
- Closeness: **medium to high in concept.** Sines plus residual, varied by hit strength, is our neighbourhood.
- Differences to keep: no stored per-velocity envelope tables; no stored residual waveform taken from recordings (generate noise from filter settings instead); parameters computed by a network from velocity and random values.
- For a lawyer: whether learned weights could count as "stored waveform data", and whether use with an e-drum pad matters for a plug-in that only receives MIDI.

**Sunhouse Technologies family** (priority 25 Sept 2014) [CLAIMS READ on Google Patents, where all four showed "Active"]

| Number | Granted | Claims in plain words | Closeness |
|---|---|---|---|
| [US 9,536,509](https://patents.google.com/patent/US9536509B2/en) | 3 Jan 2017 | Claim 1: two-sensor drum pickup. **Claim 6:** find an onset in audio, build a multi-dimensional representation, classify it, output a sound chosen by class | Low for MIDI input; **relevant if we ever accept audio from a drum** |
| [US 10,283,101](https://patents.google.com/patent/US10283101B2/en) | 7 May 2019 | Claim 1 is broad: classify an audio event by comparing its representation with expected ones | Same |
| [US 11,308,928](https://patents.google.com/patent/US11308928B2/en) | 19 Apr 2022 | Sensor and cymbal-clamp hardware | None |
| [US 12,776,296](https://patents.google.com/patent/US12776296B2/en) | 27 Oct 2026 | Sensor hardware | None |

Google showed expiry of 25 Sept 2035 for the first three and 16 Mar 2039 for the fourth. Its "Active" label is its own assumption, not a legal finding. For US 9,536,509 the page listed only the 4th-year US renewal fee (paid July 2020); **I saw no 8th-year payment, which would have been due by about January 2025 including the grace period**. So that patent may have lapsed, or the record may be incomplete: status not confirmed. A security interest to D'Addario & Company was recorded 15 Sept 2026 (effective June 2022) on all four. The description mentions neural networks and resynthesis, but the independent claims I read do not claim neural drum synthesis.

**Others granted** [CLAIMS READ on USPTO copies; current status not confirmed for any]

| Patent | Dates | Claim 1 in plain words | Closeness |
|---|---|---|---|
| [US 10,068,557](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10068557) Google, *Generating music with deep neural networks* (NSynth) | Filed 23 Aug 2017, granted 4 Sept 2018, nominal expiry 23 Aug 2037 | Encoder/decoder network that predicts the **next audio sample** | Low: we output synth settings, not audio samples |
| [US 11,158,297](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11158297) IBM, *Timbre creation system* | Filed 13 Jan 2020, granted 26 Oct 2021, nominal expiry 24 Jan 2040 | Fingerprint a sound, use deep learning to make a matching patch, then make a second patch for a different kind of input source that complements it | Low to medium. **Look again if we add "drop in a sample and match it"** |
| [US 12,198,673](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12198673) Lemon Inc. (ByteDance), *Differentiable wavetable synthesizer...* | Filed 12 Nov 2021, granted 14 Jan 2025, nominal expiry 4 Nov 2042 | A network generates wavetables from timbre features of a sound dataset; a second, cheaper model starts from those wavetables and its output makes the audio | Low unless we learn wavetables |
| [US 11,514,876](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11514876) Yamaha, *Learning model generation method...* | Priority 2 Aug 2017, granted 29 Nov 2022, nominal expiry 11 July 2039 | A machine **physically strikes** a percussion instrument and learns from the sound how to adjust its playing | None: performance robot |
| [US 7,772,481](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7772481) MIT (Aimi), *Synthetic drum sound generation by convolving...* | Filed 3 Aug 2005, granted 10 Aug 2010, nominal expiry 24 Apr 2028 | Combine a stored drum recording with the **continuous force signal** from a struck sensor (convolution) | Low for MIDI; relevant to an audio-exciter mode |
| [US 10,043,506](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10043506) Casio | Priority 26 Sept 2016, granted 7 Aug 2018, nominal expiry 25 Sept 2037 | Pad that changes sound by where the other hand touches it | None |
| [US 9,837,062](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/9837062) Wernick Ltd | Filed 5 Jan 2017, granted 5 Dec 2017 | Work out strike location from one sensor's peak ratios | None |

### 4.2 Applications (not granted, as far as confirmed)

- **Yamaha US 2021/0366454 A1**, *Sound signal synthesis method, neural network training method, and sound synthesizer.* [CLAIMS READ, as published, [USPTO copy](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/20210366454)]
  - Priority Feb 2019, filed 3 Aug 2021. **Whether it was granted, changed or abandoned is not confirmed.** A granted claim could differ.
  - Claim 1 as published: make the tonal ("deterministic") part from control data; use a model to make the noise ("stochastic") part **from that tonal part plus control data**; add them.
  - Closeness: **medium.** A simple difference: compute tonal and noise settings side by side from the same inputs, and never feed the tonal result into the noise model.
  - This is the most useful status to look up.
- **Queen Mary University of London WO 2024/149988 A1**, sensing impacts on surfaces with real-time machine learning (Martelloni, Barthet; priority 10 Jan 2023) [SNIPPET, [listing](https://www.ipqwery.com/ipowner/en/owner/ip/1086964-queen-mary-university-of-london.html?rgk=IPType&rvk=Patent&rgk=Jurisdiction&rvk=WIPO)]. Claims **not read**. By title it is about sensor input, so probably not close for MIDI.

### 4.3 Expired by date: usable as open methods and prior art

**US 5,880,392, *Control structure for sound synthesis*: the most important find** [CLAIMS READ, plus the percussion passage, [USPTO copy](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/5880392)]

- Wessel and Lee, University of California. Earliest US filing 23 Oct 1995, granted March 1999. Nominal expiry **23 Oct 2015**. A search result also reports Google showing it expired for unpaid fees [SNIPPET].
- It describes a neural network that maps timbre position, pitch and **loudness ("dynamic")** to synth parameters.
- For percussion: each partial jumps to a peak and decays exponentially, so the network needs no time input and **outputs one amplitude and one time constant per partial**.
- It also outputs broadband noise levels per band and narrowband noise settings, is trained on recordings of real players (drums are named), and says the timbre space covers "an infinitude of virtual instruments".
- **Claim 24:** a trigger goes into the mapper, which outputs synth parameters including an exponential decay time.
- Not found in the parts I read: random per-hit inputs, or moving one instrument's learned dynamics onto another sound.

| Patent | Basis for expiry | Why it helps |
|---|---|---|
| [US 5,029,509](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/5029509) Stanford (Serra, Smith) [CLAIMS READ in part: 6-15] | Filed 1989, granted July 1991 | Sines plus **filtered noise** from stored spectral envelopes. Cited on Roland's patent |
| [US 6,111,181](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/6111181) Texas Instruments [CLAIMS READ] | Filed 4 May 1998, so about May 2018 | Analyse a recorded percussion note into decaying sines and rebuild it with a filter hit by an impulse |
| [US 5,614,686](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/5614686) Stanford (Van Duyne, Smith) [CLAIM 1 READ] | Parent filed 4 May 1993, so about May 2013 | Waveguide mesh; description covers drum membranes [SNIPPET] |
| [US 7,935,881](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7935881) MIT (Aimi) [CLAIMS READ: 1-27 and the start of 28] | Continues the Aug 2005 filing with no adjustment, so about **3 Aug 2025** | Convolution drums with player controls, covering real, idealised or synthetic instruments. Its sister 7,772,481 runs longer |

### 4.4 Looked for and not found

- A Google patent on DDSP itself.
- Patents from IK Multimedia on modal drums (only older unrelated ones, [SNIPPET](https://patents.justia.com/assignee/ik-multimedia-production-s-r-l)); from Sony on DrumGAN; from Native Instruments, Steinberg, Audialab or Neutone on drum generation.
- Any patent claiming "learned drum dynamics applied to other sounds", or a network mapping velocity to drum-synth settings, other than the expired Berkeley one.

These are "not found in a limited search", **not** "does not exist".

Seen and set aside as hardware or connection patents: Roland US 12,288,543 (virtual input ports) and US 2019/0266989 (drumhead); Drum Workshop US 2021/0225338 (convertible drums).

---

## 5. Published methods to build on (prior art)

| Year | Work | What it gives us |
|---|---|---|
| 1989-91 | Serra and Smith, deterministic plus stochastic synthesis (US 5,029,509 above) | Sines plus filtered noise |
| 1995 | Wessel and Lee (US 5,880,392 above) | Network to per-partial amplitude and decay, plus noise |
| 1998 | [Wessel, Drame, Wright, ICMC](https://cnmat.org/ICMC98/papers-html/removing-time-axis.html) [SNIPPET] | Networks versus memory-based models in real time; authors favoured memory-based for flexibility |
| c. 1998-2003 | [van den Doel and Pai, modal synthesis](https://persianney.com/kvdoelcsubc/publications/modalpaper.pdf) [SNIPPET] | Contact force into resonator banks; modes fitted from recordings |
| 2006 | [Aimi, MIT thesis on hybrid percussion](https://opera.media.mit.edu/publications/aimi_phd_thesis_2006_hybrid_percussion.pdf) [SNIPPET] | Why a velocity number loses information |
| 2019 | [Ramires et al., Neural Percussive Synthesis](https://arxiv.org/pdf/1911.11853); [Neural Drum Machine](https://arxiv.org/pdf/1907.02637) [SNIPPET] | Drum generation from timbre controls |
| 2020 | [DDSP](https://arxiv.org/pdf/2001.04643); [DrumGAN](https://arxiv.org/abs/2008.12073) [SNIPPET] | Training networks through DSP |
| 2023 | [Shier et al., transient and spectral synthesis](https://arxiv.org/pdf/2309.06649), [code](https://github.com/jorshi/drumblender) [SNIPPET] | Sines, noise and learned transients for drums |
| 2024 | [Shier et al., timbre remapping](https://arxiv.org/html/2407.04547v1) [PAGE] | Learning hit-to-hit differences and moving them to another synth |

The 2024 paper matters twice: it is the nearest method, and it is **public prior art** for "learn dynamics from a real drum, apply to a different synth sound". Check code licences before reusing anything.

---

## 6. Design suggestions that follow

1. Base the engine on the expired 1995 structure: velocity plus random values into a small network, out to per-mode amplitude and decay plus noise-band settings.
2. Generate the noise part from filter settings. Do not store residual waveforms cut from recordings (Roland).
3. Do not feed the finished tonal part into the noise model (Yamaha application).
4. Learn *differences from a reference hit*, as in the 2024 paper, so they transfer to other sounds.
5. Test a linear mapping first. The paper found it competitive.
6. Keep modes ringing between hits.
7. Treat audio input from a real drum, and "match this sample", as separate features needing their own patent check.
8. Keep dated notes of which public source each part came from.

## 7. Biggest uncertainties

- Current legal status of Roland US 11,127,387 and its foreign relatives.
- What happened to Yamaha US 2021/0366454.
- Patent coverage: no proper classification or assignee search was possible, and Japanese records were not searched.
- How Terra uses velocity beyond step selection, and whether any of its maps come from acoustic drums.
- How SWAM Percussion Designer handles velocity.
- MODO DRUM and Prismatic internals: neither maker documents them, so descriptions rest on marketing, interviews and reviewer inference.

If this becomes a commercial release, a patent attorney should look at the Roland patent first, then the Yamaha application.
