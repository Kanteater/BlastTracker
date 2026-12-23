# Kick measurements (step 1, first half), 2026-12-22

Code: `research/drumlab/` (core.py = measuring, fake.py + test_fake.py = fake drums with known answers, kicks.py, kick_tones.py,
bend_check.py, kick_compare.py, kick_page.py). Page with charts and clips: `research/listen/Kick measurements.html` (not in git).

Data: 5 physical kicks, 9 recordings, 597 hits after dropping clipped ones. Anechoic (normal, damped), Big Rusty 24" (dampened and undampened), Unruly 20" (its "in" = probably beater side, "out" = front head),
Naked Drums (inside, sub), SM Drums. Loudness is natural only for anechoic, Big Rusty and Unruly; for Naked and SM only the soft-to-hard order is used.

## What all five share (hardest compared with softest usable hit)
| | Anechoic | Big Rusty | Unruly | Naked | SM |
|---|---|---|---|---|---|
| Click 1-6 kHz, relative to the thump | +18 dB | +19 | +9 | +19 | +26 |
| Thump speed (middle frequency of the first 30 ms) | +80% | +30% | +25% | +43% | +29% |
| Ring 40-200 ms, relative to the whole hit | -2.9 dB | -7.6 | -1.3 | -2.8 | -10.1 |

- Direction is the same in every recording. Also up everywhere: 400-1000 Hz knock, 6-14 kHz top, overall brightness (+0.3 to +0.8 octaves).
- With natural loudness, the click gains an extra 0.5 to 1.5 dB for every 1 dB the hit gets louder.
- **Shape: a straight line from soft to hard, with one amount per drum, explains 80-100% of nearly every change**, about as well as the
  average of the other four drums does (exception: Unruly's ring, which barely changes). So simple rules are enough here.
- Without a per-drum amount, the other drums predict 62-100% of the change for four of the kicks, but fail for Unruly, whose changes are much smaller.

## Pitch bend: real on the anechoic kick, and it follows the ring's loudness
- Its lowest tone rests at 40.8 Hz. 50-70 ms after the hardest hits it is at about 52 Hz (about 4 semitones up), falling back as it fades.
- All strengths lie on ONE curve of pitch against current ring level: (f/40.7)^2 = 1 + c * power^0.76, typical miss 19 cents.
  The same curve predicts the damped takes to 22 cents (124 if you assume no bend).
- This is what a stretching head should do, and gives a cheap engine rule: pitch follows the ring's current level, not the velocity.
- It is much larger than the published sizes the research found (up to about 165 cents). One drum only.
- SM Drums: at most a small early bend (32.4 -> about 35 Hz at 50-70 ms), gone by 95 ms. The 2026-12-21 correction stands for that kick.
- Big Rusty undampened (30.9 Hz): only about 20-40 cents up at 180-250 ms on the hardest hits (anechoic: about 110). Before 95 ms other tones blur
  the reading, so an early bend is not ruled out. So the bend AMOUNT differs per drum.
- Big Rusty dampened, Unruly, Naked: the ring dies too fast to tell. Not evidence of no bend.

## Repeats (anechoic, human player, loudness trend removed)
- Click +-0.65 dB, knock +-0.75, top +-0.85, ring +-0.4, thump speed and brightness about +-2%. Level within one marked strength +-1 to 1.7 dB.
- Moving together: thump speed with brightness (+0.92), click with top (+0.51), click against ring (-0.41). So not independent random wobble.
- The kits' own repeats are sorted by the makers and look tighter; do not use them for natural spread.

## Tool limits
- Bends under about 40 cents are reported as none. Fades are only given for tones that carry a real share of the sound.
- The fitted-tones model still leaves out about 10-25% of the anechoic hard hits, so its fades and tone levels are NOT used above. The engine needs
  the level-driven bend before that fit can be trusted.
- "Thump speed" also rises a little with pitch bend, so part of the anechoic +80% is bend.
- Retired: thump width and rise time from the first peak (it jumped between two bumps on Big Rusty).
- Five kicks can show a likely pattern, not a law.

## Unruly: what its guide says (checked 2026-12-22)
- A 20" marching band bass drum with small snare wires fitted under the front head. The "clean" takes used here had all wires off.
- "Close-miked from both sides", plus overheads. The photo shows an unported front head, so "in" is most likely the beater side, not inside.
- Nothing about damping or the beater. The guide says the kit was not hit hard enough for extreme metal.
- The user's ear: sounds damped inside, with a soft beater or a pad. That was judged on the FRONT HEAD mic, which has the weakest click of
  any recording (-32 dB at the hardest; the beater side has -23, in line with the other kicks).
- Beater side: the click is already fairly strong on soft hits (-33 dB; the other drums -37 to -54), so there is less room for it to grow.
- Played over a smaller range: 15 dB from softest to hardest, against 20 to 26 for anechoic, Big Rusty and SM. That is only part of the reason
  it changes less: its click also grows less for each dB of loudness (+0.7 beater side, +0.5 front, against +1.2 to +1.5).
- Ring (40-200 ms) is already low on soft hits: -8 to -9 dB, against -2 to -3 for the anechoic kick. Fits damping, does not prove it.
- CORRECTED: Big Rusty being lower still was used as a sign that Unruly is not unusual, but that Big Rusty recording is the DAMPENED one. Low end left
  0.2-0.4 s after the hit: Big Rusty undampened -19 to -25 dB, Unruly -26 to -33, Big Rusty dampened -36 to -41. Unruly sits between, so damping is likely.

## Label check of every kick recording (2026-12-22, `drumlab/audit.py`, `drumlab/rusty_open.py`)
Run the same check on the snares BEFORE measuring them.
| Set | What it really is | Source of that |
|---|---|---|
| anechoic, anechoic_damped | normal and dampened, one mic, position not documented | folder names; dampened takes do ring less |
| rusty24 | DAMPENED 24" kick, close kick mic (was not labelled as dampened before) | kit guide and mapping |
| rusty24_open | same drum undampened, 6 strengths x 4 (added in this check) | kit guide and mapping |
| unruly20 / unruly20_out | "in" / "out" mic, all wires off. Beater side for "in" is inferred from "close-miked from both sides" and the user's ear | kit guide |
| naked / naked_sub | "Kick In" / "Kick Sub". The files are named Bottom and TopOne on D2 like the snare's, but the kit maps them to the kick | kit mapping |
| sm | stereo file, 1968 Ludwig 14x22. Mics and mix not documented, so not a plain close mic | SM manual |
- Strength order: rises with loudness in every set except Naked's inside mic (makers changed levels), and with click in all sets. Matches the kits' velocity maps.
- No identical recordings hiding among the repeats.
- Dampening Big Rusty changes the ring a lot but hardly changes how the hit responds to strength (extra click per dB over the same loudness range:
  +1.3 dampened, +1.4 undampened). So damping can be its own control.
