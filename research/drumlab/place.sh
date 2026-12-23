#!/bin/bash
# Copies a drum from ONE of its hits, told how far below the hardest that hit was.   bash place.sh <drum> <kind> <strength:take:dB below the hardest> ... (takes count from 0; not one that stray.py lists)     e.g. bash place.sh unruly muffled 8:1:0 4:1:4.3
# MUCH=1 in front: the setting's full change of tone (left out = the kind's own starting value), OUT=placedhalf: another name for the result, SKIP_THUMP=1 / SKIP_RING=1: keep what is already learned
# -> ../out/kicks/any_<drum>_L<strength>_one_placed.pkl      (kick 0.40 = the bend curve of the muffled setting, 0.74 = open)
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONWARNINGS=ignore; cd "$(dirname "$0")"; P=~/dev/bp-venv/bin/python; D=$1; K=$2; shift 2; O=${TMPDIR:-/tmp}/pl_$D; C=$([ $K = open ] && echo .74 || echo .40)
[ -z "$SKIP_THUMP" ] && for q in "$@"; do IFS=: read l r u <<< "$q"; $P thump.py ${D}24 one:$l:$r bend 10 ${D}_L${l}_one 28 curve=$C > ${O}_t$l 2>&1 & done; wait
for q in "$@"; do IFS=: read l r u <<< "$q"; for n in 0 1 2 3 4 5 6; do echo ${D}_L${l}_one $n one; done; done | xargs -P 9 -L 1 $P $([ -n "$SKIP_RING" ] && echo -c pass || echo ringany.py) > ${O}_r 2>&1; grep -q Error ${O}_r && { grep -h Error ${O}_r | sort | uniq -c; exit 1; }
for q in "$@"; do IFS=: read l r u <<< "$q"; $P anykick.py one ${D}_L${l}_one $K ${OUT:-placed} 1 $u $MUCH > ${O}_o$l 2>&1 & done; wait
for q in "$@"; do IFS=: read l r u <<< "$q"; head -1 ${O}_t$l | cut -c1-170; tail -2 ${O}_o$l | cut -c1-260; done; grep -h Error ${O}_* | sort | uniq -c; true
