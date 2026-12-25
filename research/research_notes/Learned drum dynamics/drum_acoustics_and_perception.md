# How real drums change with strike strength and from hit to hit

Research notes, 2026-12-21. Scope: physics, measurements and perception, kick and snare first, toms where kick/snare data is missing.

**How to read the source marks**

| Mark | Meaning |
|---|---|
| FULL | I opened the source text and read the parts cited |
| PART | I opened the source text but only read or searched the relevant sections |
| HELPER | Page read through a fetch tool that summarises; I saw its extraction, not the raw page |
| ABSTRACT | Only the abstract or repository record |
| SNIPPET | Only a search-result extract |
| SECONDARY | Another source reporting it |
| MINE | My own calculation or inference, not published |

---

## 1. Short answer

1. **The biggest hole is the kick.** I found no peer-reviewed measurement of a drum-kit kick beater: no contact time, force, beater speed, or felt-versus-hard spectra. Everything below about kick beaters is carried over from sticks on toms/snares, or from concert bass drums.
2. **Pitch glide with force is general, but its size is specific to the drum and its tuning.** Measured: about 0 / 22 / 65 cents on a floor tom, about 37 cents on a 14 in single head, about 10% (165 cents) on a concert bass drum. Our kick's 56 to 75 Hz is 506 cents. That is about three times the largest directly measured figure I found.
3. **Contact time shortens as force rises**: about 8 to 5.5 ms on a tom, and about 7.5 to 4.6 ms at the centre of a 14 in head. This is a well-supported cause of the faster attack.
4. **A harder snare hit is usually not brighter by spectral centroid.** 8 of 10 drummers got darker when louder, 2 got brighter. This supports our finding but shows it is not universal.
5. **Listeners can tell snare velocity from timbre alone**, with loudness removed. Getting timbre-versus-velocity right is therefore audible.
6. **Most hit-to-hit variation comes from the player, not the drum.** For a steady snare part: about 0.67 dB level SD and about 6% brightness SD.
7. **Strike position is a separate control.** Centre to rim moves individual low modes by about 5 dB in opposite directions.

---

## 2. Verdict on each provisional finding

| Our finding | Verdict | Why | Confidence |
|---|---|---|---|
| Kick: harder adds a lot of 1–4 kHz click | **Plausible, untested in the literature** | Consistent with shorter contact and more modes excited at high force on toms. No kick measurement exists that I could find. | Low–medium |
| Kick: starts higher when harder (56 to 75 Hz) | **Direction agrees. Size is unusually large.** | Glide with amplitude is well established. +34% is well above measured glides. Not physically impossible (section 3.3). | Direction high, size low |
| Kick: faster attack when harder | **Agrees** (by analogy) | Contact time falls with force on toms and snares. | Medium |
| Kick: very little variation between repeats | **Plausible, untested** | The drum itself repeats well, and a pedal fixes the strike point. But a library is curated, and I found no study of foot variability. | Low–medium |
| Snare: faster attack when harder | **Agrees** | Contact time falls with force. Snare attack time differs with velocity. | High |
| Snare: slightly longer wire decay when harder | **Agrees in direction** | A PhD study reports significantly longer decay at high velocity. I could not read the amount. It is for the whole sound, not wires alone. | Medium |
| Snare: very small pitch rise | **Agrees** | About 3 Hz (37 cents) on a 14 in head, only on the loudest strokes. | Medium–high |
| Snare: NOT brighter overall when harder | **Mostly agrees, not universal** | Supported by Danielsen, Cheshire's thesis and Taylor. Contradicted by one magazine article and 2 of 10 drummers. | Medium |
| Snare: soft hits relatively buzzier | **Supported by one weak-access source, contradicted by another** | Taylor: noisier at low loudness. Sound on Sound: the opposite. | Low–medium |
| Library levels were re-staged | **Expected** | Another commercial library also has a non-linear, clustered velocity-to-loudness curve. | High |

---

## 3. Pitch glide (tension modulation)

### 3.1 What is measured

