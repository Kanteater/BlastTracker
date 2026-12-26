# Toms: what the recordings show, and a proposed setting (24 December 2026)

The measurements came first; since 25 December 2026 toms are in the engine and the plugin's menu. What was built, and how close it comes: last section.

**In short:** a tom behaves like a snare without wires. The main note stays, the stick click and high overtones go on softer hits, and most of that happens in the first 10 dB under the hardest hit. On softer hits the pitch drop shrinks about twice as fast as a kick's.

## What it rests on
| Kit | Drums | Strengths x takes | Range, softest to hardest | Note |
|---|---|---|---|---|
| Dynamic Percussion | 3 toms | 3 x about 10 | 27-37 dB | echo-free room, played by hand |
| Big Rusty | 14, 15, 18 inch, and a 22 inch bass drum | 7-8 x 4 | 15-17 dB | close mic, in a room |
| Unruly Drums | 13, 14, 22 inch snares, wires off | 6-7 x 4 | 20-26 dB | no real toms in this kit, only tom-like |
| Naked Drums | 5 toms | 3 x 10 | 0-4 dB, so **levelled** | used only for the order soft to hard and for equal hits |
| SM Drums (**private tests only**) | 4 toms | 25-30 x 4 | 22-23 dB | a cross-check, not in the setting |

Frankensnare has no toms. In the first three kits the levels rise steadily with the strength and look natural. The background noise can't confirm it: in Rusty and Unruly it is about the noise of 16-bit files whatever the layer.

## Soft to hard (`toms_measure.py`, `toms_summary.py`; extra dB beyond loudness, per 10 dB softer, first 10 ms)
| | Echo-free | Rusty 14/15/18 | Unruly | SM (private) |
|---|---|---|---|---|
| Under 300 Hz | -0.7 to -1.9 | -1.0 to -1.9 | -0.7 to +0.2 | |
| 0.7-1.7 kHz | -3.7 to -5.7 | -4.4 to -6.9 | -2.6 to -4.2 | |
| Stick click, 1.7-4.5 kHz | -3.6 to -5.7 | -5.0 to -10.8 | -2.5 to -4.6 | -3.7 to -6.3 |
| Over 4.5 kHz | -5.0 to -5.3 | -0.7 to -8.6 | -2.3 to -2.8 | |

- **Not a straight line.** In the top 12 dB the click falls 6-11 dB per 10 dB, below that mostly 0.4-4. Rusty 14 and 15 keep falling. SM shows the opposite, but it is a processed kit.
- **The main note keeps its place**: 0.4-0.7 dB per 10 dB on the echo-free toms and Unruly 13/14 after 60-100 ms. Outliers: Rusty 14 (+3.8) and Unruly 22 (-4.5).
- **Its fade:** harder hits fade faster in the first 250 ms on the echo-free toms (31, 38, 25 dB/s hard; 26, 18, 6 soft) and Rusty 14 (128; 34). Not on Rusty 15 and 18, where it is the other way round. After 250 ms strength hardly matters on most drums. No rule proposed.
- **Overtones** (1.4-5.8 times the main note) lose about 1-3 dB per 10 dB early on in most drums; later it depends on the drum.

## Pitch drop
| | Hardest hit, 30-60 ms | About 10 dB softer | Half gone after |
|---|---|---|---|
| Echo-free, 3 toms | 147, 254, 286 cents | 29-65 | 100-140 ms |
| Rusty 14, 15 | 69, 60 cents | 6-15 | 91, 34 ms |
| Unruly 13, 14 | 9, 29 cents | too small to read | |

Rusty 18 and Unruly 22 can't be read (two notes close together).

**The pitch follows how loud the ring is at that moment.** One curve per drum, stretch = c x 10^(p x dB), covers all strengths and moments of a drum. For the echo-free toms and Rusty 14/15 p is 0.115-0.150 and the typical miss 4-27 cents (55 on the low tom). With the engine's 0.04 the miss is 13-66 cents. Going by strength alone, p is 0.07-0.12.

**Kicks are fine as they are** (checked the same evening, `drop_check.py`). There are two ways to count, and they give different numbers. By how loud the drum *rings at that moment* a kick has about 0.064-0.076, the kick note's power^0.76. By how hard the *hit* was, which is what the engine uses, the echo-free kick has 0.04-0.05 (typical miss 13-21 cents with 0.04, 45 with 0.076). So the engine's 0.04 stays for kicks. For toms the number to compare with it is the 0.07-0.12 by strength alone. The Rusty kick's drop can't be read this way.

