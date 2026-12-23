# Academic datasets of struck sounds: strike strength, repeats, position, sensors

Researched 2026-12-21. Sample libraries (SFZ, DrumGizmo, Hydrogen, Salamander...) are out of scope here.

**How to read the evidence tags**

- **[V]** = I read the page, paper, record or readme myself.
- **[L]** = I read the archive's *file listing* (names and sizes only) through partial web requests. No audio was fetched.
- **[S]** = search-result text only, not confirmed at the source.
- **[I]** = my inference.

"Model use" = what the licence says about a commercially released trained model. No licence below mentions trained models by name, so "NC" means the licence only grants non-commercial use of the data. This is not legal advice.

## Bottom line

1. Three datasets really fit the job: **MDLib2.2** (best labels), the **SDDS subset** (most hits on the most drums) and the **Dynamic Percussion Dataset** (smaller, but the only one of the three with a clear licence that allows commercial use).
2. **No downloadable drum dataset with a mechanical striker and calibrated force was found.** RealImpact has both, but on household objects, and the released files have the force divided out.
3. "E-GMD", "StemGMD" and "STAR Drums" have exact velocities, but the sound comes from a drum module or sample libraries. They teach how a *product* maps velocity to sound, not how a drum does.
4. Nothing found labels hits on an *already ringing* drum. ENST-Drums (continuous playing, 8 channels) is the best real source, after onset detection. The Oslo cymbal set has a few rolls.
5. The synthetic drum datasets I checked do not vary strike strength in a way that changes timbre. A nonlinear simulator would have to be used to make that data.

## Summary table

| # | Dataset | Struck by | Drums / objects | Hits | Strength label | Position | Repeats | Licence | Model use |
|---|---|---|---|---|---|---|---|---|---|
| 1 | MDLib2.2 (Drexel) | Human | Snare, 2 toms, 2 kicks (snares on/off), hat, 2 crashes, ride | 2,656 hits x 4 mic/mix versions | Stick height (4 steps; kick 5) + stroke weight (up to 3) | Up to 3 on drums | 4 (kick 6) | Custom: education/research only | Commercial use forbidden |
| 2 | SDDS, filtered subset | Human (inferred) | 10 snares, 48 drum+damping states | 3,994 | Peak level in file name | None | About 8-10 at a similar level [I] | None stated | Not addressed |
| 3 | Dynamic Percussion Dataset | Human (inferred) | Kick, snare, 3 toms, hat, cymbals, percussion | 596 | pp/p/mf/f/ff in file name | None | About 10 per level on drums | CC BY 4.0 | Allowed with credit |
| 4 | ENST-Drums | 3 drummers | 3 kits | 602 isolated + about 79,000 total events | None (derive from level) | None | "Several" per sequence | CC BY-NC-ND 4.0 | NC, no derivatives |
| 5 | Piezo Drum Vibration (2026) | 1 player | Kick, snare, 3 toms | 20,360 | None | Varied, not labelled per file | Very many | CC BY-NC 4.0 | NC |
| 6 | StemGMD single hits | Rendered | 10 Logic Pro kits x 9 pieces | 900 | 10 velocities, 30-127 | None | None | CC BY 4.0 (see caution) | Allowed on its face |
| 7 | E-GMD | Rendered from human MIDI | 43 Roland TD-17 kits | 444.5 h | Exact MIDI velocity | None | Yes, in context | CC BY 4.0 | Allowed with credit |
| 8 | SASS-E steelpans | Human (inferred) | 3 tenor steelpans | 13,313 | Varied, not labelled | Varied, not labelled | About 50 per note | CC BY-NC 4.0 | NC; names virtual instruments |
| 9 | RealImpact | Automated hammer | 50 household objects | 150,000 recordings | Calibrated force, but removed from release | 5 per object | 40 per point | MIT in repo | Allowed on its face |
| 10 | Oslo cymbal strokes | 1 percussionist | Cymbal | 72 takes | soft/medium/strong, p/mf/f | centre/mid/edge on some | 2-3 | CC BY 4.0 | Allowed with credit |
| 11 | IDMT-SMT-Drums | Mixed | 1 acoustic kit + synthetic | 608 files | None (acoustic kit played with varying velocity) | None | In loops | CC BY-NC-ND 4.0 | NC, no derivatives |
| 12 | Mridangam Stroke | 1 professional | Mridangam, 6 tunings | 6,977 | None | Stroke type | About 116 per type and tuning | CC BY-NC 4.0 | NC |

