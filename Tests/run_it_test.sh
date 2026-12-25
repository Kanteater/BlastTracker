#!/bin/zsh
# Tests the .it reader. Needs nothing built first.   Tests/run_it_test.sh [song.it ...]
# Then compares it with our Python reader (research/recipe/itsample.py), value by value, on the
# made-up songs and on any songs given. Skipped if ~/dev/bp-venv isn't there.
set -e
FILES=("${@:A}")
cd "$(dirname "$0")/.."
OUT="${TMPDIR:-/tmp}/ittest"
mkdir -p "$OUT"
DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer xcrun clang++ -std=c++17 -g -O1 -Wall -Wextra \
  -fsanitize=address,undefined -fno-sanitize-recover=all Tests/ItTest.cpp -o "$OUT/it_test"
"$OUT/it_test"
PY=~/dev/bp-venv/bin/python
[ -x "$PY" ] || { echo "no Python here, comparison skipped"; exit 0; }
"$OUT/it_test" write "$OUT"
for f in "$OUT/instruments.it" "$OUT/samples.it" "${FILES[@]}"; do
  [ -n "$f" ] || continue
  "$OUT/it_test" dump "$f" "$OUT/dump"
  OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 "$PY" - "$f" "$OUT/dump" <<'PY'
import sys, struct, collections, numpy as np
sys.path.insert (0, 'research/recipe'); import itsample as I
path, out = sys.argv[1:]; d, S, ins, use = I.read (path); got = np.fromfile (out + '.f32', '<f4'); at = values = 0; bad = []; skipped = []
hits = collections.defaultdict (collections.Counter)
for q, u in use.items():
    for (n, v), m in u.items():
        t, k = ins[q]['keys'][n] if q in ins else (n, q)
        if k in S and k and t < 120 and (q in ins or not ins): hits[k][t] += m
def python (s):
    """itsample's audio, one array per channel. It has no stereo of its own, so this walks to the right side."""
    if s['stereo']:
        n, w = s['n'], 2 if s['wide'] else 1; left = dict (s, stereo=False); p = s['ptr'] + n * w
        if s['packed']:
            p = s['ptr']
            for _ in range (-(-n // (0x8000 // w))): p += 2 + struct.unpack_from ('<H', d, p)[0]
        return [I.audio (d, left), I.audio (d, dict (left, ptr=p))]
    return [I.audio (d, s)]
for line in open (out + '.txt', encoding='utf-8'):
    _, i, name, file, length, frames, ch, rate, vol, gvl, note, noteHits, total, problem = line.rstrip ('\n').split ('\t'); i, frames, ch = int (i), int (frames), int (ch); s = S[i]
    x = got[at:at + frames * ch].reshape (ch, frames); at += frames * ch
    if (name, file, int (length), int (vol), int (gvl)) != (s['name'], s['file'], s['n'], s['vol'], s['gvl']) or int (rate) != (s['rate'] or 8363): bad.append (f'{i}: name, length, rate or volume'); 
    if int (total) != sum (hits[i].values()) or int (noteHits) != max (hits[i].values(), default=0) or (hits[i] and hits[i][int (note)] != int (noteHits)): bad.append (f'{i}: how the song uses it')
    if not s['n']: continue
    if problem: skipped.append (f'{i} ({problem})'); continue
    if s['cvt'] & 2 or (s['cvt'] & 4 and not s['packed']): skipped.append (f'{i} (itsample.py has no such storage)'); continue
    y = python (s); values += frames * ch
    if len (y) != ch or any (len (a) != frames for a in y): bad.append (f'{i}: length'); continue
    off = [k for a, b in zip (x, y) for k in np.flatnonzero (a != b) if not (b[k] == 0 and a[k] == -1 and not s['cvt'] & 1)]   # itsample.py reads the lowest unsigned value as 0
    if off: bad.append (f'{i}: {len (off)} values differ')
print ('FAIL ' if bad else 'PASS ', path.split ('/')[-1], 'against itsample.py:', len (S), 'samples,', values, 'values the same' if not bad else 'values; ' + '; '.join (bad), '| not compared: ' + ', '.join (skipped) if skipped else '')
sys.exit (bool (bad))
PY
done
