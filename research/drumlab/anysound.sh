#!/bin/bash
# One sample in, a playable kick out, under both kick settings, with a listening page (about a minute).
# bash anysound.sh <file.wav> <name> <start of the strike in ms> <clip|clean> "<page title>"          clip = the sample was recorded too hot (flat tops); SKIP_PAGE=1 leaves the page out
# CRUSH="13150 8" in front (own sample rate and bits): clipping and a decimator as an effect on the finished copy (crush_fit.py); the drum itself stays as it is
# SKIP_THUMP=1 in front: keep the thump from the last run
# AT=80 in front: also a muffled copy with the sample placed at 80% of the velocity range (<name>_one_at80, and <name>_crush_at80 with CRUSH)
# The first guesses for the pitch drop are read from the sample (glide.py), nothing is typed in per sample.
# For samples whose pitch drops by itself (808s, processed kicks). For a plain real drum use anykick.sh's one-hit steps: there the bend follows the ring.
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONWARNINGS=ignore; W="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"; cd "$(dirname "$0")"; P=~/dev/bp-venv/bin/python; N=$2; O=${TMPDIR:-/tmp}/as_$N
[ -z "$SKIP_THUMP" ] && { $P onesample.py "$W" $N $3 && $P thump.py ${N}24 one:1:0 bend 8 ${N}_one 30 curve=.74 $($P glide.py ${N}24 2>/dev/null) upto=900 || exit 1; }
[ -z "$SKIP_THUMP" ] && [ "$4" = clip ] && { $P overdrive.py ${N}24 ${N}_one ${N}_one 4 2.5 || exit 1; }
for n in 0 1 2 3 4 5 6; do $P ringany.py ${N}_one $n one > ${O}_r$n 2>&1 & done; wait
for k in open muffled; do $P anykick.py one ${N}_one $k $k > ${O}_$k 2>&1 & done; [ -n "$AT" ] && $P anykick.py one ${N}_one muffled at$AT 1 $(echo "(100-$AT)*.21" | bc -l) > ${O}_at 2>&1 & wait; [ -n "$AT" ] && cat ${O}_at; tail -qn 1 ${O}_open ${O}_muffled
$P cmpone.py ${N}_one_open ${N}_one_muffled > ${O}_c & $P setting_check.py ${N}_one_open > ${O}_so & $P setting_check.py ${N}_one_muffled > ${O}_sm & wait; cat ${O}_c ${O}_so ${O}_sm
if [ -n "$CRUSH" ]; then for k in open muffled ${AT:+at$AT}; do $P crush_fit.py $N ${N}_one_$k $CRUSH ${N}_crush_$k > ${O}_k$k 2>&1 & done; wait; cat ${O}_kopen ${O}_kmuffled ${AT:+${O}_kat$AT}; fi
[ -z "$SKIP_PAGE" ] && $P $([ -n "$CRUSH" ] && echo crush_page.py || echo one_page.py) $N "$W" "$5"
