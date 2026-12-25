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
only what the recipe is matched to. It isn't played back. Playing it and making it from a
sample both happen in the plugin.

### Getting a sound in

| Feature | What it does | Status |
|---|---|---|
| Drop in one sample | One hit is enough. Drop it on a lane, press "Make a drum", and the computer builds a recipe that matches it in the background: about a minute for a short sound, up to five or so for a real snare or a long boom, more when the computer is busy | In the plugin |
| "What kind of drum is this?" | You pick the behavior it borrows: kick (muffled), open kick, and two kinds of snare (the crack fades on soft hits, or it stays) | In the plugin |
| "How hard was this hit?" | Where your sample sits in the velocity range, usually about 80%. The engine works out softer *and* harder hits from there | In the plugin |
| Reads old samples | Spots flat, clipped tops by itself and sets the Clipping knob. The old sample rate is read too, but only in the lab, from the tracker file itself | In the plugin, except the old sample rate |
| **Drum or sample** | Switch a lane between the finished drum and the sample it came from, to compare them | In the plugin |
| **Long snares** | *Known limit, to come back to.* A snare is learned from its first 0.8 seconds only, so a long sound made as a snare (the explosion, say) loses its tail. Kicks don't have this: if they're still loud after 0.8 seconds (less than 30 dB down), they're learned from the whole sound, up to 5 seconds. Snares were kept short because the fitter lost a real snare's main note when it got 1.5 seconds. Likely fix: give snares the same check as kicks (`make()` in `research/recipe/make.py`), then test it on the explosion and on a snare with a long ring | Idea |
| **Straight from a tracker file** | Drop an .it file on a lane and pick one of its samples | Idea |
| More drum types | More kinds of snare first, then toms, hats and cymbals | Agreed for snares, Idea for the rest |
| Save and load recipes | Drum files (`.blastdrum`) in `~/dev/BlastTracker Drums`: pick one per lane, drop one in, or save your own version with its knobs. A project keeps its own copy | In the plugin |

### Main knobs, one set per lane

| Knob | What it does | Tried so far | Status |
|---|---|---|---|
| **Tune** | Pitch of the tones only; the noise stays put | | In the plugin |
| **Pitch like a sampler** (a switch, on) | For notes: lower also means longer, as when a tracker plays a sample lower. Everything stretches along, the gate on the snare wires too. Off: only the pitch moves | | In the plugin |
| **Size** | Makes the whole drum bigger or smaller, noise included | 9 semitones each way | In the plugin |
| **Ring** | How long it rings after the hit. The attack stays the same | about 1/3 to 2.5 times | In the plugin |
| **Pitch drop** | How far the pitch falls after the hit, from none to an 808-style dive | none to 5 times | In the plugin |
| **Beater** | Soft felt to hard plastic | 4 times softer to 3 times harder | In the plugin |
| **Noise** | Level of the hiss, slap and rattle against the tones | none to 12 dB up | In the plugin |
| **Dynamics** | How much the tone changes between soft and hard hits. At zero, soft hits are only quieter | only the normal amount | In the plugin |
| **Variation** | How different one hit is from the next. At zero, only the noise still changes a little | only the normal amount | In the plugin |
| **Clipping** | How hard you hit a fixed ceiling. Loud hits break up, soft ones stay clean, like digging in on an amp | 0 to 20 dB | In the plugin |
| **Crunch** | Old-sampler grit: lower sample rate and fewer bits. Same amount on every hit | 1 to 4 times coarser | In the plugin |

### Switches and extras, behind a "More" button

| Feature | What it does | Status |
|---|---|---|
| **Pitch drop follows velocity** | On: soft hits drop less, like a real drum. Off: the same drop every time, like a drum machine | In the plugin |
| **Square waves** | Turns the strongest tones into square waves, for chip and synth drums | In the plugin |
| **Several strikes** | Quick strikes in a row: flams, claps, drags | In the plugin |
| **Tone level** | Turns the tones up or down on their own | In the plugin |
| **Swap parts** | The tones of one sound with the noise of another, like a kick with explosion noise | Works in the lab |
| **Snare wires** | Their own part of the engine: they start about 10 ms after the stick and can rattle at half the drum's pitch, longer on harder hits. Knobs for level, decay, gate (hold, then drop), the gate's release, and rattle; with the wires off, the drum rings longer | In the plugin |
| **Overtones follow velocity** | How much more than the rest of the drum the ringing goes away on soft hits. Every drum differs, so it's set per sound | In the plugin |
| **Loud hits crack** | How much the hardest hits get more stick crack instead of more wire hiss. Set per sound | In the plugin |
| **Click** | The sharp first millisecond of the stick, as its own part instead of hiss. Could be a knob for how loud it is | In the plugin |
| **Overtone slide** | How far the ringing overtones drop in pitch as they fade, more on harder hits. Off unless the real drum does it | In the plugin |
| **Vol range** | How much louder the hardest hit is than the softest, 21 dB to start with | In the plugin |
| **Hits ring over each other** (a switch, off) | Off: a new hit stops the last one, as on a tracker channel | In the plugin |
| **EQ** | A simple tone control at the end of the chain | Agreed |
| **Take the old clipping out** | For samples that were already clipped, like demon and jmind. Some of that buzz is stuck in the recipe now | Idea |
| **Gritty 8-bit tail** | Brings back the fizz that hangs on after the sound, as on a real old sampler | Idea |
| **Clipper shape** | Soft clipping as well as hard | Idea |
| **Strike material** | Wood, metal, brush, hand and so on | Idea |
| **Tone shape** | More wave shapes, or metallic FM-style tones | Idea |
| **Stereo** | Width for noise, hats and cymbals. Everything is mono so far | Idea |

