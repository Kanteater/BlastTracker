#!/bin/bash
# Copies a kick start to finish.  bash anykick.sh <name>  (recordings: <name>24)  -> full copy and one-hit copy
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONWARNINGS=ignore; cd "$(dirname "$0")"; P=~/dev/bp-venv/bin/python; O=${TMPDIR:-/tmp}/ak_$1; N=$1; L=${2:-1,2,3,4,5,6,7,8,9,10,11,12,13,14}; TOP=${L##*,}
$P stray.py ${N}24
if [ -z "$SKIP_THUMP" ]; then $P thump.py ${N}24 $L bend 15 $N 58 > ${O}_t1 2>&1 & $P thump.py ${N}24 one:$TOP:0 bend 10 ${N}_one 35 > ${O}_t2 2>&1 & wait; fi
for n in 0 1 2 3 4 5 6; do ($P ringany.py $N $n; $P ringany.py ${N}_one $n one) > ${O}_r$n 2>&1 & done; wait
$P anykick.py full $N > ${O}_full 2>&1 & $P anykick.py one ${N}_one > ${O}_one 2>&1 & wait
$P check.py ${N}_full > ${O}_cf 2>&1 & $P check.py ${N}_one_borrowed > ${O}_co 2>&1 & $P carry.py $N > ${O}_carry 2>&1 & wait; cat ${O}_full ${O}_one ${O}_carry