---

## Tier 1: directly useful

### 1. MDLib2.2, "Percussion Articulation Dataset" (Prockup, Schmidt, Scott, Kim, Drexel, 2013)

- Paper: [ISMIR 2013](https://archives.ismir.net/ismir2013/paper/000242.pdf) [V]. Page: [mattprockup.com/percussion-dataset](http://www.mattprockup.com/percussion-dataset) [V]. The old Drexel page did not answer.
- Download: [Dropbox zip](https://www.dropbox.com/s/p736vokha3240e6/MDLib2.2.zip?dl=0), still live, 2,101,823,136 bytes [L].
- **Size** [V readme, L listing]: 2,656 unique hits, each as direct, indirect (room), mono mix and stereo mix = 10,624 files. The zip holds them twice ("Flat" and "Sorted" folders). Sample rate is not stated in the readme.
- **Pieces** [V readme]: snare; 12" rack tom; 16" floor tom; "long" and "dead" kicks; 14" hat; 16" and 18" crashes; 20" ride. Drums were recorded with the snare wires on and off.
- **Labels in each file name** [V readme]: snares on/off, intensity, strike position, stick height, take number.
  - Stick height: the paper gives **8, 16, 24 and 32 cm**. The readme's own example calls step 4 "36cm (~ 14 inches)", so the exact top height is uncertain.
  - "Intensity" is *stroke weight* (staccato to legato), not loudness. The readme says height "corresponds closely with dynamics".
  - Position: centre / halfway / edge on snare; two positions for tom strikes.
  - On the kick, "height" means "heaviness of the foot press", 5 steps.
- **Counts per piece** [L]: snare strike 240, rim 320, buzz 288, cross stick 192; each tom: strike 192, rim 96, buzz 128; each kick 120; hat 320; each crash 80; ride 64. I confirmed exactly 4 takes for all 60 snare-strike combinations.
- **Licence** (LICENSE.txt inside the zip) [V]: "intended for educational and research purposes only"; the data may not be "otherwise exploited for any commercial purpose that is not expressly authorized by Xpressive Instruments LLC". The web page itself shows no licence, so it is easy to miss. Rights moved from Drexel to that company, so permission would have to come from them.
- **Suitability**: strength -> timbre **excellent** (the only set with a physical strength measure, position and weight crossed). Hit-to-hit **fair** (4-6 takes). Rolls: buzz strokes only.
- Stick height is a sensible stand-in for speed: Dahl, Grossbach and Altenmueller (2011) report a [close relationship between lift height and striking velocity](https://core.ac.uk/download/60467844.pdf) [S].

### 2. Snare Drum Data Set, SDDS (Matthew Cheshire, Birmingham City University, 2020)

- Paper: AES Convention 149, e-brief 626, [repository record](https://www.open-access.bcu.ac.uk/13027/) [V; PDF restricted to staff].
- **Full set** [V record]: 53 microphones, 10 snares, several damping methods, varied strike velocity, 48 performances, **2,544 WAV files** (48 x 53, so each file is one microphone's take of a whole performance [I]).
- **The full set appears to be offline.** A [2022 JAES paper](https://www.open-access.bcu.ac.uk/13985/1/21886.pdf) gives the address `http://dmtlab.bcu.ac.uk/matthewcheshire/audio/sdds` [V]. That host no longer resolves. The Internet Archive index lists one capture from 2021-12-04 of about 1 KB; I did not read it and found no archived audio.
- **A usable subset is live**: Jordie Shier's [ddsp-timbre-remap](https://github.com/jorshi/ddsp-timbre-remap) links [sdss_filtered.zip](https://pub-814e66019388451395cf43c0b6f10300.r2.dev/sdss_filtered.zip), 81.5 MB [V page, L listing].
  - One microphone (AKG 414, top) [V [paper](https://arxiv.org/html/2407.04547v1)]. The paper calls the set "SDSS"; it is the same thing.
  - **3,994 single hits**, 48 performances, 50-120 hits each, median 85 [L]. This matches the paper.
  - Drums: Gretsch, Mapex 13, Mapex Steel, Mapex Walnut, Premier, Tama 5.5, Tama 6.5, Yamaha Birch, Yamaha Maple, "wooden15". Damping: undampened, Moongel, 1" and 2" O-ring, Big Fat Snare [L].
  - Each file is 44,146 bytes: about 0.5 s if 16-bit mono 44.1 kHz [I]. Long ring is cut off.
  - Peak level is in each file name. Peak range within a performance: median **36.5 dB** [L, my calculation]. 54 files peak at full scale, so check for clipping, and some segments look like noise (peak 0.001).
  - In the one performance I listed in order (Tama 6.5, undampened), peaks come in **groups of roughly 7-10 at a similar level**, then jump. If that holds elsewhere it is ideal for separating strength from hit-to-hit variation [I].
- **Licence**: none stated on the record, the GitHub page or in the paper. The repo is Apache-2.0 for code only. Commercial use is therefore **not addressed; treat as no permission until the author agrees**.
- **Suitability**: strength -> timbre **excellent** (snare only, level is measured rather than controlled). Hit-to-hit **excellent**. Rolls: none.
- **Related findings to reuse**:
  - Listeners could tell strike velocities apart from timbre alone with loudness removed; attack time, decay time, fundamental and brightness all changed: [Cheshire, Stables, Hockman 2020](https://www.open-access.bcu.ac.uk/13026/) [V abstract].
  - The [thesis](https://www.open-access.bcu.ac.uk/14945/) adds more lower-mid energy and longer decay for harder hits [S]. The PDF is open but 66 MB; I could not read it with my tools. **Worth reading next.**
  - Shier et al. chose loudness of the transient as their strength measure because it "correlated with strike velocity in a preliminary study" [V].

### 3. Dynamic Percussion Dataset (Elias Nieminen, Tampere University, 2020)

- Record: [Zenodo 3780109](https://zenodo.org/records/3780109) [V]. Thesis: [urn.fi link](https://urn.fi/URN:NBN:fi:tuni-202004294449) [S; page refused access].
- **Audio is only 174.3 MB.** The other 1.9 GB is pre-computed embeddings and can be skipped.
- 24-bit, 44.1 kHz, mono, recorded in an **anechoic room** [V].
- **596 hits** [L], with the dynamic in every file name:
  - Kick, normal and damped: 5 levels (pp, p, mf, f, ff), 8-11 hits each.
  - Snare with wires on, wires off, and damped: 5 levels, 9-11 hits each.
  - Snare cross stick: 3 levels, 9-10 each. Snare buzz: 2 levels, 10 each.
  - High, mid, low toms: 3 levels, 9-11 each.
  - Closed hat 3 levels, 8-11 each; other hats, cymbals and percussion mostly 2-6 per level.
- **Licence**: CC BY 4.0 [V]. Commercial use allowed with credit.
- **Suitability**: strength -> timbre **good** (levels are the player's judgement, but levels are preserved only if files were not normalised: check). Hit-to-hit **good** (10 per level). One drum of each kind, so it cannot teach how *different* drums differ. No room sound, which makes it clean for modelling.

## Tier 2: useful for one part of the problem

### 4. ENST-Drums (Gillet and Richard, Telecom Paris, 2006; on Zenodo since July 2026)

- [Zenodo 21506051](https://zenodo.org/records/21506051), 9.6 GB, open download [V]. [Paper](https://archives.ismir.net/ismir2006/paper/000027.pdf) [V].
- 3 drummers, 3 kits, 8 audio channels, 16-bit 44.1 kHz, sticks/rods/brushes/mallets.
- **Isolated hits**: "sequences of several strokes separated by a few seconds of silence on each element" for each stick type. 108 sequences, **602 strokes** (139 + 180 + 283) [V]. About 79,600 annotated events in all (23,978 + 26,160 + 29,472). These are the paper's recording totals; the record says "a large part" is public, so the download may hold fewer.
- Strength is not labelled. The [E-GMD paper](https://arxiv.org/pdf/2004.00188) confirms there is "no velocity annotation" [V].
- Licence: CC BY-NC-ND 4.0, plus "No commercial use is possible" [V].
- **Suitability**: strength -> timbre fair (few isolated hits). **Best real source for rolls, ghost notes and ringing drums**, with close mics per drum.

### 5. Piezoelectric Drum Vibration Dataset (Sanchez-Pandique, Arenas, Poblete, Austral University of Chile, Nov 2026)

- [Zenodo 24626970](https://zenodo.org/records/24626970) [V, readme read in full]. Isolated hits are 213.6 MB of the 921 MB.
- **20,360 real hits** on a DW Performance kit by one player: kick 2,375, snare 7,011, 12" tom 5,693, 14" tom 3,958, 16" tom 1,323. Three tunings, 2B and 5A sticks, centre and off-centre.
- It is **sensor vibration, not microphone audio**: Roland triggers near the rim, sampled at only **8,000 or 11,025 Hz**, 0.66-0.72 s long.
- **No strength labels.** The readme warns that gain and velocity fields are "not a measurement of physical strike velocity or intensity". File names carry no tuning, stick or position label [L].
- Licence: CC BY-NC 4.0.
- **Suitability**: good for *how much* repeated hits vary in level and low-frequency shape. Not usable for brightness.

### 6. StemGMD single hits (Mezza et al., Politecnico di Milano, 2023)

- [Zenodo 7882857](https://zenodo.org/records/7882857): the file `StemGMD_single_hits.zip` is just **200.4 MB**, separate from the 1.13 TB set [V].
- 10 Logic Pro X acoustic kits x 9 pieces x 10 velocities (30 to 127) = 900 stereo files, 44.1 kHz/16-bit [V, L].
- Caution 1: file lengths repeat across neighbouring velocities, so several velocities may share one recorded layer [I].
- Caution 2: labelled CC BY 4.0, but the sounds are Apple's. I did not check whether Apple's terms allow this. Verify before any release.
- **Suitability**: handy test set of 10 kits with ordered velocities. One hit per velocity, so no hit-to-hit information.

### 7. E-GMD, Expanded Groove MIDI Dataset (Callender, Hawthorne, Engel, Google, 2020)

- [Magenta page](https://magenta.tensorflow.org/datasets/e-gmd) [V]; 90 GB zipped, 132 GB unzipped; [Zenodo copy](https://zenodo.org/records/4300943) 96.4 GB [V]. 44.1 kHz/24-bit.
- 45,537 sequences, 444.5 hours, 43 kits. **All kits are sounds of one Roland TD-17 module** (some 808/909, some acoustic-style), replayed from human MIDI [V [paper](https://arxiv.org/pdf/2004.00188)].
- Licence: CC BY 4.0 [V].
- **Per-hit audio is extractable, with work**: the files are full-kit mixes, so only hits with nothing overlapping are clean. Timing is also worse than advertised: a [Nov 2026 audit](https://zenodo.org/records/24662153) found only 48.7% of recordings within the claimed 2 ms, and supplies a free correction table [V].
- **Suitability**: learns Roland's velocity response, not real drum physics. Useful for testing a method at scale, or for how hits overlap in real playing. Since you already have GMD's MIDI, rendering it through your own two sampled kits is more relevant [I].

### 8. SASS-E steelpan set (Malloy and Tzanetakis, 2023)

- [Zenodo 7803316](https://zenodo.org/records/7803316) [V]. 13,313 single hits, 3 tenor steelpans, 48 kHz/24-bit, 9 h 25 min, 5.4 GB.
- "Approximately 50 strikes were recorded per note per instrument at a wide variety of dynamic levels and beating areas", aimed at "minute details and fluctuations in timbre" [V]. Strength must be measured from level.
- Licence: CC BY-NC, and "not to be used in a commercial sample library (such as a virtual instrument)" [V].
- **Suitability**: the best repeated-hit statistics found, but on tuned metal, not drumheads. Good for testing a variation model.

### 9. RealImpact (Clarke et al., Stanford, CVPR 2023): the calibrated-force one

- [Paper](https://arxiv.org/html/2306.09944v1) [V], [code and download script](https://github.com/samuel-clarke/RealImpact) [V].
- An automated mechanism swings a **PCB 086E80 impact hammer with a calibrated force sensor**. 50 household objects (bowls, pans, mugs, boards), 5 hit points each, 15 microphones at 48 kHz, 40 microphone-rig positions per point, one strike each, so **40 repeated strikes per point** [V].
- Peak force 1.07-298 N, mean 109 N. Spread between strikes at the same point: 11.7 N standard deviation on average [V].
- **Catch**: the public files are pre-processed. The archive I listed (19_Pan) holds only `deconvolved_0db.npy` plus geometry, meaning the force has been divided out [L]. The readme says the raw data is still to be released [V]. About 2.3-2.5 GB per object for the two I checked.
- Licence: MIT file in the repository [V]; whether it covers the audio is not spelled out.
- **Suitability**: poor for strength -> timbre as released. Its method is a good model for recording your own data.

### 10. Cymbal percussion, fourMs Lab, Oslo (Jensenius et al., recorded 2011, v2.1 July 2026)

- [Zenodo 21710617](https://zenodo.org/records/21710617) [V]. 72 takes, 44.1 kHz mono audio (38 MB) with motion capture of body, mallets and cymbal.
- File names carry soft/medium/strong or p/mf/f, damped or not, and centre/mid/edge for suspended-cymbal strokes; 2-3 takes each. Includes rolls with crescendo and diminuendo [L].
- Licence: CC BY 4.0. Too small to train on, useful as a check, including on an already ringing cymbal.

## Tier 3: checked, limited use

| Dataset | What it is | Why it ranks low | Licence |
|---|---|---|---|
| [IDMT-SMT-Drums](https://zenodo.org/records/7544164) [V] | 608 mono 44.1 kHz files, 287 MB; kick, snare, hat | One acoustic kit "recorded with varying velocities" but not labelled ([source](https://arxiv.org/pdf/2004.00188)) [V] | CC BY-NC-ND 4.0 |
| [Mridangam Stroke](https://zenodo.org/records/4068196) [V] | 6,977 strokes, 10 types, 6 tunings, one player, 130 MB | No strength label; hand drum | CC BY-NC 4.0 |
| [Freesound One-Shot Percussive](https://zenodo.org/records/4687854) [V] | 10,254 sounds, 1 s, **normalised, 16 kHz** | Unrelated single sounds; level removed | Per file, listed in licenses.txt |
| [29kSamplesDrums](https://zenodo.org/records/4958592) [V] | About 29,000 hits and combinations, one kit, 8 mics, 942 MB | Only instrument labels; most files I sampled are about 0.25 s [L, I] | CC BY 4.0 |
| [STAR Drums](https://zenodo.org/records/15690078) (2025) [V] | 181 GB, velocity per event | Drums re-rendered with virtual instruments from automatic transcription | BSD-3-Clause |
| [RWC Instruments](https://zenodo.org/records/17170844) (re-released Feb 2026) [V] | 50 instruments incl. percussion (nos. 40-44), 3 dynamic levels, rolls and rims, 14.2 GB | Only 3 levels; repeats not documented | CC BY-NC 4.0 |
| [University of Iowa MIS](https://theremin.music.uiowa.edu/MIS.html) [V] | Cymbals, gongs, tambourines, mallets; anechoic | The 2012 cymbal page is **ff only**, one file each [V] | "any projects, without restrictions" |
| [Philharmonia samples](https://philharmonia.co.uk/resources/sound-samples/) [V] | Orchestral percussion | No documented strength design | Free incl. commercial, not resold "as is" |
| [Tabla strokes](https://zenodo.org/records/4327350) [V] | 43 MB of single strokes | Minimal documentation | CC BY 4.0 |
| [4-way tabla](https://zenodo.org/records/24908253) (v2 Dec 2026) [V] | About 31,000 strokes in continuous playing, 170 MB | Stroke type only; useful for ringing drums | CC BY 4.0 |
| [Beijing Opera percussion](https://zenodo.org/records/1285212) [V] | Single strokes, 4 classes, 33 MB | No strength label | CC BY 4.0 |
| [MDB Drums](https://github.com/CarlSouthall/MDBDrums) [V] | 23 tracks, 7,994 onsets | Continuous music, no velocity | CC BY-NC-SA 4.0 |
| [ADTOF](https://zenodo.org/records/10084510) [V] | 359 h of music | Released only as mel spectrograms, on request | "internal non-commercial use" |
| RBMA13 | About 30 tracks, 103 min | No velocity, not isolated ([source](https://arxiv.org/pdf/2004.00188)) [V]; own page not checked | Not checked |
| [Greatest Hits](https://andrewowens.com/vis/) [V] | 977 videos, 46,577 drumstick actions, 69% hits, on everyday things ([paper](https://ar5iv.labs.arxiv.org/html/1512.08512)) | No strength label, stick sound mixed in; 20-50 GB | "creative commons 4.0", variant not checked |
| ObjectFolder-Real | 100 objects, hammer with force profile per impact [S] | [Download page](https://objectfolder.stanford.edu/objectfolder-real-download) returned **404** twice | Unclear |
| Sound-20K | Synthetic impacts (ICCV 2017) [S] | Not drums, simulated | Not confirmed |
| [Struck objects at different locations](https://zenodo.org/records/2563718) [V] | Box, bucket, bottle; 29-59 training hits per spot, 22 kHz | Toy scale, but clean repeat data | CC BY 4.0 |
| [Snare Drum Motion Capture](https://zenodo.org/records/1179168) (2015) [V] | 40 rudiments, video, audio, motion | The record holds **only the paper PDF** | CC BY 4.0 |
| [Hand Drumming Dataset](https://www.mistic.ece.uvic.ca/publications/2007_icmc_drumming.pdf) (2007) [V] | Pressure-pad data at 100 Hz, 6 techniques | No drum audio; old university link not tested | Not stated |
| Studio Cymbals ([2026 study](https://www.mdpi.com/2079-9292/15/8/1723)) [V] | 2,800 hits, 101 cymbals, 7 hit points | Commercial pack; strike force not documented | Commercial |

Not found: a public strike-position set for conga, djembe or handpan. Tindale's snare-position recordings (about 1,260 clips, 5 positions, used in the [Wu and Lerch 2016](https://archives.ismir.net/ismir2016/paper/000268.pdf) comparison [V]) had no download link. "ThudNet" did not turn up. Hugging Face search (drum, snare, percussion, cymbal, tabla, djembe, one-shot) showed nothing with documented strike strength; Kaggle and IEEE DataPort were only covered by web search, which found nothing suitable.

## Is there a mechanical striker with calibrated force?

**Not for drums with downloadable audio.** The closest:

| Work | Striker | What was hit | Data available? |
|---|---|---|---|
| RealImpact (2023) [V] | Automated calibrated hammer | 50 household objects | Yes, but force removed |
| [3D Auto-Drum Machine](https://www.mdpi.com/2079-9292/13/9/1787) (Electronics, 2024) [V] | Electromagnetic drumstick with force hammer; **20/30/40/50 N**, 16 positions, 1.53% mean force deviation | Aluminium sheet and two 8" splash cymbals | "within the article"; no repository. Only 96 waveforms analysed |
| Cheshire's robotic drum arm (2019-20) | Built for repeatable snare strikes; at the time only one velocity [S] | Snare | No dataset found |
| [BYU "thumper"](https://scholarsarchive.byu.edu/cgi/viewcontent.cgi?article=11914&context=etd) [S] | Automated drumstick for radiation measurement | Snare | Not checked |

The authors of the 2024 Auto-Drum paper and Cheshire are the two people most worth emailing (your decision; I contacted nobody).

## Training on simulated drums

**What the literature supports**

- **Mixing simulated and real impact sounds helped when real data was scarce.** ISNN (Sterling et al., ECCV 2018) found that adding synthetic modal sounds raised accuracy on real sounds by up to 11%, passing 90% with only 60% real data [V [paper](https://gamma.cs.unc.edu/ISNN/isnn-impact-sound_eccv.pdf)]. This was *classifying objects*, not generating sound. Attempts to make the synthetic audio more realistic did not significantly help.
- **PhysicsSliders** ([arXiv 2610.18597](https://arxiv.org/html/2610.18597), Oct 2026) trains a sound generator purely on simulated plates and bars with an impact-speed control (0.2-5 m/s). On real recordings only *damping* control was tested (rank correlation 0.976). Impact speed was tested **only against the simulator**, so strength control on real sounds remains unproven [V]. No code release mentioned.
- **wav2shape** ([2020](https://arxiv.org/pdf/2007.10299)) and **Perceptual-Neural-Physical** ([2023](https://arxiv.org/pdf/2301.02886)) each trained on 100,000 simulated drum sounds. Both keep the strike fixed: centre-only in the first, one fixed initial displacement in the second. wav2shape's authors name simulation-to-real transfer as future work [V].
- **Fitting a simulator to real recordings is fragile.** The 2025 differentiable modal paper fitted one real string and one RealImpact plate, both treated as linear, and warns it is "sensitive to initialisation" [V [paper](https://arxiv.org/html/2505.05940v2)].
- I found **no paper** that pretrains on simulated drums and then learns strike strength on real drums.

**Why it matters which simulator is used** [I]: in a linear membrane model a harder hit is just louder. Strength changes timbre only if the model includes tension modulation (pitch drops after a hard hit), stick contact that gets shorter or stiffer, or snare-wire collisions. Real toms do show this: [Kirby and Sandler 2020](https://dafx2020.mdw.ac.at/proceedings/papers/DAFx2020_paper_66.pdf) found the pitch-glide shape of the main mode changes regularly across 13 velocities on 32 toms, smoothly enough to blend between velocities [V; samples were from Superior Drummer 3, not released].

**Open simulators**

| Tool | Models | Licence |
|---|---|---|
| [jaxdiffmodal](https://github.com/rodrigodzf/jaxdiffmodal) (2025) | Tension-modulated membrane, nonlinear plate, string; GPU, differentiable. **Best fit** | GPL-3.0 ([PyPI](https://pypi.org/project/jaxdiffmodal/) metadata) [V] |
| [kac_drumset](https://github.com/lewiswolf/kac_drumset) | 2D finite-difference and modal membranes of any shape, with strike position, width, amplitude | "CC-BY" in its pyproject file [V] |
| [kac_drumset datasets](https://zenodo.org/records/23148121) (v2.0, Oct 2026) | 20,000 ready-made sounds, 48 kHz, 5 strike positions per drum, 11 GB. **No strength label** in the descriptions I read | CC BY 4.0 [V] |
| [VK-Gong](https://vkgong.ensta-paris.fr/) | Nonlinear circular/rectangular plates (cymbal and gong behaviour), Matlab | "freely available for scientific use" [S; site refused access] |

GPL-3.0 on a simulator covers its code. Using it offline to make training audio is different from shipping it in the plugin, but check before shipping anything derived from it.

## Ranked shortlist

1. **Dynamic Percussion Dataset**: start here. Small (174 MB), clean, 5 levels x about 10 hits on kick and snare, and safe for a released product.
2. **SDDS filtered subset**: the best snare data, 3,994 hits on 48 drum states in 81.5 MB. Ask Matthew Cheshire for permission first if anything will be released.
3. **MDLib2.2**: the best-labelled set, the only one with stick height x weight x position. Use for private research and for *checking* a model. Its terms forbid commercial use.
4. **ENST-Drums**: for ringing drums, ghost notes and fast playing. Non-commercial.
5. **StemGMD single hits**: quick 10-kit test set, once the Apple question is settled.
6. **jaxdiffmodal**: to generate strength-varying toms and kicks as extra training data. An experiment, not a proven recipe.

**Suggested use** [I]: fit the strength behaviour on the Dynamic Percussion Dataset plus your two kits, fit the hit-to-hit spread on the SDDS subset, and hold MDLib2.2 back purely as a test.

## Gaps and caveats

- No audio was heard or measured. Claims about levels come from file names.
- Not read: Cheshire's thesis (66 MB, over my tool's limit), the AES papers (paywalled/restricted), Nieminen's thesis (access refused).
- Check first on download: whether the Dynamic Percussion files keep their original relative levels, and whether loud SDDS hits are clipped.
