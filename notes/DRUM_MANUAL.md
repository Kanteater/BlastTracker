# How we build a BlastTracker drum

From one recorded hit to a drum you can play softer, harder, and over and over without it sounding like a machine gun.

**Who it's for.** The user, and Claude in later sessions. Every section starts with **In plain words**. **Exact details** follows: scripts, settings, numbers. Skip those unless you're doing the work.

**Keep it true.** When a method, tool, number or verdict changes, change it here in the same sitting and add a line to the log at the end. Then remake the PDF: `~/dev/pdf-venv/bin/python notes/manual_pdf.py`. If this manual and the code disagree, the code is right and the manual needs fixing. BlastTracker II gets a manual of its own when we start on it.

**How sure are we?** *By ear* = the user listened and decided. *Measured* = a script produced the number. *Guess* = nobody has checked.

Contents

1. What a drum is here
2. Choosing recordings
3. The whole path, and the one command that does it
4. Each step
5. Open hats and cymbals: the other way
6. What happens when a hit is played
7. How close it gets
8. Problems we heard, their causes and the fixes
9. Tried and rejected
10. What carries over to other sounds
11. Checklist for a new drum, and for a new kind of drum
12. Listening pages: the rules
13. Rules we stay inside
14. Gaps, and the log

---

## 1. What a drum is here

**In plain words.** There is no recording inside a drum. It is a recipe: a list of numbers that says which tones ring, how fast each one dies away, how much noise there is and when, and how the stick or beater hits. The plugin cooks every hit fresh from that recipe.

Your sample is only what the recipe is matched to. That is why you can do things a sampler can't: hit it softer and the *tone* changes, not just the volume. Bend it further, make it bigger, take the snare wires off.

One hit can't tell us everything. It doesn't show how the drum sounds when hit softly, or how two equal hits differ. We fill that in from **other real drums of the same kind**, measured from soft to hard. That is the trick the whole thing rests on: *the sound comes from your sample, the behaviour from real drums.*

| Part | What it is | Where it comes from |
|---|---|---|
| Tones | the ringing of the drum, each with its own pitch, size and fade | your sample |
| Noise | hiss, slap and rattle in 30 pitch ranges, new on every hit | your sample |
| Strike | how long the stick or beater pushes, and how much of that push you hear | your sample |
| Pitch drop | how the pitch falls after the hit | your sample |
| Wires, click | snares only: the wires and the stick's first millisecond as their own parts | your sample |
| Soft to hard | what changes in the tone, for each pitch range and moment | other real drums |
| Hit to hit | how much equal hits differ | other real drums |
| Loudness | how much louder a hard hit is | a plain volume curve, set apart from the tone |

**Exact details**

- A drum is one `.blastdrum` file: JSON, only numbers, 13 to 70 KB. Written by `research/recipe/export.py` (kicks, snares, toms, closed hats) or `hats_make.py` (open hats, cymbals), read by `Source/DrumFile.h`, played by `Source/DrumEngine.h`.
- Tones: pitch, fade, size and phase, share of the pitch drop, a free volume curve. The drums made so far have 12 to 92; the plugin has room for 160.
- Noise: 30 bands, a third of an octave each, 25 Hz to 20 kHz, with loudness at up to 25 moments from 0 to 6.2 s.
- Strike: a push shaped `t * exp(-t / tau)`. Pitch drop: `sqrt(1 + B * exp(-k t))` times a freely drawn curve, so a synth kick's odd slide fits too.
- Everything else is described at the top of `research/recipe/engine.py`.

---

## 2. Choosing recordings

**In plain words.** One clean hit is enough. A fairly hard one is best: about 80 % of how hard the drum can be hit. Going softer from there rests on measurements. Going louder is a short step. If you start from a soft hit, all the hard ones are guesses.

- **Dry and close beats roomy.** Room sound gets learned as part of the drum.
- **The whole ring, if you can.** A sample that is cut off still works: we only learn up to the cut.
- **Let it be a typical hit.** If one overtone happens to ring too loud on that hit, the recipe copies that too. *Measured*: on the six test snares, what was still wrong at the sample's own strength was mostly the sample itself being a little unusual.
- **Clipped or crunchy samples are fine.** The grit is learned as part of the sound.
- **For open hats and cymbals, a soft hit as well makes a real difference.** One hard hit can't show how a cymbal turns bell-like when hit softly.

