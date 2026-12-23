#!/bin/bash
# One sample in, a playable kick out, under both kick settings, with a listening page (about a minute).
# bash anysound.sh <file.wav> <name> <start of the strike in ms> <clip|clean> "<page title>"          clip = the sample was recorded too hot (flat tops); SKIP_PAGE=1 leaves the page out
# LOFI="13150 8" in front (own sample rate and bits; needs clip): thump, ring and hiss are learned again through the clipper and a decimator together (hot.py), about half a minute more; the page then shows sample, new and earlier copy
# For samples whose pitch drops by itself (808s, processed kicks). For a plain real drum use anykick.sh's one-hit steps: there the bend follows the ring.
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONWARNINGS=ignore; W="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"; cd "$(dirname "$0")"; P=~/dev/bp-venv/bin/python; N=$2; O=${TMPDIR:-/tmp}/as_$N
$P onesample.py "$W" $N $3 && $P thump.py ${N}24 one:1:0 bend 8 ${N}_one 30 curve=.74 start=73 fall=68 upto=900 || exit 1
[ "$4" = clip ] && { $P overdrive.py ${N}24 ${N}_one ${N}_one 4 2.5 || exit 1; }
for n in 0 1 2 3 4 5 6; do $P ringany.py ${N}_one $n one > ${O}_r$n 2>&1 & done; wait
for k in open muffled; do $P anykick.py one ${N}_one $k $k > ${O}_$k 2>&1 & done; wait; tail -qn 1 ${O}_open ${O}_muffled
$P cmpone.py ${N}_one_open ${N}_one_muffled > ${O}_c & $P setting_check.py ${N}_one_open > ${O}_so & $P setting_check.py ${N}_one_muffled > ${O}_sm & wait; cat ${O}_c ${O}_so ${O}_sm
if [ -n "$LOFI" ]; then
  for i in 1 2; do $P hot.py lift $N $([ $i = 2 ] && echo 2) || exit 1; for n in 0 1 2 3 4 5 6; do $P ringany.py ${N}u_one $n one > ${O}_h$n 2>&1 & done; wait; done
  for k in open muffled; do { $P hot.py learn $N $k $LOFI | tail -n 1; $P hot.py set $N $k; } > ${O}_l$k 2>&1 & done; wait; cat ${O}_lopen ${O}_lmuffled; $P mids.py $N ${N}_one_muffled ${N}_hot_open ${N}_hot_muffled
fi
[ -z "$SKIP_PAGE" ] && $P $([ -n "$LOFI" ] && echo hot_page.py || echo one_page.py) $N "$W" "$5"