| Drum and condition | Glide with force | Source |
|---|---|---|
| Floor tom, 40 cm diameter, two heads, stick 5 cm from centre. (1,1) in-phase mode, settles to 158 Hz | Low 158 Hz (0 cents), medium 160 Hz (22 cents), high 164 Hz (65 cents). Centre displacement 2 mm, just under 4 mm, just over 5 mm | [Torin & Newton, ISMA 2014](http://www.conforg.fr/isma2014/cdrom/data/articles/000103.pdf) FULL |
| 14 in head, low tension, wood stick, 8-stroke crescendo. (0,1) near 138–140 Hz | About 3 Hz (about 37 cents), only on the two loudest strokes | [Wagner 2006](https://www.speech.kth.se/publications/masterprojects/2006/AndreasWagner.pdf) FULL |
| 33 cm tom | About 8% higher in the first 0.2 s than after 1 s | [Fletcher & Rossing, quoted on a forum](https://www.physicsforums.com/threads/do-drums-strings-have-a-pitch-bend-when-they-are-struck.919947/) SECONDARY |
| 32 cm tom | 160 cents (about 10%) | same, SECONDARY |
| Concert bass drum, 6 mm initial amplitude | About 10% (165 cents) | same, SECONDARY |
| Concert bass drum, 40–1000 Hz | Partials fall in frequency as amplitude decays; no size in the abstract | [Fletcher & Bassett 1978](https://pubs.aip.org/asa/jasa/article-abstract/64/6/1570/692077/Some-experiments-with-the-bass-drum) ABSTRACT |
| 9×10 in tom, commercial sample library, 67 centre hits, fundamental 131 Hz | Fundamental's sweep width grows to 45 Hz at the top. Negligible below −36 LUFS, where the loudest hit was −19.3 LUFS | [Kirby & Sandler, JASA 2021](https://aipp.silverchair-cdn.com/article-minimal/606515) HELPER |
| 7×12 in tom | Fundamental sweep spanned roughly 100–200 Hz | [Kirby & Sandler, DAFx 2020](https://dafx2020.mdw.ac.at/proceedings/papers/DAFx2020_paper_66.pdf) FULL |

Cautions:
- **Torin & Newton's numbers are coarse** (MINE). They averaged over the first 0.25 s, and that window gives 4 Hz frequency bins, which is about 43 cents at 158 Hz. Averaging also hides the true starting pitch. They used hand strikes, three repeats per level, and call the work preliminary.
- **Kirby's sweep width is not a starting pitch.** It is a spectral width, so it probably overstates the heard glide.

### 3.2 What the physics says

- Glide comes from the head stretching, so tension rises with displacement. In the usual model the slow part of the tension rise is **linear in the membrane's energy** ([Marogna et al., DAFx 2010](https://people.ece.cornell.edu/land/courses/ece5760/LABS/s2016/MarognaAvanziniBank_tension_modulation.pdf) PART). So glide should grow roughly with the square of amplitude (MINE).
- **Glide decays with the sound**: it lasts a few tenths of a second ([Avanzini & Marogna 2010](https://avanzini.di.unimi.it/downloads/publications/avanzini_taslp10.pdf) PART).
- **The simplest tension-only model (Berger) overshoots.** Matched to the floor tom at 5 mm, it gave 214 cents, against 67 for the fuller von Kármán model and 65 measured (Torin & Newton, FULL).
- **Tension-only also misses an audible effect**: in loud hits energy migrates to high frequencies through mode coupling ([Torin & Bilbao, SMAC 2013](https://www.ness.music.ed.ac.uk/wp-content/uploads/2013/06/BassDrumSMAC13_corrections.pdf) PART; Torin & Newton, FULL).
- **Lower resting tension gives larger glide** (forum summary of Fletcher & Rossing, SECONDARY). It follows from the model, because the same added tension is a bigger share of a small one.

### 3.3 Is 56 to 75 Hz believable for a kick? (MINE)

- +34% in frequency needs about +79% in effective tension.
- Rough estimate for a 22 in, 0.25 mm Mylar head at 56 Hz: a centre displacement of about 8–11 mm using the overshooting model, or about 14–20 mm if real glide is a third of it. The range covers air loading of one or two times the head's mass.
- Scaling the concert bass drum figure (6 mm gives 10%) needs about 12 mm.
- I found no published kick-head displacement to compare with, so this neither confirms nor rules it out.
- **Other explanations to test first**: the early window contains beater contact and click; short windows have poor pitch resolution at 56 Hz (one cycle is 18 ms); the two heads and the air create more than one low mode; the library may be processed.

**Suggested check:** track the phase of the fundamental after a narrow band-pass, starting after contact ends (about 10 ms), and fit f(t) = f_end + Δf·exp(−t/τ). Report Δf by velocity with an error bar.

---

## 4. Contact time, force and attack

### 4.1 Measurements

| Quantity | Value | Source |
|---|---|---|
| Contact time, tom, centre, pp to ff | About 8 ms down to 5.5 ms, falling non-linearly | Dahl 1997, reported in [Taylor 2017](https://jyx.jyu.fi/bitstreams/1ad3257a-6764-4f56-9aab-3a73f6544991/download) SECONDARY (Taylor read in PART) |
| Typical contact, mf, centre of tom or snare | 5–8 ms | [Dahl 2011 review](https://vbn.aau.dk/ws/files/65339564/Dahl_J_AST_review_submi.pdf) FULL |
| Contact, 14 in head, piano to forte | See table below | Wagner 2006, Fig. 4.7, values read off the plot by eye, FULL |
| Peak force, piano to forte | 3 N to just over 100 N (about 30 dB) | Wagner 2006 FULL |
| Peak force across players and levels | 1.8–106.8 N, mean 32.4 N (range about 35 dB) | [Dahl et al. 2011](http://www.sofiadahl.net/pdf/DahletalForumAcusticum2011.pdf) SNIPPET (site down) |
| Stick speed | About 0.2–20 m/s overall; accents averaging about 3.5–10 m/s | [Dahl 2004](https://www.academia.edu/4566518/) SNIPPET |
| Accent versus normal stroke | About 2× striking speed at every dynamic level | Dahl 2011 review FULL |

Contact time by position, 14 in single low-tension head (Wagner, Fig. 4.7):

| Position | Piano (ms) | Forte (ms) |
|---|---|---|
| Centre | 7.5 | 5.9 (4.6 without the second contact) |
| Off-centre | 6.6 | 4.25 |
| Two-thirds out | 5.9 | 4.0 |
| Rim | 4.3 | 3.0 |

### 4.2 What this means

- **Position changes contact time about as much as dynamics does.** Moving from centre to rim at piano shortens contact by more than going piano to forte at the centre.
- **The reflected wave matters.** It returns to the stick at about 4 and 6 ms, and loud centre hits at low tension can produce a double contact (Wagner, FULL).
- **Attack amplitude rose in proportion to peak force** (Wagner, FULL).
- **Harder hits on toms excite more modes and change the slope at high frequency** ([Dahl 1997](https://www.researchgate.net/publication/250634122_Spectral_changes_in_the_tom-tom_related_to_striking_force) SNIPPET).
- **Peak force is not the same as perceived hardness.** Strokes where the player restrained the rebound had higher peak force and shorter contact, yet eight non-drummers rated the normal strokes as fuller with a harder attack ([Dahl 2008 lay paper](https://acoustics.org/pressroom/httpdocs/155th/dahl.htm) HELPER). One force number does not capture a stroke.
- **Above 1–2 kHz the attack dominates the sound of a tom.** Removing content above 2 kHz was spotted in 123 of 125 trials; replacing the same band with a good model was not (67 of 125, chance) (Kirby & Sandler 2020, FULL; five drummers).

### 4.3 Kick beater: what is and is not known

- Research on bass drums covers concert drums (28–40 in), not kit kicks (16–28 in), and similarity is assumed ([Acoustics Today 2022](https://acousticstoday.org/wp-content/uploads/2022/11/The-Acoustics-of-the-Modern-Jazz-Drum-Kit-E.-K.-Ellington-Scott-and-Andrew-Morrison.pdf) FULL).
- Simulation authors also describe bass drum research as scarce (Torin & Bilbao 2013, PART).
- Felt versus hard: only practitioner reviews, which say hard beaters have more attack, but some felts are nearly as hard as wood ([Drum! Magazine](https://drummagazine.com/beat-it-43-bass-drum-beaters-reviewed/) SNIPPET).
- **A useful conflict:** one kit study suggests the kick is *noisier* (flatter spectrum) at LOW loudness, less clearly than the snare, possibly due to the pedal ([Taylor 2015](https://resonancias.uc.cl/n-36/a-new-approach-to-the-timbral-representation-of-a-nine-piece-jazz-drum-set-en/?lang=en) SNIPPET; page would not load). That does not directly contradict more click at high force, but it is worth testing in our data.

---

## 5. Snare wires and brightness

### 5.1 How the wires work

- The two heads are coupled by the enclosed air, strongly in the lowest modes and hardly at all at high frequency. Wires stay in contact for part of the cycle, lose contact, then strike back ([Rossing et al. 1992](https://aipp.silverchair-cdn.com/article-minimal/959717) ABSTRACT).
- **Delay:** in a simulation (28 g mallet at 5 m/s, 7 wires) the wires were furthest from the head at about 6 ms and hit it nearly together at about 9 ms, then became chaotic ([Torin et al., DAFx-14](https://www.pure.ed.ac.uk/ws/files/17485699/dafx14_submission_56_3.pdf) FULL). I found no measured delay.
- Later collisions randomise the motion ([Bilbao et al. 2015](https://arxiv.org/pdf/1405.2589) PART).
- Tighter wires give denser contacts and a brighter sound in simulation (Avanzini & Marogna 2010, PART).
- **Wires damp the drum tone.** One student measurement: 80 ms after the hit the fundamental was at 23.5% of its peak with wires on and 66% with wires off ([Madsen 2016](https://courses.physics.illinois.edu/phys406/sp2017/Student_Projects/Spring16/Robert_Madsen_Physics_406_Final_Report_Sp16.pdf) FULL; one hit per condition, weak).
- **Threshold for wires to leave the head:** often attributed to Rossing, but I could not find it in anything I could read. Sound on Sound says over-tight wires may never separate.
- **Sympathetic buzz** (wires excited by other drums): no measurements found.

### 5.2 Does harder mean brighter?

| Source | Conditions | Result |
|---|---|---|
| [Danielsen et al., JASA 2015](https://pure-oai.bham.ac.uk/ws/files/44723836/Danielsen_et_al_2015.pdf) FULL | 10 drummers, one metal snare, close mics, 64/96/148 bpm | Level versus early centroid was significant in 79 of 120 series: 68 negative (louder = darker), 11 positive. 8 drummers darker (one of them an outlier the authors sometimes exclude), 2 brighter, with the brighter trend weaker. The later part of the sound barely changed. |
| [Cheshire PhD 2023](https://www.open-access.bcu.ac.uk/14945/) ABSTRACT | Snare, several microphones | High velocity had more lower-mid energy and significantly longer decay |
| [Cheshire et al., AES 2020](https://www.open-access.bcu.ac.uk/13026/) ABSTRACT | Loudness removed, four microphones | Attack time, decay time, fundamental frequency and brightness all differed significantly. Direction of brightness not stated |
| Taylor 2015 SNIPPET | At least 1000 strikes per instrument | Snare flatness higher (noisier) at low loudness; centroid fairly constant |
| [Sound on Sound 2002](https://www.soundonsound.com/techniques/synthesizing-drums-snare-drum) HELPER | One drum, method not described | **Opposite:** light hits show clear drum modes, heavy hits a broad noisy spectrum with more highs |

How these can fit together (MINE):
- "Not brighter in balance" and "more highs in absolute terms" can both be true. The body and lower mids simply grow faster than the highs.
- Danielsen's drummers played one part at a fairly steady level. That is a narrow range, not pp to ff.
- Centroid and flatness measure different things. Our "buzzier when soft" is a flatness claim, so it should be compared with Taylor, not Danielsen.
- Player technique moves the result: two drummers reversed it on the same drum. Danielsen's authors suggest stroke position, stick angle and rebound.

**Design consequence:** make the loud/soft brightness slope a per-drum (and per-player) parameter that may be negative, zero or positive. Do not hard-code it.

---

## 6. Decay

- **Two-stage decay is real on a snare.** After a centre hit the 180–200 Hz (0,1) partial dominates, but it radiates quickly and soon drops below the modes with nodal diameters. Off-centre hits are dominated by those longer modes from the start ([Zhao & Rossing 1989](https://aipp.silverchair-cdn.com/article-minimal/730120) ABSTRACT). So decay depends on **position**, not only on strength.
- On a floor tom the in-phase (1,1) mode rang longest (Torin & Newton 2014, FULL).
- Adding the second head splits (0,1) and (1,1) into pairs but hardly changes stick contact (Wagner, FULL).
- Shell vibration adds very little to the snare's sound (Zhao & Rossing 1989, ABSTRACT).
- **Decay time versus strength:** only Cheshire's "significantly longer" for snare, without a number I could read. Nothing for kick.
- **Possible trap** (MINE): time to fall to a fixed level gets longer for any louder hit, even if the decay rate is identical. Measure decay as a slope in dB per second, per band.

---

## 7. Strike position and rimshots

- Centre to rim on a 14 in head: (0,1) falls 5 dB, (1,1) rises about 5 dB, the force pulse gets narrower and taller, and overall level falls (Wagner, FULL).
- Position can be recognised from sound: 1260 snare hits, centre/halfway/edge classified at about 90–99%, five positions at about 55–98% depending on the classifier ([Tindale et al. 2004](https://archives.ismir.net/ismir2004/paper/000235.pdf) FULL).
- It does not transfer neatly between drums: in 12,107 anechoic snare hits, uneven lug tuning made position effects inconsistent ([NUTS dataset, JASA 2024](https://researchers.westernsydney.edu.au/en/publications/deep-net-classification-of-drum-strike-location-with-non-uniform-/) ABSTRACT).
- Strike, rimshot, buzz stroke and cross-stick are separable at 95.6% on snare from average timbre alone, 98.7% with time evolution added, across mixed stick heights, intensities and positions ([Prockup et al. 2013](https://archives.ismir.net/ismir2013/paper/000242.pdf) PART). So a rimshot behaves like a **separate articulation**, not a very loud hit (MINE).
- **Not found:** measured rimshot spectra, or any study splitting variation into position versus force.

---

## 8. Hitting a drum that is still ringing

- **No measurements found**, for rolls, double kick or blast beats.
- The best source is an argument supported by a model: the drum's current motion changes how the stick interacts with it, and sampled rolls sound stuttered because the same sample replays whatever the drum is doing ([Laird PhD](https://slab.org/software/laird/joel_laird_thesis.pdf) PART).
- What must follow from the physics (MINE): residual motion adds to or cancels the new hit depending on phase; a head still stretched starts slightly sharp; a beater landing on a moving head changes contact. At 56 Hz a cycle is 18 ms, so phase at impact is effectively random in fast playing.
- At 200 bpm sixteenth notes are 75 ms apart, well inside the few-tenths-of-a-second glide. **For blast beats and double kick, state carry-over is likely to matter more than round-robin variation** (MINE, untested).

---

## 9. Player variation

**The drum repeats; the player does not.** Five hits from a hinged stick gave almost identical cavity-pressure traces; five by hand did not ([Wijnand et al. 2023](https://dael.euracoustics.org/confs/fa2023/data/articles/000602.pdf) PART; low modes only).

| Feature | Variation in steady playing | Source |
|---|---|---|
| Snare level | SD median 0.67 dB, middle half 0.53–0.84, range 0.24–1.44 (120 series) | Danielsen 2015 Table III; summary statistics MINE |
| Snare early brightness | SD median 83 Hz, about 6.3% of the mean, middle half 4.9–7.7% | Danielsen 2015 Table IV; summary statistics MINE |
| Hand timing | SD 2–7% of the interval | [Dahl 2005 thesis](https://www.diva-portal.org/smash/get/diva2:11296/FULLTEXT01.pdf) PART |
| Hand timing at 300 bpm | CV 0.015–0.065, worst in the left arm | [Dahl et al. 2011](https://vbn.aau.dk/ws/files/56213806/DahlGrossbachAltenmueller2011_ISPS.pdf) FULL |
| Hi-hat sixteenths, one virtuoso track | 156.6 ms mean, SD 8.7 ms | [Räsänen et al. 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4454559/) HELPER |

- **Accents are patterned, not random.** The hi-hat track showed a repeating high-low-medium-low, very high-low-medium-low cycle (Räsänen, HELPER). Long-range drift in that track was not typical: most drummers in a 132-track follow-up showed none ([arXiv 1904.11752](https://arxiv.org/html/1904.11752v1) HELPER).
- **Features move together.** Level and brightness correlated in about two-thirds of series (Danielsen, 79 of 120). Do not add independent random jitter to each.
- **Tempo matters.** Faster playing was louder and darker (Danielsen, FULL).
- **Timing feel and loudness are linked.** Laid-back and pushed strokes were longer or louder on snare ([Câmara et al. 2020](https://www.researchgate.net/publication/344339619_) SNIPPET).
- **Left versus right hand:** in 22 drummers the left hand struck slightly *faster*, and the difference shrank with practice ([Herff et al. 2026](https://pmc.ncbi.nlm.nih.gov/articles/PMC13408710/) HELPER; standardised effects, on a pad). An earlier lay paper found highest force in the right arm, from one player (Dahl 2008, HELPER). So no fixed "weak hand is quieter" rule.
- **Players differ as much as dynamics do.** One player's forte (4–6 m/s) matched another's mezzo-forte (Dahl et al. 2011, SNIPPET).
- **Not found:** kick-foot velocity variation, or left versus right foot on a double pedal.

---

## 10. MIDI velocity and level

- **No standard exists.** Across 7 synths, the range from velocity 1 to 127 ran from 11 to 89 dB. Peak level was usually fitted better by a square law than an exponential ([Dannenberg 2006](https://www.cs.cmu.edu/~rbd/papers/velocity-icmc2006.pdf) FULL). These are synth outputs, not drum hits.
- Form: a = (m·v + b)². For a chosen range R in dB with r = 10^(R/20): b = 127/(126·√r) − 1/126 and m = (1 − b)/127. For 40 dB: b = 0.0929, m = 0.00714.
- **A commercial tom library was not linear either**, and its hits clustered into velocity layers (Kirby & Sandler 2021, HELPER).
- **Physical anchors** for the full playing range: peak force about 30–35 dB (Wagner; Dahl 2011), stick speed about 40 dB as a ratio (0.2–20 m/s, SNIPPET).
- **Electronic drum modules:** no peer-reviewed velocity curves found, only forum posts showing that mounting changes the reported value.
- **Consequence:** do not learn the level law from the library. Learn timbre as a function of estimated strike energy, and set velocity-to-energy as a separate user curve.

---

## 11. Perception

- **Snare velocity is audible from timbre alone.** With loudness removed, all participants identified it, across four studio microphones (Cheshire 2020, ABSTRACT). Microphone choice did not affect this (Cheshire 2023, ABSTRACT). This is the only drum-specific test I found.
- **The same holds for orchestral instruments.** Across 40 instruments including timpani, pp versus ff was classified 92% correctly with level and 85% from timbre alone, with attack slope and spectral flatness among the main cues ([Weinzierl et al. 2018](https://api-depositonce.tu-berlin.de/server/api/core/bitstreams/d7d0f7af-e49b-4b86-8e7d-4293aef0440a/content) PART; a statistical classifier, not listeners).
- **Velocity matters in drum parts.** Transcriptions with predicted velocity beat constant velocity 919 to 456 in pairwise listening ([Callender et al. 2020](https://ar5iv.labs.arxiv.org/html/2004.00188) HELPER). This tests level and timbre together.
- **Few levels may be enough if you interpolate well.** Interpolated tom hits were indistinguishable from real ones (600 of 1200, exactly chance, 20 listeners) from as few as five measured levels (Kirby & Sandler 2021, HELPER). One tom only; no snare or kick.
- **Level differences:** roughly 1 dB or less is detectable for simple sounds ([review](https://arxiv.org/pdf/2307.00084) SNIPPET). Typical snare variation (0.67 dB SD) therefore sits near the threshold (MINE).
- **Not found:** the smallest audible velocity difference for drums, how many layers listeners can tell apart, or a controlled test of the "machine gun" effect.

---

## 12. General or specific to one drum?

| Behaviour | General | Varies by drum, tuning or player |
|---|---|---|
| Contact shortens, attack speeds up with force | Yes | Amount depends on tension, position and beater |
| Glide grows with force, near zero when soft | Yes | Size: 0 to 165 cents measured |
| More high-frequency attack energy with force | Likely (toms) | Kick unmeasured; beater dependent |
| Overall brightness rises with force | **No** | Sign varies, even between players on one snare |
| Wires respond late and chaotically | Yes (simulation) | Delay depends on depth, tension and wire tightness |
| Soft snare noisier | Unclear | Sources conflict |
| Longer snare decay when harder | Probably | One study, amount unknown |
| Position shifts mode balance | Yes | Pattern changes with lug tuning |
| Drum repeats if the strike repeats | Yes (low modes) | Wires are chaotic, so this may not hold for snare highs |

---

## 13. What the synthesiser must reproduce (MINE, from the evidence above)

1. **One continuous strike-energy input**, not switched layers. Drive attack, glide, click and wires from it.
2. **Excitation pulse whose width shrinks with force.** Start at about 8 to 4.5 ms for stick on head. For the kick this is a guess, so make it a beater-hardness control.
3. **Glide proportional to energy**, near zero more than about 17 dB below the loudest hit, decaying over a few tenths of a second. Depth is set per drum.
4. **Separate high-frequency attack component (above about 2 kHz).** It is where listeners notice errors.
5. **Snare wires as a second, delayed noise source** (about 6–9 ms after impact), driven by bottom-head motion, with a slightly longer decay when harder and a brightness slope that can go either way.
6. **Position as its own control**, shifting low modes by about ±5 dB and shortening contact toward the rim. Rimshot as a separate articulation.
7. **Correlated hit-to-hit variation**: about 0.7 dB level and 6% brightness for a steady snare part, moving together. Less for kick is reasonable but unproven.
8. **Persistent drum state between hits** instead of restarting. Most relevant to double kick and blast beats.

**Checks to run on our own data**
- Re-measure kick pitch after contact ends (section 3.3).
- Measure decay as dB per second per band (section 6).
- Report snare centroid AND flatness, split into 0–25 ms and later.
- Repeat on more than one kick and snare before treating any slope as general.

---

## 14. Evidence gaps and access problems

**No usable evidence found:** kick beater force, contact or speed; kick decay versus strength; re-striking a ringing drum; rimshot spectra; foot variability; electronic drum velocity curves; smallest audible velocity change for drums; repeated identical drum samples.

**Sources worth opening by hand**
1. [Cheshire PhD 2023](https://www.open-access.bcu.ac.uk/14945/). Free, but the 66 MB PDF was too big for my reader. **The best single follow-up:** it should hold the snare attack, decay, pitch and brightness numbers by velocity.
2. [Zhao thesis 1990](https://huskiecommons.lib.niu.edu/allgraduate-thesesdissertations/974/). Free, 1.5 MB, but refused automated access. Snare modes and radiation.
3. [Dahl et al. 2011](http://www.sofiadahl.net/pdf/DahletalForumAcusticum2011.pdf). Site down on every try. Force, speed and sound level by dynamic.
4. [Taylor 2015](https://doi.org/10.7764/res.2015.36.5). Link broken for my reader. It is the main support for "soft is buzzier", so it needs confirming.

**Weak spots in what is cited**
- Several key snare claims rest on abstracts (Cheshire) or a search extract (Taylor 2015).
- Wagner is a master's thesis on mostly a single low-tension head. Torin & Newton is a self-described preliminary study.
- The two Kirby studies use commercial library samples, so they share our own data's weakness.
- Table signs in Danielsen were lost in text extraction. The counts of negative and positive correlations come from the paper's prose, and the SD figures are unaffected.
- Recent work (2025–2026): I found new material on drummers' movement (Herff 2026) and on machine learning for drums, but no new acoustic measurement of kick or snare against strike strength.