## Equal hits (dB of spread, the trend with strength taken out)
- Main note 0.1-0.9. Single overtones 0.5-6.8, mostly 2-5. Click 0.9-1.9. Over 4.5 kHz in the first 10 ms 0.9-3.2.
- Independent: neighbouring bands are alike by -0.07 to 0.30, overtones by -0.04 to 0.21.
- So like snares (main note 0-0.3, overtones 1-4, alike 0.08) and unlike the kick, whose bands partly move together. The snares' free overtones (2.5 dB) fit toms too.

## Which present behaviour is closest? (`toms_settings.py`)
Soft hits foretold from a hard one, average miss in dB, more than 6 dB softer, over the 10 drums of the first three kits:

| Volume only | Muffled kick | Open kick | Snare | Even snare | Tom, straight | Tom, bent |
|---|---|---|---|---|---|---|
| 5.4 | 5.4 | 7.5 | **4.6** | 5.5 | 4.0 | **3.6** |

The tom columns leave out the kit being foretold. On the private SM toms: snare 2.6-4.0, tom 2.1-3.3.

- **"snare" is the closest today.** It gets the click right but then lets go: after 10 ms it leaves nearly everything above 1.7 kHz where it is (on a snare that is the wires), while a tom stays 4-6 dB per 10 dB darker.
- "muffled kick" takes away about twice too much click. It is still best on Rusty 14, 15 and 22, the most kick-like drums.

## Proposed setting "tom"
Extra dB per 10 dB softer. `measure.py` stores the same thing as dB per dB with the sign turned: divide by -10.

| Hz | 0-10 ms | 10-30 | 30-60 | 60-110 | 110-200 | 200-350 |
|---|---|---|---|---|---|---|
| 30-90 | 0 | 0.1 | 0.1 | 0.3 | 2.0 | 1.3 |
| 90-130 | 0.1 | 0.1 | 0.1 | 0.5 | 2.3 | 1.8 |
| 130-200 | -1.6 | -2.4 | -1.7 | 0 | 0.3 | 0 |
| 200-300 | -2.5 | -1.7 | 0 | 0 | 0 | -0.2 |
| 300-450 | -1.9 | -2.8 | -1.2 | -0.1 | 0 | -0.1 |
| 450-700 | -2.7 | -3.3 | -3.0 | -2.1 | -1.8 | -2.0 |
| 700-1100 | -4.6 | -4.3 | -3.7 | -3.7 | -3.8 | -3.9 |
| 1100-1700 | -5.5 | -4.3 | -4.2 | -4.7 | -5.0 | -4.8 |
| 1700-2800 | -5.7 | -6.0 | -5.7 | -6.0 | -6.0 | -5.1 |
| 2800-4500 | -6.4 | -6.7 | -6.1 | -5.5 | -5.3 | -4.1 |
| 4500-8000 | -6.1 | -6.0 | -5.1 | -5.1 | -4.6 | -4.2 |
| 8000-16000 | -4.3 | -5.5 | -3.8 | -4.3 | -0.2 | 0.4 |

- **Bend the strength first.** For d dB under the hardest hit use d' = -20 (1 - e^(d/7)) / (1 - e^(-20/7)) in this table only, not for the volume. 10 dB softer then counts as 16, 20 as 20, 30 as 21. Anything from 5 to 9 in place of 7 does as well (miss 3.6-3.7); straight gives 4.0, with its own table in `toms_settings.py`'s printout. It assumes that the loaded sample is a hard hit.
- Pitch drop by the strength of the hit, as the engine does it: about 10^(.09 x dB) (five drums, .068-.119). The .12 is only for a drop that follows the ring's own level.
- Equal hits: free overtones 2.5-3 dB, main note 0.5, click 1.5, bands independent.
- Under about 1.6 times the main note the numbers come from the note itself, because the pitch drop carries it across the edges of the bands.

## Uncertain
- Only 6 true toms on 2 kits carry the setting (3 more drums are snares with the wires off). A left-out kit is still missed by 2.3-6.5 dB, so toms differ a lot.
- The echo-free kit has only 3 strengths, so its bend rests on two steps.
- After 110 ms above 4.5 kHz there is almost nothing left to measure.
- Not answered: where on the head the stick landed (nothing says so), and how much room sound shapes Rusty's fades.

