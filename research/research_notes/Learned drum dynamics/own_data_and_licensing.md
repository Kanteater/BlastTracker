# Making our own drum-dynamics data, and what sample licences permit

Research notes, 21 December 2026. Not legal advice.

**How to read the source marks**

- **[R]** I read the original text (page or extracted PDF text) of the relevant part.
- **[F]** I opened the page through a fetch helper that returned a summary with short extracts; I did not see the full text.
- **[S]** Search-result snippet or abstract only. Treat as a lead, not as verified.
- **Inference** marks my own reasoning.

Vendor licence clauses are paraphrased with their clause numbers, not quoted, because they are copyrighted texts (one short quote is given, for the most important clause). US government documents and Creative Commons texts are quoted directly. Check the linked clause before relying on the exact wording.

---

## 1. Bottom line

1. **Own data is realistic.** One published dataset got a full soft-to-loud range from a snare in about 3.5 minutes per take, averaging 86 hits, with one drummer told to use their full range, repeat levels, and let each hit ring out. A borrowed kit and one evening would give several drums at that density.
2. **Hits per drum are cheap. Different drums are the hard part.** I found evidence that about 85 hits is enough to train a small model *for that one drum*. I found no published learning curve saying how many *different* drums are needed before a model works on an unseen one. We would have to measure that ourselves.
3. **You don't need a robot.** Human hits plus a separate strength measurement (drum trigger or contact mic on a spare interface channel) is the best value. A cheap striker helps with one narrow question: how much does a drum vary when the strike does not.
4. **Do not train on commercial drum samplers.** Toontrack, XLN and Native Instruments now ban AI training explicitly. BFD bans making sample libraries in any form.
5. **Prefer CC0, then CC BY. Avoid NC for anything that may be sold. Treat SA as "keep out" for a closed plugin.**
6. **US law is unsettled, and the newest appeal ruling is not comforting.** The Third Circuit (September 2026) rejected fair use for a non-generative tool trained on a competitor's content to build a competing product. That pattern is closer to "train on a commercial drum library, ship a drum plugin" than the chatbot cases are (inference).

---

## Part A. Making the data

### A1. How others record multi-velocity hits

