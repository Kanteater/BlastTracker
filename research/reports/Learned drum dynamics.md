# Learned drum dynamics

Research report for BlastTracker, 21 December 2026.

**The question:** can we give any sound, including made-up ones, the way a real drum responds to being played? What has
been tried, what recordings can we use, and what should we build first?

**How sure is each claim?** Claims marked ✔ were checked at the original source by the coordinating session. Everything
else was read by one of seven research agents; their notes say how each source was read (whole paper, part, or summary
only). Nothing here is legal advice.

---

## 1. The short answer

1. **The idea looks open.** We found no paper or product that learns both strike response and hit-to-hit variation from
   real drums and applies them to unrelated sounds. That means our searches came up empty, not that it can't exist.
2. **The halves of it have been done separately,** so it isn't a shot in the dark.
3. **The synth engine is the hard, unproven part.** We found no fully synthetic, strike-responsive acoustic drum that has
   passed a formal listening test. Testing the engine first is the right order.
4. **A neural network may not be needed.** In the closest study, simple straight-line rules did about as well ✔. The
   network has to earn its place.
5. **Snares are well covered by open recordings. Kicks are the gap.** Open kits add about 19 new snares but only about 8
   new kicks.

---

## 2. What has been tried

### Closest to our idea
- **Mapping a real snare onto an 808-style synth** ([Shier et al., 2024](https://arxiv.org/abs/2407.04547)). A tiny
  network (590 values) learned how each hit *differs from a reference hit*, and moved the synth's 14 settings the same
  way. It trained on 50-120 hits per performance and took minutes. The authors say the networks were "not significantly
  better than the best linear model" ✔. The code is Apache 2.0, so we may use it ✔. It needs a real drum as live
  input, and it copies variation from the player instead of creating any.
- **The follow-up** ([2025](https://nime.org/proceedings/2025/nime2025_66.pdf)). Linking loudness directly to how hard
  you hit worked well. Changes in the shape of the sound over time carried over poorly, and players disliked both too
  much and too little variation.
- **One piano note turned into every strength**
  ([2025](https://dafx25.dii.univpm.it/wp-content/uploads/2025/07/DAFx25_paper_32.pdf)). Starting from the **loudest**
  recording and working down beat starting from the quietest. Each piano needed its own training.

### What convinced listeners
- **In-between strengths of a tom** ([Kirby and Sandler, 2021](https://doi.org/10.1121/10.0005509)). Twenty listeners
  scored exactly 50%, pure guessing, when asked to pick the real one, even with only five recorded strengths to work
  from ✔. Only the drum's ringing tones were synthetic, and it was one tom.
- **The attack** ([2020](https://dafx2020.mdw.ac.at/proceedings/papers/DAFx2020_paper_66.pdf)). Removing a tom's attack
  detail above 2 kHz was noticed 123 times out of 125. Replacing it with a good model was not noticed. Five listeners.

### What didn't work
- **Letting the computer find a drum's pitches by trial and error.** In a study of struck objects, skipping the
  "measure them first" step more than doubled the error (0.019 to 0.045) ✔.
- **Big AI drum generators.** The single-hit ones we checked don't respond to strike strength, and several needed
  hundreds of thousands of private samples.
- **Random filtering to fake variation** ([2021](https://acris.aalto.fi/ws/portalfiles/portal/67780224/DAFx20in21_paper_22.pdf)).
  On a scale where one repeated hit scored 0 and real hits scored 100, it reached the 40-60 range.

---

## 3. How real drums behave

| Behaviour | How general is it? |
|---|---|
| Harder hits have shorter contact and a faster attack | General. About 8 down to 5.5 ms on a tom |
| Pitch starts higher and falls back on hard hits | General, but the size depends on the drum: 0 to about 165 cents measured |
| Harder means brighter overall | **Not general.** On one snare, 8 of 10 drummers got *darker* when louder |
| Where you hit changes the sound | General, and about as large an effect as how hard you hit |
| Repeats differ | Mostly the player, not the drum. Level and brightness tend to move together |
| Snare wires respond late and chaotically | About 9 ms after the hit, from simulation only |
| Hitting a drum that is still ringing | Nobody seems to have measured it |

- **Kick drums are barely studied.** We found no published measurements of a kick beater's force or contact time.
- **"Soft snares are buzzier" is unresolved.** Published sources disagree.

### Correction to our own kick measurement
We had said the SM Drums kick rises about 5 semitones with harder hits because the head stretches. **That was wrong.**
Re-measured properly, its loud part is one short thump about one cycle long, and harder hits make the thump *shorter*.
The ring afterwards settles around 33-35 Hz for most strengths. Details: `own_measurements_recheck.md`.

---

## 4. Recordings we can use

| Recording | License | What it adds | Size |
|---|---|---|---|
| [Dynamic Percussion Dataset](https://zenodo.org/records/3780109) | CC BY 4.0 ✔ | One kick and one snare at 5 strengths, about 10 hits each, almost no room sound ✔. **Snare with wires on and off** | 174 MB ✔ |
| [Frankensnare](https://github.com/sfzinstruments/karoryfer.frankensnare) | CC0 ✔ | 12 snares, 6-11 strengths, 4 repeats | 366 MB ✔ |
| [Big Rusty Drums](https://github.com/sfzinstruments/karoryfer.big-rusty-drums) | CC0 ✔ | One 24" kick, 14 strengths, 4 repeats | 620 MB ✔ |
| [Unruly Drums](https://github.com/sfzinstruments/karoryfer.unruly-drums) | CC0 ✔ | One 20" kick, one new snare, wires on and off | 676 MB ✔ |
| [Swirly Drums](https://github.com/sfzinstruments/karoryfer.swirly-drums) | CC0 ✔ | Deepest open kick: 22 strengths, 4 repeats (may be the same drum as Unruly's) | 869 MB |
| MuldjordKit, DRSKit (DrumGizmo) | CC BY 4.0 | 3 kicks, 2 snares, many mics | 5.3 GB |

Hit counts come from file listings and guides. Some kits share drums, so testing must be split by drum, not by kit.

**SM Drums' license is only partly settled.** The author, Scott McLean, offered it royalty free "to use in any
audio/video production for both commercial and private use" ✔. He doesn't mention software or training. It's fine for our
private tests; **ask him before anything learned from it ships.** Our copy is also an edited, level-adjusted version.

**Don't train on these:**
- **Commercial drum libraries,** even ones you own. Toontrack, XLN and Native Instruments all ban AI training.
- **Anything marked non-commercial or share-alike,** if BlastTracker may ever be sold.
- **The 10-snare research set (SDDS),** until its author gives permission. It has no stated license.

**Recording our own is realistic:** about three hours with one borrowed kit, a close mic and a cheap trigger could give
800-1,500 labelled hits. A few extra kicks would help most.

---

## 5. Products and patents

- **[Neutone Terra](https://neutone.jp/terra)** (new this month) makes small variations per hit and is trained on drum
  hits, percussion and Foley, including many hardware drum machines ✔. We found nothing saying it learned how real
  drums respond to strike strength.
- **Audio Modeling SWAM Percussion Designer** builds impossible instruments that keep ringing between hits. Nothing in
  its description says it learned from recordings.
- **Helpful old patent:** US 5,880,392 (Berkeley, filed 1995) covers a neural network controlling percussion synthesis,
  and has expired by date.
- **Take care with Roland US 11,127,387.** It covers storing a drum's separated tones *and* leftover noise for two or
  more strengths, then rebuilding hits from them. Calculate settings instead of storing those, and never replay stored
  leftovers per strength. This also affects the "split a loaded sample" idea, so check that design against it.
- **Take care with Yamaha application US 2021/0366454.** It feeds the tonal part into the noise part. **Our idea of the
  drum body driving the snare wires should be checked against it.** Physical models doing this are older and published.
- A patent lawyer should look at both before any sale. We couldn't confirm their current status.

---

## 6. Revised plan

**Step 1. Measure many drums.** Fix the weak spots in our measuring tool, then find which changes all drums share and
which belong to one drum.

**Step 2. Engine copying test (no network).** Start with the anechoic kick, then the snare with wires off, then on. Then
try a processed kick, an 808-style kick and one strange sound.
- Measure the ringing pitches first and keep them fixed per drum.
- Treat the strike as its own part, with a length that shrinks on harder hits.
- Compare three attacks by ear: a real recorded one, a calculated one, and shaped noise.
- **Pass mark 1:** the copy is as close to the original as two real repeats are to each other.
- **Pass mark 2:** with the body locked, changing only the strike and a few related controls matches soft, medium and
  hard hits.
- Your blind listening decides.

**Step 3. Predict soft hits from a loud one, on a drum left out of the measurements.** Compare simple rules with plain
volume plus a tone control. If the rules can't win, stop and rethink.

**Step 4. Natural variation.** Measure how real repeats differ, keeping the changes tied together, and add an amount knob.

**Step 5. The big unknown: strange sounds.** Put snare behaviour on something that isn't a drum, match the loudness, and
see whether you can hear which hit was harder. We found no published test of this.

**Step 6. Only now, a network, trained on the GPU.** It stays only if it beats the simple rules on drums or strengths it
has never heard.

**Before building Step 2:** have Codex critique the engine design.

---

## 7. Biggest uncertainties

- Whether a synthetic snare can convince. The wires are the least studied part.
- Whether drum behaviour sounds natural on non-drum sounds.
- How many different drums are enough. Nobody seems to have published an answer.
- US law on training with sound recordings is unsettled, with no fair-use ruling on it yet.
- The best unread source is [Cheshire's snare thesis](https://www.open-access.bcu.ac.uk/14945/), of which we read only
  parts. In its one-snare comparison, hard hits were less bright, rang longer, and had a fundamental about 20 Hz *lower*,
  which conflicts with the small rise we measured.

---

**Notes behind this report:** `research/research_notes/Learned drum dynamics/` (neural synthesis, behaviour transfer,
acoustics and perception, open kits, academic datasets, own data and licensing, products and patents, our kick re-check).