## Built (25 December 2026)
The setting above is `tom` in `research/recipe/behave.py`, with these differences from the proposal:
- **The lowest rows follow the drum, not fixed pitches.** Everything up to 1.6 times the main note keeps its level (0, later 0.5 dB more per 10 dB softer). The main note = the lowest tone within 6 dB of the strongest by energy: Rusty 14's overtone at 174 Hz carries more than its main note at 100.
- **The curve starts at the sample** (80 % and up counts as a hard hit), not at 100 %. Starting at 100 % left soft hits about 2 dB too bright, because then the steep part lay above the sample.
- **Strong tones hold still.** With 2.5 dB for every overtone, equal hits differed by 1.0 dB in loudness on Rusty 14 (real: 0.3). Now a tone takes less of it the more of the drum it carries: 0.5 to 0.7 dB.
- **Learned from 1.2 s**, then every tone goes on at its own pace, at least 15 dB/s. (Kicks and snares: at least 120 dB/s, which cut a tom off early.) The level up to 1.6 s is then mostly within 1 to 9 dB of the real one's, while it is 30 to 70 dB down.

- **Toms start from their main note** (`main_note()` in `fit.py`, switched on by `RINGS`, which `make.py` sets for toms). An echo-free tom is one long note that slides, and the search for the first tone got it wrong: it weighs everything by how much noise it expects, and beside a strong, slow note that misled it (a tom at 84 Hz was heard as 71, 11 dB louder than the drum). Everything after that was repair work: 14 to 76 % of the low tom's low end came out as a wave. Now the note and its slide are measured straight from the wave in about a second: every plausible slide is tried, the best is refined, and that one note explains 83 to 97 % of the low end. The fit starts from it and changes the slide ten times more gently than usual, since after a hundred cycles a small mistake is a whole wave. All three starts now give 95 % or more on the low tom and 100 % on the SM one.
- If no single note explains 70 % (the Rusty toms: 48 to 62 %), the fit goes on exactly as before.
- Tried and dropped: slower fades to choose from, learning from .6 or .8 s, starting from the slide the kick method measures.
- **A stricter bar for the low end:** 95 % as a wave, else three more starts (kicks and snares: 80 %). The SM tom passed the old bar with 88 %, and its low end wobbled from hit to hit by 0.9 dB; three more starts gave 100 %, and the rebuilt hit went from 2.6 to 1.1 dB off. The "not quite right" note still only comes under 80 %.

Checked by `toms_check.py` with the plugin's own engine: one hit learned, then compared with real softer hits by band and moment (dB off on average, loudness taken out). "Without its kit" = the setting made without the kit that the drum comes from.

| Tom | The hard hit, rebuilt | Softer hits | Without its kit | Recording turned down | Pitch drop at 30-60 ms, ours / real, cents |
|---|---|---|---|---|---|
| Echo-free high | 1.1 | **2.0** | 2.3 | 6.2 | 140 / 138 |
| Echo-free middle | 1.6 | 3.9 | 4.3 | 7.2 | 234 / 240 |
| Echo-free low | 0.9 | 3.5 | 4.0 | 7.6 | 256 / 255 |
| Rusty 14 | 0.5 | 3.9 | 4.0 | 5.3 | 56 / 51 |
| Rusty 15 | 1.0 | 2.4 | 2.5 | 3.5 | 41 / 25 |
| Rusty 18 | 1.1 | 3.6 | 3.7 | 3.7 | -6 / 4 |
| SM tom 1 (private, never in the setting) | 0.7 | 4.1 | 4.1 | **3.0** | 176 / 175 |

- Before the start from the main note, the three echo-free ones were 4.0, 4.5 and 4.8 dB off on softer hits, and the slide shrank too little.
- Real equal hits are 0.8 to 1.5 dB apart, ours from them 1.3 to 2.1.
- **SM is worse than turning the recording down**: that processed kit hardly loses its click on soft hits, and ours come out about 5 dB too dull there. For such samples the Dynamics knob belongs lower. Rusty 18 gains nothing either.
- On soft hits the slide shrinks about as it should: 21, 22 and 47 cents, real ones 23, 41 and 64.
