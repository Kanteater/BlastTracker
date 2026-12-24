# BlastTracker: planned features

As of 24 December 2026.

**The idea in one line:** a drum machine and tracker where any sound, real, strange or impossible, reacts to
velocity like a real drum. Harder hits don't just get louder, they change tone, and no two hits are quite the same.

| Mark | Meaning |
|---|---|
| **In the plugin** | You can use it in REAPER today |
| **Works in the lab** | It runs in the test engine and you've heard it on a listening page. Not in the plugin yet |
| **Built, not heard** | It runs in the test engine and passed a quick measurement, but you haven't judged it by ear yet |
| **Agreed** | We decided on it, but nothing is built |
| **Idea** | Came up along the way, not decided |

---

## 1. The sound engine

Every sound is a **recipe**: tones, noise and a strike, plus instructions for how they change over time. Your sample is
only what the recipe is matched to. It isn't played back.

### Getting a sound in

| Feature | What it does | Status |
|---|---|---|
| Drop in one sample | One hit is enough. The computer builds a recipe that matches it, in about half a minute to two and a half minutes for a kick, three to five for a snare | Works in the lab |
| "What kind of drum is this?" | You pick the behavior it borrows: muffled kick, open kick, and two kinds of snare so far (the crack fades on soft hits, or it stays) | Works in the lab (snares: Built, not heard) |
| "How hard was this hit?" | Where your sample sits in the velocity range, usually about 80%. The engine works out softer *and* harder hits from there | Works in the lab |
| Reads old samples | Spots flat, clipped tops by itself. The old sample rate is read too, if the raw tracker sample is there | Works in the lab |
| More drum types | More kinds of snare first, then toms, hats and cymbals | Agreed for snares, Idea for the rest |
| Save and load recipes | Keep your sounds, share them between lanes and projects | Idea |

### Main knobs, one set per lane

| Knob | What it does | Tried so far | Status |
|---|---|---|---|
| **Tune** | Pitch of the tones only; the noise stays put | | Built, not heard |
| **Pitch like a sampler** | Lower also means longer, as when a tracker plays a sample lower. Every time in the sound has to stretch along, the gate on the snare wires too | | Idea |
| **Size** | Makes the whole drum bigger or smaller, noise included | 9 semitones each way | Works in the lab |
| **Ring** | How long it rings after the hit. The attack stays the same | about 1/3 to 2.5 times | Works in the lab |
| **Pitch drop** | How far the pitch falls after the hit, from none to an 808-style dive | none to 5 times | Works in the lab |
| **Beater** | Soft felt to hard plastic | 4 times softer to 3 times harder | Works in the lab |
| **Noise** | Level of the hiss, slap and rattle against the tones | none to 12 dB up | Works in the lab |
| **Dynamics** | How much the tone changes between soft and hard hits. At zero, soft hits are only quieter | only the normal amount | Built, not heard |
| **Variation** | How different one hit is from the next. At zero, only the noise still changes a little | only the normal amount | Built, not heard |
| **Clipping** | How hard you hit a fixed ceiling. Loud hits break up, soft ones stay clean, like digging in on an amp | 0 to 20 dB | Works in the lab |
| **Crunch** | Old-sampler grit: lower sample rate and fewer bits. Same amount on every hit | 1 to 4 times coarser | Works in the lab |

### Switches and extras, behind a "More" button

| Feature | What it does | Status |
|---|---|---|
| **Pitch drop follows velocity** | On: soft hits drop less, like a real drum. Off: the same drop every time, like a drum machine | Works in the lab |
| **Square waves** | Turns the strongest tones into square waves, for chip and synth drums | Works in the lab |
| **Several strikes** | Quick strikes in a row: flams, claps, drags | Works in the lab |
| **Tone level** | Turns the tones up or down on their own | Built, not heard |
| **Swap parts** | The tones of one sound with the noise of another, like a kick with explosion noise | Works in the lab |
| **Snare wires** | Their own part of the engine: they start about 10 ms after the stick and can rattle at half the drum's pitch, longer on harder hits. Knobs for level, decay, gate (hold, then drop), the gate's release, and rattle; with the wires off, the drum rings longer | Works in the lab |
| **Overtones follow velocity** | How much more than the rest of the drum the ringing goes away on soft hits. Every drum differs, so it's set per sound | Works in the lab |
| **Loud hits crack** | How much the hardest hits get more stick crack instead of more wire hiss. Set per sound | Works in the lab on one snare, others not heard |
| **Click** | The sharp first millisecond of the stick, as its own part instead of hiss. Could be a knob for how loud it is | Works in the lab |
| **Overtone slide** | How far the ringing overtones drop in pitch as they fade, more on harder hits. Off unless the real drum does it | Works in the lab |
| **EQ** | A simple tone control at the end of the chain | Agreed |
| **Take the old clipping out** | For samples that were already clipped, like demon and jmind. Some of that buzz is stuck in the recipe now | Idea |
| **Gritty 8-bit tail** | Brings back the fizz that hangs on after the sound, as on a real old sampler | Idea |
| **Clipper shape** | Soft clipping as well as hard | Idea |
| **Strike material** | Wood, metal, brush, hand and so on | Idea |
| **Tone shape** | More wave shapes, or metallic FM-style tones | Idea |
| **Stereo** | Width for noise, hats and cymbals. Everything is mono so far | Idea |

