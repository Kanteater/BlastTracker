# Any sound played like a drum: keep the recording, lay the behaviour over it (23 Dec 2026)

The user's "wacky" test: an actual explosion (`~/dev/FL Kicks/Explosions/soundreality-explosion-fx-343683.mp3`, 5.4 s, private testing, licence not checked). Page: `research/listen/Explosion played like a kick.html`. **User's verdict: pending.**

## The kick engine can't do it
`AT=80 anysound.sh`, nothing adjusted: 99.2% of the thump unexplained, a nonsense bend (7370), then a crash because it found no tones to ring. Expected: it looks at 0.6 s, treats everything below 200 Hz as a few damped tones, and needs noise that dies away. The explosion is rolling rumble at 20-80 Hz that stays loud for 1.6 s. Nothing was changed to make it fit.

## The other way: `overlay.py`
The recording stays. Two things are laid over it, both already measured on real drums, nothing read from or tuned to this sound:
1. **Tone against velocity**: the same rule as the kick engine (`anykick.borrow('muffled')`, half of it, 13 bands x 5 moments), as an equaliser that moves with time. At the recorded velocity it does nothing: without variation the copy equals the recording (-138 dB).
2. **Variation from hit to hit**: band levels wander as on the real drum (about 1 dB); each third of an octave has its wave turned by a random angle (shape changes, level and timing don't); after the strike 40% of the energy is new noise with the recording's own rise and fall.

Measured on the explosion, told 80%: level against the recording in the first 30 ms, lowest / 1.2 kHz / highest band: 100% +5 +7 +8, 60% -2 -5 -8, 40% -5 -11 -14, 20% -9 -17 -21 dB. Two hits are alike by 89% in the strike and 46% in the rumble.

`fresh` (.4) and `turn` (.6) were picked by judgement, not measured. The tail keeps the last measured moment (60-110 ms of a kick), because no kick says what a 5 s tail does.

## What it means
- Two routes for a loaded sound: rebuild it (kicks: real control of bend, ring, slap) or overlay it (everything else). Overlay can't change pitch drop, ring length or contact time.
- Pages: `overlay_page.py <file.wav 44.1 kHz> <start ms> "<title>" "<what>"`, about 10 s.
- MP3: `afconvert` fails in the sandbox; `soundfile` reads it.