**For learning behaviour** (soft to hard) we need the opposite: many hits of one drum, soft to hard, whose loudness was never evened out. Kits where every hit was made equally loud are useless for that, and they misled us more than once.

**Exact details**

| Kit | Used for | Licence |
|---|---|---|
| Big Rusty, Unruly Drums, Frankensnare | behaviour and tests | CC0, free for anything |
| Dynamic Percussion (echo-free room) | behaviour and tests | CC BY, needs credit |
| Naked Drums | tests, equal hits; its levels are evened out | CC BY, needs credit |
| SM Drums | **private tests only**, never on the user's pages | the author has to be asked first |
| FL Studio sounds, the explosion | **private tests only**, never in the repo or the plugin | not checked |

- The drum's "struck at" value (`at`): 0 to 100 % spans 21 dB, so 1 % = 0.21 dB. 80 % is the usual answer. **By ear** (older kick engine): calling a kick 75 to 80 % gets "a little more high end dynamics from it without compromising plausibility much"; below that it "starts to fall apart".
- A soft hit for a cymbal: at most 21 dB under the hard one, because the plugin plays no softer than that. Softer ones pull the middle the wrong way (*measured*).
- Check a kit for odd takes and evened-out levels before learning from it. `research/drumlab/stray.py` found extra knocks in 12 of 56 Big Rusty takes.

---

## 3. The whole path, and the one command that does it

**In plain words.** In the plugin: load a sample on a lane, press "Make a drum", say what kind of drum it is and how hard it was hit. The rest happens in the background, and you can keep playing.

```
your sample
  1  trim it, find the strike, notice clipping and old-sampler grit
  2  fit it three times from different starts
  3  keep the best one; if the low end isn't right, three more tries
  4  snares: find the wires, sharpen the click
  5  add the behaviour of its kind (soft to hard, hit to hit)
  6  measure how loud it comes out, write the file
your drum
```

| Kind in the menu | Name in the scripts | Time |
|---|---|---|
| Kick | `muffled kick` | about 1 to 5 min |
| Kick, open | `open kick` | about 1 to 5 min |
| Snare | `snare` (the crack fades on soft hits) | about 1 to 5 min |
| Snare, crack stays | `even snare` | about 1 to 5 min |
| Tom | `tom` | about 5 to 10 min |
| Closed hat | `closed hat` | 1 to 7 min |
| Open hat, cymbal | `open hat` | about 5 to 15 s |

Long, noisy sounds take longer: something like the explosion 20 minutes or more.

**Exact details.** What the plugin runs (`Source/DrumMaker.h` starts it):

```
cd research/recipe
~/dev/bp-venv/bin/python make.py <sample> "<kind>" <struck at, %> "<name>" \
    <drum folder> <job folder> [<soft hit> <its %>]
```