### Always there, no knob needed

- **Every hit is made fresh.** Fast rolls and blast beats shouldn't sound like a machine gun. *Works in the lab*
- **Loudness is separate from tone.** Velocity has its own simple volume curve, so you can have big tone changes with even
  loudness, or the other way around. *Agreed*
- **Your sound stays clean underneath.** Clipping and crunch come after the recipe, so you can always turn them off.
  *Works in the lab*
- **Every overtone varies on its own**, while the main note stays steady, as on real snares. *Built, not heard*
- **The same performance every time you hit play.** Each hit's variation comes from its place in the song: lane, pattern,
  row and which time around it is. Editing one hit doesn't change the others. *Agreed*

---

## 2. The drum machine

### In the plugin today

- **Two views of one pattern:** a step sequencer and an Impulse Tracker-style view with Schism keys
- 8 lanes with volume, pan and velocity sensitivity
- Built-in kit, load a sample per lane or drop one in, load a whole kit folder by name
- Up to 200 patterns, an order list and song mode
- Any grid (16ths, 32nds, triplets), and changing it keeps your timing
- Volume per step, note delay, retrigger, note cut and note off
- Follows REAPER's tempo and position, or runs on its own. F5 to F8 for play and stop
- MIDI in, with the usual drum notes. The closed hat cuts off the open hat
- VST3, AU and a standalone app

### Still to come

| Feature | What it does | Status |
|---|---|---|
| **Engine lanes** | Each lane plays either a plain sample, as now, or a recipe with all its knobs | Agreed |
| **More than 8 lanes** | Patterns already have room for 16, but there's no button to add lanes | Idea |
| **What a step's volume does** | How hard the drum is hit by default, so tone and loudness move together. Options for plain volume | Agreed |
| **Take number** | A new performance of the same part, like recording another take | Idea |
| **Fresh every time** | A switch for jamming: new variation on every play | Idea |
| **Automation** | Move any engine knob from REAPER | Idea |
| **Knob changes per step** | A different pitch drop or clipping on one hit, through a tracker effect | Idea |
| **Multi-out** | Each lane to its own REAPER track | Agreed |
| **MIDI out** | Drive other plugins with BlastTracker's patterns | Agreed |
| **Switch patterns by MIDI note** | Change patterns live or from a REAPER track | Agreed |
| **Swing and humanize** | Loosens the timing and strength of hits | Agreed |
| **Count-in** | For practicing and recording | Agreed |
| **Import .it and MIDI files** | Bring in patterns from old songs or MIDI grooves. Export to .it as well | Agreed |
| **Starter grooves** | Rock beats from real drummers, plus metal and EDM patterns we make ourselves | Idea |

---

## 3. BlastTracker II

A **separate plugin**: a full .it-compatible tracker inside REAPER, with any instrument on any channel. It plays through
libopenmpt and reuses this plugin's pattern editor. The drum machine stays simple. *Agreed, for later*

---

## 4. What has to happen first

1. **Snares.** They're much more noise than tone, and the rattle of the wires may need something new in the engine. It's
   better to find that out before moving the engine.
2. **Move the engine into the plugin.** It's a set of offline test scripts right now, so it has to be rewritten to play
   live. I expect it to be light enough, but that hasn't been measured. This is the biggest job on the list.
3. **Decide where recipes get made.** The part that matches your sample is separate from the part that plays it. It could
   be a small helper app at first, and move inside the plugin later.
4. **Knobs and lane pages**, then the rest of the drum machine list.
5. **Toms, hats and cymbals.** Cymbals will probably be the hardest: long, dense and noisy.

A trained network that guesses recipes is only worth adding if it beats the simple rules we have now.

---

## 5. Decided (24 December 2026)

- **A step's volume means how hard the drum is hit**, so tone and loudness move together. That's the default, with
  options to change it, such as plain volume per lane.
- **The ten main knobs above are the set for now.**
- **BlastTracker is for your own use for the time being.** Licenses for the sounds get sorted out if you ever release it.

Still open: the default kit. Free for anything (CC0): Frankensnare, Big Rusty and Unruly. Free with a credit (CC BY):
Naked Drums and Dynamic Percussion.

---

## 6. Staying out of trouble

- No PIG-style filterbank in BlastTracker, because of the active patent
- One recipe per sound, with velocity worked out by rules. No stored versions for each velocity
- Private sounds stay on your computer, never in the project's files
- Before any release: only sounds we have the right to share, and a patent attorney before any sale