| Source | Hits / layers | Useful detail | Mark |
|---|---|---|---|
| [Cheshire PhD thesis, SDDS dataset](https://www.open-access.bcu.ac.uk/14945/1/Matthew%20Cheshire%20PhD%20Thesis%20published_Final%20version_Submitted%20Jan%202023_Final%20Award%20Oct%202023.pdf) (PDF pp. 108-115) | 10 snares, 48 takes, 4,015 hits; 69-120 hits per take (mean 86); takes 171-246 s (mean 208 s) | One drummer, one room, fixed mics; full range, repeated levels, each hit allowed to ring out; gain set once so the loudest hit does not clip; 4 dampening products used to get more variety from each drum | [R] |
| [Toontrack staff post, 2018](https://www.toontrack.com/forums/topic/superior-velocity-layers-and-round-robins-vs-ezdrummers/) | Superior Drummer 3 default snare, centre: 80 hits in 24 layers. EZdrummer 2: 50 hits in 17 layers | A commercial benchmark for one articulation | [F] |
| [Audient tutorial](https://audient.com/tutorial/how-to-sample-a-drum-kit/) | 16 layers is considered plenty for a snare; 3-4 full sets for round robins | Dry room; tune first and remove rattles; leave silence between hits; either repeat one level or crescendo through all levels; snares off when sampling kick and toms; one good mic moved around is acceptable | [F] |
| [Sound On Sound, April 2025](https://www.soundonsound.com/techniques/pro-tools-creating-drum-sample-libraries?amp) | No fixed count; several alternatives at each level | Consistent hits give the best results; tight trimming at the transient; consistent naming | [F] |
| [Kirby & Sandler, JASA 2021](https://qmro.qmul.ac.uk/xmlui/handle/123456789/98182) | One tom at 67 strike strengths | Interpolating modes between measured strengths was reported as continuous across the set | [S] |
| [SM Drums (BPB)](https://bedroomproducersblog.com/2015/03/19/sm-drums-free-samples/) | Up to 127 layers and 4 round robins | Samples left un-normalised to keep the natural level relationship | [F] |

**Do**

- Set gain for the loudest hit and never touch it. Never normalise. Relative level is data.
- Record 24-bit. In the thesis, soft and hard snare hits were 100 and 125 dB (unweighted), so 25 dB apart, measured at mic distance [R, PDF pp. 70-71]. Ghost notes go lower.
- Use a close mic. The thesis used about 4 inches above the head and 2 inches over the rim, aimed at the centre, to reduce the room's influence while limiting proximity effect and overload [R, PDF p. 70].
- Log drum, size, head, tuning note, damping, stick, mic, distance and interface gain for each take.

**Sorting hits into strength order afterwards**

- [DrumGizmo's DGEdit](https://www.drumgizmo.org/wiki/doku.php?id=getting_dgedit) does this in open source: it detects hits against a threshold and gives each an energy level from one chosen "main" channel. Its guide warns that long enough pauses between hits matter. [F]
- **Do not sort by brightness.** On the thesis snare, spectral centroid, rolloff and brightness were all *lower* for hard hits, because hard hits added a lot of energy below 1 kHz. Decay was longer, and the measured fundamental was about 20 Hz lower. [R, PDF pp. 76-77] This was one snare at two levels, so it is a warning, not a general law.
- That fundamental shift **conflicts** with [Wagner's KTH thesis](https://www.speech.kth.se/publications/masterprojects/2006/AndreasWagner.pdf), where a harder stroke raised the fundamental by about 3 Hz through extra head tension [R, PDF pp. 32-33]. Different drums, no snare wires in Wagner's single-head setup, and different analysis. The direction of pitch change should be learned per drum, not assumed.
- **Inference:** use early energy (first 5-10 ms) from a trigger channel as the strength label, and keep mic peak and total energy as secondary labels. Using a label computed from the same mic signal the model must predict is partly circular.

### A2. Measuring or controlling strike strength cheaply

| Option | Published evidence | Verdict |
|---|---|---|
| **Drum trigger / contact mic on head or rim, recorded as an extra channel** | [Van Rooyen et al., NIME 2017](https://zenodo.org/records/1176149/files/nime2017_paper0001.pdf) used a Roland RT-10S trigger on the head as the measuring device for comparing strikers [R] | **Best value.** One extra input. Keep position fixed, since the reading depends on distance from the strike (inference) |
| **Slow-motion video of the stick tip** | [Van Rooyen thesis, 2018](https://dspace.library.uvic.ca/bitstreams/064964c5-e993-45f4-9e41-a8a2958875b8/download) got tip speed from a GoPro at 848x480, 240 fps, chosen because sensors on the stick could affect playing [R, PDF p. 50] | Good occasional calibration of trigger reading against stick speed. A phone with 240 fps should do (inference) |
| **Accelerometer / phone IMU on the stick** | Found only a hobby air-drumming project ([Drumless](https://www.rs-online.com/designspark/drumless)) [S] | Skip. Adds mass and changes the hit |
| **Gravity striker (pivoted stick dropped from a set height)** | [University of Hartford](https://acoustics.org/3pmua4-acoustical-analysis-of-3d-printed-snare-drums-chris-jasinski/) students built one with a very low-friction bearing to compare snares; no repeatability figures given [R] | Cheapest rig, silent, no electronics. Limited range, see below |
| **Actuator plus Arduino** | The thesis "robotic drum arm": real 5B stick pivoted in a mic clip, 12 V actuator, relay, Arduino Uno, elastic-band return, driven by MIDI. 500 hits on a pad gave a mean MIDI velocity of 118, standard deviation 2; 471 of 500 had identical timing. **One fixed strength only**, about 90 dB [R, PDF pp. 88-91] | Good for "same strike, many times". Cannot sweep dynamics as built |
| **Servo or solenoid striker with adjustable height** | Table 1 of the NIME 2017 paper lists hit-to-hit loudness variation (percent SD, mostly earlier data by Long et al.): digital servo 2.9-3.7, solenoid with pivot 3.5-4.3, rotary solenoids 1.4-7.4 (two models), direct solenoid 5.1-9.5, voice coil 8.7-11.2 [R] | A digital servo is the sensible DIY choice if we ever build one |
| **Impact hammer released by an electromagnet** | [RealImpact](https://export.arxiv.org/pdf/2306.09944) records contact force in sync with audio, silently [R] | Lab-grade; overkill |

**Why gravity rigs can't cover the whole range (inference).** Speed at impact rises with the square root of drop height, so 2 cm to 50 cm is only a factor of 5 in speed, roughly 14 dB if level tracks speed. The human soft-to-hard range above was 25 dB. Use a rig for the middle and a person for the extremes.

**Why a person is not just a noisy robot.** [Dahl's review](https://vbn.aau.dk/ws/files/65339564/Dahl_J_AST_review_submi.pdf) reports that when players restrained the rebound, contact was shorter, peak force higher, and listeners heard a less full sound [R]. Grip changes timbre at similar strength. That is real "variation between repeated hits" and a robot will not produce it.

### A3. How many hits, how many drums?

**Hits per drum: decent evidence.**

- [Shier et al., NIME 2024](https://arxiv.org/html/2407.04547v1) trained small models (590 to about 9,500 parameters) on *single* SDDS takes with a median of 85 hits each. Training took minutes, on a laptop CPU as well. [F]
- That study reports no test on a drum the model had not seen. [F]

**Number of drums: no direct evidence found.** Nearest neighbours, from guitar-amp modelling:

- [Open-Amp](https://arxiv.org/pdf/2411.14972): a base model trained on 394 synthetic devices, then adapted to three unseen real pedals. With little data (down to 3 seconds) adapting matched or slightly beat training from scratch. [R]
- [PANAMA](https://arxiv.org/abs/2507.02109): 75 well-chosen recordings per amp matched a leading single-setting modeller in listening tests; the settings were chosen where an ensemble of models disagreed most. [S]

**Inference, for planning only:**

- Aim for **120-200 hits per drum setup**: about 5-8 minutes at the SDDS pace. More than that on one drum is worth less than another drum.
- Spread levels evenly, with extra at the soft end, plus one block of 20-30 hits all aimed at the same medium strength. That block measures repeat variation.
- Retuning, damping and different sticks multiply *conditions* cheaply, but they are not independent drums. **Never split one physical drum between training and test sets.**
- Run our own learning curve first: train on 2, 4, 6, 8 of the SDDS snares, test on the held-out ones. If error is still falling at 8, more drums will help. If it has flattened, hits, features or the model are the bottleneck. This costs nothing but time, provided SDDS terms allow it. I could not confirm an SDDS licence or a working download (server returned an error on 21 December 2026).

### A4. Household objects

**What carries over.** The *strike* side. Standard impact models treat the blow as a short force pulse whose length depends on impact speed and material: [DiffImpact](https://par.nsf.gov/servlets/purl/10341944) uses such a pulse (Hertz contact) separately from the object's own ringing, and fits it to real recordings of household objects [R]. On a real drum, Wagner also found contact time falling as strokes got louder [R, PDF p. 32]. So "harder hit means shorter pulse" is shared.

**What does not carry over.**

- Head tension rising with strength, which shifts the drum's modes (Wagner [R]; [Kirby & Sandler, DAFx 2020](https://dafx2020.mdw.ac.at/proceedings/papers/DAFx2020_paper_66.pdf) [R]).
- The head's own returning wave hitting the stick while it is still in contact, which stretches the contact and changes with position (Wagner [R, PDF pp. 31-36]).
- Snare-wire buzz, the kick beater, and air inside the shell (inference).

**Is there ready-made data?** RealImpact has 150,000 recordings of 50 objects with force signals, but its variables are strike position and mic position. I found no deliberate sweep of strike strength in the parts I read, so it is not a dynamics dataset. [R]

**Verdict:** useful for rehearsing the workflow, testing the trigger and slicing code, and perhaps pre-training. Not a substitute for drums, and I found no study showing transfer from objects to drums. Anything with a stretched skin (hand drum, tambourine, tom, practice drum) is worth far more than pots or buckets.

### A5. Rendering training data from a sampler or module you own

**Technically:** easy and tempting, but weak. A sampler with 24 layers holds 24 layers' worth of truth, with the rest produced by the playback engine (inference). Researchers have used such sources: Kirby & Sandler analysed tom samples and credit Superior Drummer 3 for at least one figure [R]. That shows it is done in academia, not that the licence allows it.

**By licence:**

| Product | What the terms say | Mark |
|---|---|---|
| **Toontrack** (Superior Drummer, EZdrummer) | [Current EULA](https://www.toontrack.com/end-user-license-agreement/), last updated 16 October 2026, section 6 "Terms of Use". Item (f) bans using any product or its sounds, MIDI or presets "as a source to develop or train any artificial intelligence technology". Item (g) separately bans using any sound, or a derivative of it, in software or apps for distribution. Permitted use is limited to musical and audiovisual works, games and live performance. An [older PDF](https://www.toontrack.com/app/uploads/pdf/Toontrack_Music_AB_-_Master_EULA.pdf) without the AI clause is still online; don't rely on it | [R] |
| **XLN Audio** (Addictive Drums) | [Terms](https://www.xlnaudio.com/terms_and_conditions) updated 26 January 2026. Section 7(5)(i) bans AI training in essentially the same words as Toontrack. 7(5)(g) bans making material for sample products | [R] |
| **Native Instruments** (Battery, Studio/Abbey Road Drummer) | [EULA](https://www.native-instruments.com/pages/end-user-license-agreements) version 2026-07-01. Section 3.1 denies any right to use the product or its audio for data mining or AI training. Section 3.7 bans using samples to make a sound library or sample-based product | [R] 3.1, [F] 3.7 |
| **BFD3** (inMusic) | No AI clause found. The [manual's licensing page](https://internal.bfddrums.com/manuals/BFD30/introduction.htm) grants finished musical works only and forbids making sample libraries of any kind, commercial or not, without written agreement. The installer EULA was not found | [R] |
| **GetGood Drums** | The [terms page](https://ggd.co/policies/terms-of-service) that Native Instruments links to for them covers the web shop and has no sample or AI clause. The product licence was not found | [R] |
| **Steven Slate Drums** | No EULA found online. Unknown. Read the one in the installer | not found |
| **Roland** (V31/V51 software) | The [software EULA](https://www.roland.com/us/support/by_product/v31/owners_manuals/bd2237f2-998d-44b2-b83f-367e22ef09e0/) section 2.2(O) bans using the software to build a competing product; 2.2(K) bans derivative works. No mention of sounds or AI. I found no terms specific to recording a hardware module's output | [F] |

**Roland precedent, with a caveat.** Google re-recorded human performances through 43 kits on a Roland TD-17 and released [E-GMD](https://magenta.withgoogle.com/datasets/e-gmd) (444 hours, with velocity labels) under CC BY 4.0 [R]. That is public evidence that it was done, not evidence that Roland gave permission. It also carries a module's designed dynamics, not a real drum's.

**Verdict: no.** For Toontrack, XLN and NI it is expressly forbidden. For the rest it is unclear, and the data is second-hand anyway. Absence of a clause is not permission.

---

## Part B. Licences and law

### B1. What Creative Commons itself says

Main sources:

- [Using CC-licensed Works for AI Training](https://creativecommons.org/wp-content/uploads/2025/05/Using-CC-licensed-Works-for-AI-Training.pdf), 2025 [R]
- [Guidance on CC Licensing in the Age of AI](https://zenodo.org/records/22261032), updated 27 August 2026, posted September 2026 [R]
- [Attribution & AI Outputs brief](https://creativecommons.org/wp-content/uploads/2026/03/Attribution-and-AI-Outputs-Issue-Brief-Mar-2026.pdf), March 2026 [R]

**The general rule (2026 guidance):** "If copyright does not apply to a particular AI use, neither do CC license conditions". CC says many AI uses in the US, EU and Japan currently fall under exceptions. It also says the 2026 guidance "does not substantially differ" from earlier resources.

**The cautious route (2025 document):** CC describes how to comply as if the conditions always apply. It says this will "almost certainly lead to overcompliance". For a hobbyist who may sell a plugin, this is the sensible standard to follow (inference).

| Licence | CC's cautious reading for a trained model | For our plugin |
|---|---|---|
| **CC0** | Not a licence but a public-domain dedication; attribution is not required, though CC recommends credit ([FAQ](https://creativecommons.org/faq/)) [R] | **Best choice.** Credit anyway |
| **CC BY 4.0** | "attribution could be a simple link to the source of the dataset used to train the model" | **Fine**, with a credits page (B3) |
| **CC BY-SA** | The model and its outputs, "if shared publicly, should be made available under the same CC license" | **Avoid** for a closed or paid plugin. On this reading, users' rendered drums would be caught too |
| **CC BY-NC** | Training copies, plus use and distribution of the model, "would need to be for noncommercial purposes" | **Avoid** if a paid release is possible. It applies from the first training copy, not only at sale |
| **CC BY-ND** | Should not be used as training data | Avoid |
| **"Royalty-free" packs** | Not a standard licence. Each pack has its own terms. [Splice](https://splice.com/terms) bans use of its sounds as AI training material [R]; [Loopmasters](https://help.loopmasters.com/hc/en-us/articles/27012699080348-Loopmasters-License-Agreement) likewise [S] | **Assume no** unless the terms clearly allow it. "Royalty-free" normally means free to use *in music* |

**When the conditions bite.** CC says attribution, share-alike and no-derivatives are triggered by publicly *sharing* the work or an adaptation, for example if the model has memorised a recording. NonCommercial is different: it covers every use needing copyright permission, including private copying.

**Freesound adds its own layer.**

- Its [2024 post](https://blog.freesound.org/?p=2082) says CC0 sounds carry no copyright-based training restriction, asks for a public list crediting all CC BY sounds used, and says NC sounds should not be used for training in a commercial setting. [F]
- Since [10 July 2026](https://blog.freesound.org/?p=2417) uploaders can state generative-AI preferences on top of the CC licence, including for older sounds. They are described as preferences, not licence terms. Respect them and record them per file. [F]

### B2. US position, December 2026

**No US court has yet ruled on training with sound recordings.** What exists:

| Decision or document | Outcome | Relevance to us |
|---|---|---|
| [Thomson Reuters v. ROSS](https://www2.ca3.uscourts.gov/opinarch/252153p.pdf), 3d Cir., 29 Sept 2026 [R]; [rehearing denied 2 Dec 2026](https://www.legal500.com/intelligence/united-states/intellectual-property/rehearing-denied-the-third-circuits-landmark-ai-fair-use-ruling-in-thomson-reuters-v-ross-stands-is-the-supreme-court-next) [F] | **Not fair use.** Commercial, competing product; use "minimally transformative, at best"; harm to a potential market for licensing training data counted. Binding only in the Third Circuit. Footnote 7 separates it from generative AI | The closest pattern to training on a rival's drum library |
| Bartz v. Anthropic, N.D. Cal., June 2025 ([CRS summary, Nov 2026](https://www.everycrsreport.com/files/2026-11-17_LSB10922_56f0fb052983cdada2204569a30437bc5a9af515.html)) [R] | Training on books was fair use; keeping pirated copies was not. $1.5 billion settlement approved July 2026 | Lawful source matters |
| Kadrey v. Meta, N.D. Cal., June 2025 (same CRS summary) [R] | Fair use on that record; the judge suggested market dilution could win other cases | Competing outputs may count against us |
| UMG and Sony v. Suno; Sony v. Udio ([tracker, updated 21 Dec 2026](https://ailawsuittracker.com/cases/umg-v-suno/)) [F] | Pending; no fair-use ruling. Fact discovery in the first Suno case closes 29 January 2027. Some labels have settled | The first direct sound-recording rulings may come from here |
| [Copyright Office report, Part 3](https://www.copyright.gov/ai/Copyright-and-Artificial-Intelligence-Part-3-Generative-AI-Training-Report-Pre-Publication-Version.pdf), May 2025 [R] | Still labelled [pre-publication](https://www.copyright.gov/ai/) [F]. Some training "will qualify as fair use, and some will not" (PDF p. 78) | Says an audio model making new recordings competes in the same market, while one removing distortion is "more transformative" (PDF p. 50) |
| US Justice Department brief, Sept 2026 (CRS summary) [R] | Argues that training language models on copyrighted text is lawful | An advocate's position, not law |
| Congress | Several bills pending, none passed (CRS) [R]. A new Senate bill to remove the fair-use defence was reported on [18 December 2026](https://www.law360.com/cybersecurity-privacy/articles/2569315) [S] | Watch |

**Learning behaviour versus copying recordings.** Points in our favour:

- **Imitation is allowed.** By statute, sound-recording rights do not reach an independent recording of other sounds, "even though such sounds imitate or simulate those in the copyrighted sound recording" ([17 USC 114(b)](https://www.copyright.gov/title17/92chap1.html#114)) [R]. The Ninth Circuit repeated this in [VMG Salsoul v. Ciccone](https://bpb-us-e2.wpmucdn.com/websites.umass.edu/dist/f/25833/files/2016/06/VMGSalSoul-v-Madonna-9thCir-2016.pdf) (2016) [R].
- **A single drum hit may have little or no copyright.** The Copyright Office's [Compendium, section 803.1](https://www.copyright.gov/comp3/chap800/ch800-performing-arts.pdf), says a sound recording needs a succession of sounds "rather than a single sound", and 803.5(B) says short recordings may lack enough authorship [R]. This is registration guidance, not a court ruling. A whole library may still be protected as a collection (inference).

Points against:

- **Training still makes copies.** The imitation rule protects the output, not the copying done on the way (inference).
- **Memorised recordings are a problem.** The Office says weights that have memorised protected expression may themselves infringe (PDF p. 33) [R]. A small model that predicts a few level and timbre parameters is far safer than one that generates waveforms (inference).
- **"Necessary" beats "convenient".** ROSS lost partly because it could have used free material instead: "ease is not a justification for copying" (slip op. p. 21) [R]. We could record our own drums, so a similar argument could be used against us (inference).
- **Circuits disagree on tiny samples.** The Ninth Circuit allows a "too small to matter" defence for recordings; the Sixth Circuit in Bridgeport did not (discussed in VMG) [R].

**Contracts are a separate risk.** Even if training were fair use, breaking an accepted EULA could be a contract claim. Courts are split on whether copyright law overrides such claims:

- Reddit v. Anthropic: a federal judge held on [30 March 2026](https://www.crowell.com/en/insights/client-alerts/northern-district-of-california-court-holds-state-tort-and-contract-claims-not-preempted-by-federal-copyright-act-remands-reddit-v-anthropic-to-state-court) that the contract claims were not overridden, and sent the case to state court [F]. The contract claim was reported as surviving again in [September 2026](https://natlawreview.com/article/terms-service-just-got-teeth-reddits-scraping-suit-against-anthropic-survives) [F]. My sources disagree about which court issued the September ruling.
- X Corp. v. Bright Data (2024) went [the other way](https://www.davispolk.com/insights/client-update/recent-district-court-decision-casts-doubt-terms-use-barring-data-scraping) [S].

**Outside the US** the answer can differ. A Munich court reportedly ruled against Suno in July 2026 [S]. It matters if the plugin is sold worldwide.

### B3. Attribution that should satisfy CC BY

[CC BY 4.0 section 3(a)](https://creativecommons.org/licenses/by/4.0/legalcode.en) asks for: creator name, copyright notice, licence notice and link, disclaimer notice, link to the material where practicable, and a note of modifications. It allows "any reasonable manner based on the medium, means, and context", including a link to a page holding the information. [R]

**Recommended practice (inference, built from that section, CC's 2025 document and Freesound's advice):**

1. A "Credits and training data" page on the website, plus the same text as a file in the installer.
2. A short line in the plugin's About box linking to it.
3. One entry per source, for example:

   > *[Title]* by [creator], © [year]. [Link]. Licensed under CC BY 4.0 ([licence link]), provided without warranties. We measured these recordings and used them to train the dynamics model. No recordings are included in the plugin.

4. For Freesound, list every sound: title, user, URL, licence, date downloaded, stated AI preference.
5. Do not suggest that creators endorse the plugin.
6. If the plugin also **ships** any CC BY audio, say so separately. Then attribution is plainly required, not just prudent.

Keep a frozen copy of each licence page with the download date. Terms change: Toontrack's was updated two months ago.

### B4. Rights in our own recordings

- The Copyright Office says a sound recording usually includes contributions from both the performer and the person who records it ([Circular 56](https://www.copyright.gov/circs/circ56.pdf)) [R].
- So if a friend plays, get a one-paragraph signed release covering recording, model training, commercial use and possible publication of the data.
- Rehearsal rooms may have rules about recording their house kit. Ask first (inference).

---

## 2. The simplest useful recording session

**Before (one evening at home):** rehearse on a floor tom, practice drum or bucket. Check the trigger channel, gain and slicing script.

**Kit:** interface with 2-3 inputs, one dynamic mic (SM57-type) per drum, one drum trigger or contact mic, REAPER, tape, notebook. Optional: phone on 240 fps slow motion.

**Session (about 3 hours, one borrowed kit, driest room available):**

1. Tune, remove rattles, turn snare wires off when recording kick and toms.
2. Mic about 4 inches above the head. Tape the trigger in one fixed spot. Mark the target circle on the head.
3. Play the hardest hit you intend to record, set gain with a few dB spare, then lock it.
4. For each drum, record in one continuous take:
   - three slow crescendos, softest to hardest, about 25 hits each;
   - 40 hits at random strengths;
   - 25 hits all aimed at the same medium strength;
   - 15 extra-soft hits.
   - Let every hit ring out fully. Total about 155 hits, 7-10 minutes.
5. Repeat with one change (retune, or damping, or another stick) if time allows.
6. Record 30 seconds of room silence. Photograph the setup.

**Yield:** kick, snare and two or three toms, each in one or two setups: roughly 800-1,500 labelled hits.

**Priority order for growing the set:** another physical drum, then another tuning, then more hits.

---

## 3. Licensing traps

1. **"I own the sampler, so I can train on it."** No. Toontrack, XLN and NI forbid it.
2. **"Royalty-free."** Usually covers music, not training or making instruments.
3. **NC data used "just for research".** If the project is headed for sale, NC is a problem from the first training copy, on CC's cautious reading.
4. **Share-alike creeping in.** One BY-SA source could, on that reading, pull the whole model under BY-SA.
5. **Mixed sets.** Freesound packs mix licences file by file. Log each file.
6. **Re-uploads.** A CC label is only as good as the uploader's right to apply it. Avoid "free" packs of unclear origin (inference).
7. **Datasets rendered from commercial samplers.** An open licence on the dataset does not clear the sampler vendor's terms (inference).
8. **Old EULA copies online.** Check the current page and its date.

---

## 4. Not found or not settled

- Any learning curve for how many different drums a timbre model needs.
- Any test of transfer from household objects to drums.
- Product licences for GetGood Drums and Steven Slate Drums, and the BFD3 installer EULA.
- A licence statement for SDDS.
- A phone- or stick-IMU method validated on acoustic drums.
- Any US ruling on training with sound recordings, or on small models that learn parameters only.
- The JASA paper by Kirby & Sandler was seen as an abstract only.

The deep-research instructions file named in the brief could not be opened (it sits outside this session's allowed folders), so these notes follow general good practice instead.