- `<sample>` can be a sound file, or `song.it:4` for sample 4 of a tracker song. That one is learned at the speed the song plays it most.
- Progress and errors: `<job folder>/status.json`. The job folder must exist. A file named `cancel` in it stops the work.
- What it learned from and the bare recipe stay in `research/out/recipe/made/` (never in git).
- The same sample gives the same drum. *Measured* on 27 December 2026: the closed jmind hat made twice, both files identical to the last byte. So a drum can always be made again, as long as the scripts are the same.
- An existing drum is never overwritten; the new one gets a number behind its name.
- When the computer is busy: `BLASTTRACKER_AT_ONCE=2` in front limits it to two fits at a time. **At most two heavy jobs at once on this Mac** (the user's rule).
- The finished drum lands in `~/dev/BlastTracker Drums`, in Kicks, Snares, Toms or Hats if those folders exist.
- A project keeps its own copy of a drum. After remaking one, pick it again on the lane.

---

## 4. Each step

### 4.1 Trimming the sample

**In plain words.** The computer finds the strike, throws away anything before it, and stops where the sound has died away. It also looks for flat tops (clipping), and for the old sampler's rate if the sample comes from a tracker song.

If the sample stops while the drum is still ringing, only the part before the cut counts. The drum then rings out by itself.

**Exact details** (`drop.cut`, `make.length`)

- Mono, 44.1 kHz, rumble under 20 Hz removed, loudest point at 0.5.
- Starts just before the first value above 5 % of the loudest. Ends 60 dB down, but keeps at least 0.25 s.
- How much is learned: 0.8 s if the sound is 30 dB down by then, otherwise all of it up to 5 s. Toms 1.2 s at most, open hats and cymbals 4 s.
- "Cut off" = still louder than −45 dB in the last 15 ms.
- "Clipped" = more than 3 % of the values sit at the ceiling.
- Tracker samples are learned **smooth** (`itsample.smooth`: straight lines between the values, as the plugin's own sample player does). See the fourth row of the table in section 8 for why.

### 4.2 The fit

**In plain words.** The fitter builds the sound up from nothing. It asks: where would one more ringing tone explain the most? It adds a few, nudges everything until it matches better, then checks each tone: *would noise have done just as well?* If so, the tone goes. Then it looks for the next ones.

From the third round on it also plays the recipe softer and harder while learning, and punishes anything that suddenly sticks out or drops away. Without that, tones hide behind each other and only add up at the one strength it heard.

It runs three times from different starts, because a single run sometimes gets stuck.

**Exact details** (`fit.py`, runs in `~/dev/modifier-venv`)

- Three starts, five rounds of 60 steps each, then a last polish.
- The score is how likely the recording is, if the tones are exact and the noise is random with the recipe's loudness. So noise is never compared wave by wave, only by how loud it should be.
- What a tone has to earn: 6 / 5 / 8 / 18 points (nats) at 100 / 500 / 1500 / 3000 Hz. Low tones are cheap because the ear hears them singly, high ones are dear because a crowd of them is hiss.
- Softer and harder while learning: push length times 1.35, 1.15 and 0.85, pitch drop times 0.3, 0.65 and 1.6.
- Toms (`RINGS`): the main note and its slide are measured straight from the wave first. If that one note explains over 70 % of the low end, the fit starts from it.
- Long snares (`LONG_SNARE`): a quiet, slow tone may no longer shut out a loud, short one.
- Runs on the processor. The graphics chip is only for very long sounds, one job at a time, through the Terminal panel, with the user's go.

### 4.3 Picking the best try

**In plain words.** The best score wins, with a bonus for tries that found the low end as a real note and not as rumble. A main note made of noise wobbles from hit to hit.

**Exact details** (`best.py`). Up to 0.1 bonus for the share of the wave under 300 Hz that is explained. Below 80 % (toms 95 %) three more starts are made. If it is still under 80 %, the drum comes with the note "the low end is not quite right, listen closely". Closed hats skip this test, since they have no low end.

### 4.4 Snares: wires and click

**In plain words.** Snare wires are not just noise that fades. They start about 10 ms *after* the stick, and they rattle at half the drum's pitch because only every second swing of the drum throws them. So they are their own part, with their own knobs.

The first millisecond of a real strike is a sharp spike that is nearly the same every time. Noise is too slow to make one, so the click is its own part as well.

**Exact details** (`wires.py`, `tick.py`, started by `drop.py finish`)

- The wires' start, pitch, depth and moment are read from the sample. The rattle lasts `87 ms * 10^(.038 * dB)`: longer on harder hits (dB against an 80 % hit).
- The click is ten loudness values over pitch, no stored waveform, tuned until the strike is as sharp as in the sample.
- What one hit can't show is a **typical snare**, the average of our six test snares: overtones on soft hits 40 %, extra crack on the loudest hits 50 %, no slide. *Measured*: setting these by hand per drum gained only 0.1 dB.
- If the sample was cut off, the wires' gate closes where it stops, with a release of 240 ms. That was the user's own setting for Znare: "sounds natural-ish".

### 4.5 Soft to hard

**In plain words.** For each kind of drum there is a table: when this drum is hit 10 dB softer, how much *more* does each pitch range drop, at each moment after the strike? A kick loses its slap quickly. A snare loses its crack but keeps its wires. A closed hat hardly changes at all. The Dynamics knob says how much of that table is used: 100 % is all of it.

Two more things follow the strength by rule, as on real drums: a soft hit pushes longer (duller), and the pitch drops less.

**Exact details** (`measure.py` makes the tables, `behave.py` uses them)

| Kind | Learned from | What it does |
|---|---|---|
| Kick | 3 muffled kicks | above 1.7 kHz about 10 to 14 dB in the first 10 ms |
| Kick, open | 2 open kicks | loses its top faster still, up to 8 kHz |
| Snare | 4 snares | loses 4 to 5 dB in the first 10 ms, from 700 Hz to 8 kHz |
| Snare, crack stays | 9 snares | mostly just quieter |
| Tom | 9 drums from 3 kits | click −4 to −6 dB, main note stays |
| Closed hat, open hat from one hit | a simple rule | 2 dB at the very top, nothing else |

- The numbers are dB per 10 dB softer, on top of the drop in loudness. 13 pitch ranges from 30 Hz to 16 kHz, 6 moments up to 350 ms.
- Where the drums of a kind disagree, the table is pulled towards "no change".
- **Half the table or all of it?** An older kick engine used the table of *one* drum, and there half of it worked best on two test kicks. Today's tables are averages, and all of it is the normal amount. *Measured* again on 27 December 2026 on three kicks the table never saw (`half_check.py`), miss in dB on softer hits, none / half / all: SM Drums 4.4 / 3.4 / **3.0**, Groove Bias 4.8 / 4.3 / **4.0**, Rock 3.5 / **3.4** / 3.6. So don't carry the "half" over.
- Push length goes with force^(−1/6). Pitch drop: 0.04 (log10 per dB) for kicks and snares, 0.09 for toms.
- Toms: most of the change comes right under a hard hit and less further down (`felt`, 7 dB). Up to 1.6 times the main note nothing is taken away early on.
- Snares also have "choke" (overtones fade more on soft hits) and "crack" (the hardest hits get more stick, not more hiss, from about 76 % up).
- Kept out of the learning, for testing: the Rock kick, the 14x8 birch snare, SM Drums, the FL Studio kits.

### 4.6 Never twice the same

**In plain words.** The noise is new on every hit, and the tones shift a little. On snares and toms every overtone goes its own way while the main note stays steady, because that is what real ones do.

It sounds random but isn't: the variation comes from the hit's **place in the song**. Play it again and you get exactly the same performance. Change one hit and the others stay as they were.

**Exact details**

- Pitch ranges move in up to 8 patterns taken from real drums (toms and closed hats: every range by itself). Single overtones on snares and toms: 2.5 dB. Tones within 4.5 % of each other move as one.
- Limits against freak hits: `1.7 * tanh(z / 1.7)`. This covers single overtones, the notes of open hats, and the pitch patterns **of snares only**. The patterns of kicks, toms and closed hats are not limited.
- The place = which time around, position in the order list, pattern, row, tick and lane (`PluginProcessor::addTrigger`). For live MIDI it is the position in the song to the nearest 1/48 beat.
- A hit's place on the grid counts, not its fine timing, so nudging a note doesn't change its sound.

### 4.7 Clipping and crunch

**In plain words.** These come last, like pedals after the amp. Clipping is a fixed ceiling, so only loud hits break up. Crunch is an old sampler's grit, the same on every hit.

Both start at **zero**. If the sample was gritty, the recipe has learned that grit already. What the knobs add is "spice", to taste (the user's rule, 26 December 2026).

**Exact details.** `engine.finish`, always after the fit and never part of it. The sample's ceiling, rate and bits are kept in the file, so Crunch at 50 % is that sample's own sampler. The rounding follows the sound's level, or its fizz would ring on after the drum has died away.

---

## 5. Open hats and cymbals: the other way

**In plain words.** An open hat isn't noise. It is hundreds of steady high notes that come back on every hit. The normal fitter would turn them into hiss, so these go another way: find up to 1000 notes directly, then let a little noise fill what they leave open. That takes seconds.

With a **soft hit as well**, every note gets two loudnesses and two fades, and everything between is worked out. On soft hits the hiss then dies down and the bell-like ringing stays, the way that cymbal really does it. The user on the first ones: "honestly a clear improvement".

Closed hats don't go this way. They are over too soon for notes to stand out, and every hit would sound too much like the last one. They use the normal fitter.

**Exact details** (`bank.py`, `hats_open.py`, `hats_two.py`, `hats_make.py`)

- Strips 120 Hz wide from 180 Hz to 17 kHz, listening from 30 ms after the strike. The method is called ESPRIT.
- Up to 20 notes per strip, or 48 if the sample is shorter than 1 s. The 1000 most audible stay.
- Loudness is read over a stretch as long as the measuring points are apart. The noise's *share* of the sound may only change slowly. Notes may come up by 3 dB at most.
- A sample cut off while it sounds: 36 dB down one step after its end, 90 dB after two.
- From hit to hit: each note's level by 2 dB, its phase by a quarter of a half turn.
- Two hits: blended straight in dB. A note that only one of them has is 20 dB down in the other.
- Pitch drop, Slide and Square do nothing here.

---

## 6. What happens when a hit is played

**In plain words.** A step's volume is how hard the drum is hit. The plugin takes the recipe, changes its numbers for that strength and that place in the song, and builds the sound on the spot. It keeps the knob settings it was struck with, so turning a knob only changes the next hits.

Loudness is kept apart from tone. The plugin knows how loud each drum comes out at every strength and evens that out, then applies its own simple curve (the Vol range knob, 21 dB to start with).

**Exact details.** `Source/DrumEngine.h` is the live version of the lab scripts, and the lab is the reference. **Any change to `engine.py`, `behave.py`, `wires.py`, `tick.py` or `hats_open.py` that affects playing must be made in `DrumEngine.h` too.** The knobs are listed in `Source/DrumKnobs.h`; never rename or renumber their parameters, or old projects break.

| Check (`Tests/`) | What it proves |
|---|---|
| `build_drum_test.sh` | builds the plugin's engine as a small program; many lab checks need it |
| `run_hat_test.sh`, `run_closed_hat_test.sh`, `run_tom_test.sh`, `run_make_test.sh` | making a drum from a sample through the plugin, playing it, its knobs, the project |
| `run_level_test.sh` | loudness |
| `run_same_sound.sh make` / `check` | random projects sound exactly the same before and after a change |
| `run_engine_test.sh`, `run_note_test.sh` | hits land on the exact sample |
| `research/recipe/hats_check.py` | the plugin plays an open hat as the lab does |
| `research/recipe/made_check.py` | a finished drum against the sample it was made from |

---

## 7. How close it gets

**In plain words.** At the strength of the sample, usually within 1 to 2 dB, which is about as close as two real hits are to each other. Softer hits are the hard part. There we are often better than just turning the recording down, but not always, and rarely as close as another real hit.

**Exact details.** Average miss in dB by pitch range and moment, against real hits the drum never heard. *Measured*; lower is better.

| Drum | Other strengths, ours | Recording only turned down |
|---|---|---|
| SM Drums kick | 2.7 | 3.7 |
| Groove Bias kick | 3.7 | 4.1 |
| Rock kick | 3.0 | 3.0 |
| Six snares, at 40 % | 2.1 on average | not compared the same way |
| FL HQ Metal snare (all strengths) | 3.1 | 2.9 |
| Six toms (own kit left out) | 2.3 to 4.3 | 3.5 to 7.6 |
| SM tom | 4.1 | **3.0** |
| Closed hats, five | 2.6 to 3.4 | 2.1 to 3.3 |
| Splash, two hits learned | 4.0 | 5.6 |
| Ride, two hits learned | 2.6 | 2.9 |
| Crash, two hits learned | 2.7 | 3.2 |
| Dry open hat, two hits learned | 2.9 | 3.8 |

- Not all of these are blind tests. The three kicks, the SM tom and the FL snare had no part in any rule. The closed-hat rule and the typical snare were chosen on the same kits they are tested on, so those numbers flatter a little.
- The two-hit rows are for drums made the newest way (section 14).
- So for closed hats and for heavily processed kits, the gain isn't in this number. What you still get is hit-to-hit variation and the knobs.
- **This number does not hear everything.** The user found the hands-off snares "on average better than the previous benchmark" when the numbers said about even, and heard a whoosh in a hat whose fade was only 1.7 dB off. When ear and number disagree, look for what the number misses. So far the ear has been right every time.

---

## 8. Problems we heard, their causes and the fixes

**In plain words.** Look here first when something sounds wrong. The usual way to find a cause: play the tones alone and the noise alone, look at the spectrogram next to the real one, and compare soft hits as well as hard ones.

| Heard (or measured) | Cause | Fix |
|---|---|---|
| hats "sounding off", too much grit | clipping and crunch were put on top of grit the recipe had already learned | both start at zero |
| open hat: "phased or flanged swooshing" in the tail | loudness was read over a moment too short to mean anything, and the noise filled every gap exactly, switching on and off | steadier readings, and the noise's share changes slowly |
| the noise of an open hat trails on too long | the noise curve stayed at its last level; notes that rang wrong were counted as noise | it fades on as fast as the hat; noise only fills what the notes leave open |
| tracker hat with too much static, too bright above 6 kHz; the real one is more "closed in" | the fitter was given the sample with every value held, which mirrors the sound upwards. Up to 13 dB too much | learn it smooth; Crunch puts the steps back if wanted |
| soft cymbals keep hissing instead of going bell-like | one hard hit doesn't contain that | learn a soft hit as well |
| snare "grainy or distorted" | the ring was partly made of noise | tones between 100 and 1200 Hz made cheaper to add |
| grain only on the loudest snare hits | the wires' rattle never settled | it stops after about 87 ms, later on hard hits |
| one hit "sounds like a different drum" | random numbers without a limit, and neighbouring overtones chained together | the limit, and groups only within 4.5 % |
| no real crack in the attack | noise can't start fast enough | the click as its own part |
| snare overtones too loud on soft hits | on real snares the wires choke the ring | "choke", now the Overtones knob |
| a kick's pitch drop knob does next to nothing | the slide was faked by tones handing over to each other | a freely drawn pitch curve, and the fitter follows the slide |
| main note lost, or wobbling from hit to hit | the low end was made of noise | the low-end test and three more tries |
| tom's low end wrong | the search for the first tone was misled | measure the main note first |
| fizz that rings on after a crunchy drum | 8-bit rounding stays at one level | rounding follows the sound |
| tones that cancel each other, then stick out on soft hits | tones hiding behind each other at one strength | the softer-and-harder test inside the fit |
| too bright on soft hits, a tom | the change was spread evenly over the range | most of it right under a hard hit |
| too dull on soft hits, processed kits | such samples hardly lose their click | turn Dynamics down |

---

## 9. Tried and rejected

**In plain words.** Don't try these again without a new reason.

- **Fitting through the clipper**, to find the clean sound under it: the three tries disagreed far more, and one had a swell the sample doesn't have.
- **Learning a clipped drum again so the clipped result matches**: "very weird and warbly" on everything but the hardest hits.
- **Averaged closed-hat table**: foretold a fourth hat worse than the simple rule.
- **Closed hats made the open hat's way**: quick, but equal hits came out too alike.
- **Guessing a soft cymbal from the hard hit**: 48 combinations of rules, none better on average.
- **Hand-set numbers for each drum**: worth 0.1 dB on snares. The user wants general rules only, with tweaking at the end.
- **1500 notes instead of 1000** for a hat: no closer, except on the driest one.
- **Leaving out notes that fade fast**, against the whoosh: the ringing then lasts less well.
- **Keeping the recording and laying the behaviour over it**: works for anything, but it can't change pitch drop, ring or strike, and the user wants sounds made from scratch.
- **Kits with evened-out loudness as proof**: they misled us with kicks and snares.

---

## 10. What carries over to other sounds

**In plain words.** Nothing in the fitter knows what a drum is, so any sound that starts with a strike and dies away can go in. It has been tried on synth kicks and an explosion. What is drum-only is the *behaviour*.

| Any struck or plucked sound | Drums | Only one kind of drum |
|---|---|---|
| the fitter, three starts, the softer-and-harder test | the soft-to-hard tables | wires, click, choke, crack (snares) |
| the note finder for sounds with hundreds of notes | overtones vary freely, main note stays | main note first (toms) |
| a second, softer recording, blended in dB | the limit against freak hits, as a start | the closed-hat rule |
| learning the sample exactly as it will be played back | pitch drop shrinks on soft hits | |
| variation tied to the place in the song | | |
| a clean fit first, grit afterwards | | |

**For instruments with a held note** (the cello and what comes after it), see the instrument manual in GuitarPIG. The fitter here doesn't suit them, but these lessons do:

- Read loudness over a stretch long enough to mean something. A short look at a high, noisy range is mostly chance.
- Let the balance between tone and noise change slowly. Filling every gap exactly makes a whoosh.
- One recording can't show how the sound changes. One hard and one soft recording, blended in dB, come close to what lies between.
- Give the rule an amount per source, and pull it towards "no change" where the sources disagree.

---

## 11. Checklist for a new drum, and for a new kind of drum

**LISTEN** = stop until the user has heard it.

**A new drum**

- [ ] Whose sound is it? Private ones stay out of the repo and off shared pages
- [ ] One hard, clean, typical hit. For a cymbal or open hat a soft one as well
- [ ] Made with the plugin or `make.py`, nothing set by hand
- [ ] The note at the end read ("cut off", "low end is not quite right")
- [ ] `made_check.py`: mostly within 2 dB of its own sample
- [ ] Spectrogram next to the real one, up to 20 kHz
- [ ] **LISTEN**: the loudest hit first, next to the sample, then downwards
- [ ] **LISTEN**: eight equal hits in a row, then a beat
- [ ] Only now tweak knobs, and write down what was set by hand
- [ ] An old version of the drum? Back it up before replacing it, and ask first

**A new kind of drum, or a changed rule**

- [ ] Measured on several real drums with natural levels, soft to hard
- [ ] Is it a general rule? Nothing for one single drum
- [ ] Tested on drums that were left out of the learning, against "recording only turned down"
- [ ] The benchmark snares untouched, and older drums sound the same (`run_same_sound.sh`)
- [ ] **LISTEN**: the lab version on a page
- [ ] Put into `DrumEngine.h`, plugin against lab checked
- [ ] Built and installed; the user reloads the plugin in REAPER
- [ ] **LISTEN**: in REAPER
- [ ] Commit, merge and push only when the user says so
- [ ] This manual, `FEATURES.md` and the notes updated, PDF remade

---

## 12. Listening pages: the rules

- Dark pages, always. They go in `research/listen/`, which git ignores.
- The loudest hit first, then downwards.
- The real one next to ours, equally loud. Its turned-down version is labelled "Recording, volume only" or "Sample, volume only".
- Say which parts were automatic and which were set by hand.
- Play them with the plugin's own engine, not the lab's, once a drum is finished.
- Mute a page before clicking through it with a script, and unmute it afterwards. It plays on the user's speakers.
- `research/recipe/shell.py` holds what the pages share.

---

## 13. Rules we stay inside

- **From scratch, always.** No recording inside a drum.
- **No PIG-style filterbank** in BlastTracker, because of the active patent.
- **One recipe per sound**, with velocity worked out by rules. No stored versions for each velocity, no stored leftover. The two-hit cymbals come closer to a Roland patent than the rest: fine for private use, but a patent attorney should look before anything is sold. This is not legal advice.
- **Private sounds** never go into the repo or the plugin. The local branches `recipe-engine-with-audio` and `drum-measuring` are never pushed, because their history holds such sounds.
- **Locked, never write there**: `research/out/recipe/benchmark-snares-2026-12-24/` and `research/out/recipe/hands-off-snares-2026-12-24/`.

---

## 14. Gaps, and the log

**Not known yet, or not done**

- The two Znares, the jmind kick and the demon kick were still learned from the rough version of their samples. Learning them again smooth would probably clean them up. *Guess.*
- The three cymbals in the drum folder were made before the steadier noise. New ones measure closer.
- Unruly's open hat changes late, only on really soft hits. A straight blend gets there too early.
- HQ Metal's softest hits are much hissier than ours.
- Snares longer than 0.8 s and made from the whole sound: not judged by ear yet.
- A soft hit as well, for drums other than open hats and cymbals: not tried.
- The first 5 ms of open hats are 5 to 15 dB too quiet under 200 Hz (the stick's thump).
- No knob yet for how open a hat is, or how bell-like a soft hit is.
- Making drums needs this Mac's lab folder and Python. A released version would need the fitter built in.

**More detail**: `notes/FEATURES.md` (what is planned and where it stands), `notes/DESIGN.md` (how the plugin is built), and one note per topic in `research/research_notes/Learned drum dynamics/`: `first_recipes`, `snares`, `toms`, `hats`, `placing_a_sample`, `own_data_and_licensing`, `products_and_patents`.

**Log**

| Date | Change |
|---|---|
| 2026-12-27 | First version, written from the finished kicks, snares, toms, hats and cymbals, and checked against the code |