### Always there, no knob needed

- **Every hit is made fresh.** Fast rolls and blast beats shouldn't sound like a machine gun. *In the plugin*
- **Loudness is separate from tone.** Velocity has its own simple volume curve, so you can have big tone changes with even
  loudness, or the other way around. *In the plugin*
- **Your sound stays clean underneath.** Clipping and crunch come after the recipe, so you can always turn them off.
  *In the plugin*
- **Every overtone varies on its own**, while the main note stays steady, as on real snares. *In the plugin*
- **The same performance every time you hit play.** Each hit's variation comes from its place in the song: lane, pattern,
  row and which time around it is. Editing one hit doesn't change the others. *In the plugin*

---

## 2. The drum machine

### In the plugin today

- **Two views of one pattern:** a step sequencer and an Impulse Tracker-style view with Schism keys
- 8 lanes with volume, pan and velocity sensitivity. Each plays a sample or a drum from the engine
- A knob panel for the selected lane's drum, with buttons to hear a soft, medium and hard hit
- Every drum knob can be automated from REAPER. A hit keeps the settings it was struck with
- A step's volume is how hard the drum is hit. A switch per lane makes it plain volume instead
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
| **Piano roll** | A third view of the same pattern, with notes off the grid. The plan is below | Agreed |
| **Undo and redo** | There's none today, in any view. Needed before the piano roll: fine-tuning is lots of small tries | Idea |
| **Copy and paste** | None today either. Copied notes would keep their exact timing | Idea |
| **More than 8 lanes** | Patterns already have room for 16, but there's no button to add lanes | Idea |
| **Take number** | A new performance of the same part, like recording another take | Idea |
| **Fresh every time** | A switch for jamming: new variation on every play | Idea |
| **Knob changes per step** | A different pitch drop or clipping on one hit, through a tracker effect | Idea |
| **Multi-out** | Each lane to its own REAPER track | Agreed |
| **MIDI out** | Drive other plugins with BlastTracker's patterns | Agreed |
| **Switch patterns by MIDI note** | Change patterns live or from a REAPER track | Agreed |
| **Swing and humanize** | Loosens the timing and strength of hits | Agreed |
| **Count-in** | For practicing and recording | Agreed |
| **Import .it and MIDI files** | Bring in patterns from old songs or MIDI grooves. Export to .it as well | Agreed |
| **Starter grooves** | Rock beats from real drummers, plus metal and EDM patterns we make ourselves | Idea |

### The piano roll

Useful here, and groundwork for BlastTracker II. Nothing is built yet.

**Decided**

- **Two layouts, with a switch.** *Drums*: one row per lane. *Pitch*: a keyboard on the left, for one lane at a time.
- **A note rings out unless you give it an end.** The two look different at any zoom:
  - Ring-out: one short block with a round right end and three dots inside. The dots go when there's no room for them.
    No tail to show how long the drum really rings.
  - Set length: a bar with a square end and a dark line at its right edge.
- **Notes can sit off the grid.** The tracker and step views show how far off, in percent of a step.
- **Two notes in one tracker cell: the cell gets a mark** ("2 notes"). To try out first. Both always play.
- **How it will be used:** quick mockups in the tracker, then fine-tuning in the piano roll.

**Suggested, not decided**

- Count the percentage from the nearest line, early or late: a snare just ahead of the beat reads `-6` on its own row, not
  `94` on the row before. The tracker gets a small extra column for it, and a step's block sits slightly left or right.
- Keep the exact time underneath and round only what's shown, so nothing drifts between views.
- A marked cell shows its first note. Double-clicking the mark opens the piano roll at that spot. A finer grid shows both.
- Going back to the tracker must not undo the fine-tuning: it only changes the note it shows, and typing over a note keeps
  its timing and volume (it already keeps volume and delay today). Clearing a marked cell removes the first note only, and
  the second one then shows.
- One note at a time per lane. In BlastTracker II, a chord spreads over free channels.
- Drag a ring-out note's right edge to give it an end, double-click to let it ring again. It can't go past the lane's next
  hit. In the tracker, the end is a note off (`===`).
- Drums layout: a small `+3` or `-5` on notes that aren't at the drum's normal pitch, and double-clicking a lane's name opens
  it in Pitch. In Pitch, the other lanes show faintly behind. In both, a strip along the bottom sets how hard each note is hit.

**What it takes**

- A pattern is a grid of cells today (`Source/Pattern.h`), and a delay can only be whole ticks, 6 per row. It has to become a
  list of notes with exact times that all three views draw from. Old projects must still open and sound the same.
- `.it` files only know ticks, so saving as `.it` has to round the off-grid notes. The exact times stay in the REAPER project.

---

## 3. BlastTracker II

A **separate plugin**: a full .it-compatible tracker inside REAPER, with any instrument on any channel. It plays through
libopenmpt and reuses this plugin's pattern editor. The drum machine stays simple. *Agreed, for later*

---

## 4. What comes next

1. ~~Snares~~, ~~the engine in the plugin~~, ~~knobs and lane pages~~: done on 24 December 2026. The live engine was checked
   against the lab: the same waves, noise and variation. Eight drums on every 16th at 120 BPM, all ringing over each other, take
   about 4 % of one processor core.
2. ~~Make recipes from inside the plugin~~: done the same day. It runs the lab's fitter in the background, so it needs this
   computer's lab folder and Python. That's fine for now, but a released version would need the fitter built in.
3. **The rest of the drum machine list.**
4. **Toms, hats and cymbals.** Cymbals will probably be the hardest: long, dense and noisy.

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
