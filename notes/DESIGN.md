# BlastTracker design

A JUCE drum-machine plugin (VST3 + AU, macOS) for practising, developing and
composing alongside GuitarPIG. Renamed from the placeholder "PIGTracker" on
2026-12-07. The name lives in `BlastTracker.jucer` (`name=`); the code uses
`JucePlugin_Name`. Kept on purpose so old REAPER projects still load: the plugin
codes `Ptrk`/`Manu`, the C++ class names, the repo folder, and the saved-state
root tag `PIGTrackerState`. Direction: apply real drums' dynamics to novel and
impossible sounds (see bot2's playbook). The full .it tracker will be
BlastTracker II (libopenmpt). All planned features, with where each one stands:
`notes/FEATURES.md`. How a drum is made from a sample, step by step:
`notes/DRUM_MANUAL.md` (with a PDF beside it; keep both up to date).

## Core idea: one pattern, three views

- There is one pattern model, shown three ways: a **step sequencer** (Phase 1), an
  **Impulse Tracker-style tracker view** (Phase 2) and a **piano roll** (Source/PianoRollView.h).
- **One step column = one tracker row.** So "rows per beat" directly sets the
  grid density: 4 = 16ths, 8 = 32nds, 3 or 6 = triplets.
- The model is **.it-compatible from day one** so patterns map 1:1 to .it
  patterns (import/export in Phase 3).

## Pattern model (Source/Pattern.h)

- Pattern: N rows (1–200, default 64), rows per beat (IT minor highlight,
  default 4), beats per bar (rows per bar = IT major highlight, default 16).
- One channel per lane (max 16 in the model; IT allows 64).
- Cell = note, instrument (sample), volume column (0–64), effect + parameter,
  stored the IT way (effect letters A=1 … Z=26).
- A "hit" is a cell with a note. Phase 1 writes note C-5 and instrument =
  lane number.
- Supported effects now: `SDx` note delay (x ticks), `Qxy` retrigger every y
  ticks with IT's volume-change table for x. 6 ticks per row ("speed") by
  default.
- **Notes off the grid:** `Cell::nudge` is how far a note is from its row, in rows
  (-0.06 = 6 % early). A note belongs to its nearest row; only the last row holds
  notes up to a whole row late. More notes in the same cell go to `Pattern::extras`
  (no effects); the cell itself always holds the one nearest to the row. Use
  `events()`, `put()` and `remove()` to work with exact times. An `.it` export has
  to round nudges to ticks.
- A note's end is a note off in the same lane. There is no separate length.
- **Undo** (Source/History.h): every edit goes through `changePattern()`, which edits a
  copy and swaps it in. Up to 500 steps; patterns that didn't change are shared.
  `beginGesture()`/`endGesture()` make one drag one step. Covers patterns, grid,
  length and order list, not the knobs (those are the host's).
- Song: list of patterns plus an **order list** (Phase 1 only plays the first
  order entry, looping).

## Timing

- Musical BPM is the master. Row length = 60 / (BPM × rowsPerBeat) seconds,
  tick = row / speed.
- IT's own tempo assumes 4 rows per beat at speed 6. For .it export use
  `IT tempo = BPM × rowsPerBeat × speed / 24`.
- Sync ON: position comes from the host PPQ every block (stateless, so loops
  and jumps just work), sample-accurate to the tick. Sync OFF: own BPM and
  play button, runs whenever the host processes audio.
- Changing rows per beat re-quantizes: each note keeps its exact time. One that
  falls on a tick between rows becomes row + `SDx` delay, any other a nudge. Repeated changes are computed from
  the pattern as it was before the first change, so 4 → 3 → 4 is lossless
  (until you edit a cell).

- Q on a row without a note continues retriggering the note above it, as
  long as every row in between also has Q (IT behaviour; the counter runs on
  from the note). Re-quantizing a retriggered note keeps its start
  as a nudge (the whole roll moves with it), scales the retrigger rate to
  stay the same in real time (to the nearest tick), and adds Q-only rows where it spills over.
- Note cut `^^^` (254) fades the lane out in 3 ms, note off `===` (255) in
  50 ms. The note's pitch plays the sample faster/slower (C-5 = own pitch).
  The instrument column is stored for .it but each lane always plays its own
  sample.
- Several patterns (up to 200). Both views edit the "edit pattern". Song mode
  (a parameter) plays the order list; otherwise the edit pattern loops. Order
  positions are worked out from the host position every block, so loops and
  jumps work in song mode too, and patterns may have different lengths and
  rows per beat.
- Test: `Tests/run_engine_test.sh` (after building "BlastTracker - Shared Code"
  Debug) drives the real processor with a fake host clock and an impulse
  sample and checks every hit lands on the exact sample frame.
- A block that joins up with the last one starts looking for notes exactly where that one
  stopped, so none is doubled or dropped. How a drum hit varies depends on its row and
  tick, not on its nudge: fine timing never changes its sound.
- More tests: `run_note_test.sh` (exact times, shared cells, undo, saving; tracker files as
  arguments), `run_roll_test.sh` (piano roll by mouse and keys), `run_it_test.sh` (the .it
  reader), and `run_same_sound.sh make|check <folder>`, which records random projects with one
  version and proves that another plays them sample for sample the same.

## Colours (Source/Colours.h), shared by both views

- Bar-start rows/columns: brown `#5a3f36`. Beat-start: dark grey `#34302c`.
  Other rows: black. (IT major/minor highlight.)
- Each lane has its own colour, which becomes its tracker channel colour in
  Phase 2.
- Step cells: fill height = volume; note delay = cell filled from the delay
  point with a small marker; retrigger = stripes at each retrigger tick.

## Sound

- Samples first: one sample per lane, per-lane volume, pan, velocity
  sensitivity for MIDI input (0 = always full, 1 = velocity²), choke groups
  (hats). Step/tracker hits use the volume column directly (linear, like IT).
- A synthesized built-in kit is the default, because no drum samples were
  found under `~/Music/Instrument Samples` (only the viola-da-gamba set).
  Lanes can load any WAV/AIFF/FLAC; "Load kit folder" maps files by name.
- MIDI in triggers lanes (GM drum notes by default: 36 kick, 38 snare,
  39 clap, 42 closed hat, 46 open hat, 45 low tom, 50 high tom, 49 crash).

## Drum engine

- `Source/DrumEngine.h`: plain C++, no JUCE. `Recipe` (a drum's numbers), `Knobs`, `Voice` (one hit), `Player` (32 voices).
  Everything about a hit is worked out when it is struck, so it keeps those settings. It renders in its own small chunks,
  so the host's block size changes nothing. No memory is requested while playing.
- `Source/DrumFile.h`: reads and writes `.blastdrum` (JSON, no audio). Folder: `~/dev/BlastTracker Drums` if it exists,
  else Music/BlastTracker Drums. `research/recipe/export.py <folder> [names]` writes them from the lab.
- `Source/DrumKnobs.h`: the one list of knobs. Parameters are `lane{n}_x_{id}`; never rename or renumber those.
- `Source/DrumPanel.h`: the panel at the bottom.
- `Source/DrumMaker.h`: makes a drum from a lane's sample. A background thread runs `research/recipe/make.py` (one job at a time,
  marked as `utility` work so REAPER's audio goes first) and reads its `status.json`; the audio thread never waits for it. Work folders: `research/out/recipe/made/`
  (git-ignored). Cancelling, removing the plugin or closing the host stops the fit. A finished drum goes to the drums folder
  and onto the lane, unless the lane has another sample by then.
- A lane keeps its sample under the drum: `Lane::playSample` switches between them.
- A lane with a drum plays the drum, else its sample. Loading a drum sets the lane's knobs to the drum's own; opening a
  project doesn't. The drum's text is saved in the project.
- What varies from hit to hit comes from the hit's place: time around, order position, pattern, tick and lane. MIDI notes
  use the song position to 1/48 beat. Hits made while stopped just count up.
- Tests: `Tests/run_engine_test.sh` (behaviour), `Tests/run_level_test.sh` (after a Release build: load, levels, old
  projects), `Tests/build_drum_test.sh` with `research/recipe/live_check.py` and `live_check2.py` (against the lab). `Tests/run_make_test.sh <kick.wav> <snare.wav>` makes two real drums through the plugin (a few minutes; set
  `BLASTTRACKER_DRUMS` to a test folder).

- **Open hats and cymbals** (`Recipe::notes`, file version 2): up to 1024 notes of pitch, fade, level and phase, sorted by
  band and played eight at a time (`NoteGroup`). All they share is one curve per band (`lift`) and `droop`. A note group ends
  when its last note is under -100 dB. Their chances come from a random series of their own, so every older drum's hits are bit
  for bit what they were (`run_same_sound.sh`). Found by `research/recipe/hats_open.py`, written by `hats_make.py`, compared
  with the engine by `hats_check.py` (notes: the same wave, 31 to 46 dB down; whole hits within 1 dB on average). 65 to 85 us to
  start, 1.3 to 2.2 % of a core while one rings. Test: `run_hat_test.sh`.
- **Closed hats** are ordinary recipes of tones and noise (`fit.py`), with `kind` "closed hat" and a behaviour of their own
  (`behave.py`). `DrumMaker::kinds()` lists the menu; `Snare`, `Tom`, `ClosedHat` and `OpenHat` are places in it. Test:
  `run_closed_hat_test.sh`, checked against real hats by `closed_page.py`.
- **Outputs:** bus 0 is Main, then `kLaneOutputs` (8) stereo ones, "Out 1" and so on (`outputBuses()`), all on from the start; the standalone
  app only has Main. `Lane::output` (0 = Main) is saved with the project; older projects are on Main. `processBlock` gives both players a
  `LaneOut` per lane. An output the host has switched off becomes Main, so no lane goes missing. Tests: `run_outputs_test.sh`, and
  `run_vst3_outputs.sh`, which opens the installed VST3 the way a DAW does.
- **Toms** are ordinary recipes too, `kind` "tom". Their file's `behaviour` says five more things, which any drum could use:
  `free` (dB by which every overtone goes its own way), `drop` (how the pitch drop follows the strength), `curve` (the tone
  changes fast right under a hard hit, `Recipe::felt()`), `tail` (how slowly tones may fade after the learned part) and `main`
  (the main note, which keeps its level). Files without them play as before, bit for bit. `make.py` learns 1.2 s of a tom,
  and the fit starts from the main note and its slide, measured from the wave (`main_note()` in `fit.py`).
  `BLASTTRACKER_AT_ONCE=2` in the environment keeps `make.py` to two fits side by side (normally three).
  Test: `run_tom_test.sh`, checked against real toms by `toms_check.py`; listening page `toms_page.py`.
- **Two hits** (`Recipe::soft`, `twoHits`, file version 3): the same notes with a second level and fade each, and second noise,
  lift and droop, from a soft hit. `softly()` gives how far a hit is from the hard one (0) to the soft one (1), straight in dB,
  times Dynamics; harder or softer than both only changes the volume. Worked out once at the start of a hit, so it costs
  nothing extra. Made by `hats_two.py`; `make.py` takes the soft sample and its strength as two more arguments. The soft
  sample (`softSamples`) belongs to the lane until it gets another sample and isn't saved with the project.
- **Drum folders** (`drumfile::folders/in/all/find`): plain folders, up to four deep. A drum is called what its
  file is called. A project holds the whole drum, so moving or renaming a file never breaks one; a moved file is
  found again by its name. Questions are drawn inside the plugin's window (`Question` in DrumPanel.h). JUCE's
  AlertWindow opens its own window and crashes where there is no screen, as in the tests. Test: `run_folder_test.sh`.

## Bus layout plan

- Now: no audio input, one stereo main output, MIDI in. MIDI out is already
  declared (produces nothing yet) so the plugin's identity won't change when
  Phase 3 adds it.
- Phase 3 multi-out: add extra stereo output buses, disabled by default, one
  per lane, with a per-lane output selector.

## Phases

1. Engine, sync, .it-shaped pattern model, step view, state save. (done)
2. Tracker view with the same colours; song order list editing. (done:
   Schism keys — piano keys Z/S/X… and Q/2/W…, octave `/` `*`, `1` cut,
   `` ` `` off, `.` clear, Ins/Del or Cmd+I/Cmd+Backspace insert/delete row,
   digits for instrument/volume, letter + hex for effects. Transport keys
   in both views: F5 play song, F6 play pattern, F7 play from the cursor
   row (step view: first bar on screen), F8 stop where you are (press again to go back to
   the top). Backslash stops, and goes on from the start of the row it stopped on (`resumeBeat`; F8 twice forgets it); with Shift it starts from the top, like the Play button. Only with Sync off: no view uses it, Return
   also presses the button that was clicked last, and the space bar is the DAW's.
   A plugin can't move the host's playhead, so F5-F7 switch Sync off and
   carry on at the host's tempo. In REAPER, turn on
   "Send all keyboard input to plug-in" in the FX window's menu.)
3. MIDI out, multi-out, pattern switching by MIDI note, swing/humanize,
   count-in, .it/MIDI import.

## Build notes

- `~/dev/JUCE/Projucer.app/Contents/MacOS/Projucer --resave BlastTracker.jucer`
  regenerates `Builds/` and `JuceLibraryCode/` (both git-ignored).
- Build from `Builds/MacOSX` with `-derivedDataPath "$PWD/DerivedData"`.
