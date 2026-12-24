#!/bin/bash
# guesses and checks for the drums, side by side (after fits.sh).     bash all.sh <name> ...
cd "$(dirname "$0")"; export KMP_WARNINGS=0 PYTHONWARNINGS=ignore OPENBLAS_NUM_THREADS=2 VECLIB_MAXIMUM_THREADS=2; P=~/dev/modifier-venv/bin/python; T=${TMPDIR:-/tmp}/rt; mkdir -p $T
for n in "$@"; do ( $P guess.py $n > $T/g_$n 2>&1; ~/dev/bp-venv/bin/python check.py $n more > $T/c_$n 2>&1; $P look.py $n $n > $T/k_$n 2>&1 ) & done; wait
for n in "$@"; do grep -h "Error" $T/[gck]_$n; grep -h ": average miss [0-9]" $T/k_$n | cut -c1-300; grep -A5 "average miss over" $T/c_$n | cut -c1-280; done
