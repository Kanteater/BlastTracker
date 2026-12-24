#!/bin/bash
# (GPU=1 in front, from the Terminal panel: on the GPU, strictly one at a time, because several at once slow each other to a crawl) three shaken starts per sound, side by side; the best one becomes <name>.npz      bash fits.sh <passes> <steps> <name> ...
cd "$(dirname "$0")"; export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 THREADS=1 KMP_WARNINGS=0 PYTHONWARNINGS=ignore; P=~/dev/modifier-venv/bin/python; O=../out/recipe; A=$1; B=$2; shift 2
for n in "$@"; do rm -f $O/${n}_s[012].npz $O/${n}_s[012].log; done          # so a crash can never pass off an old recipe as a new one
[ -n "$GPU" ] && export DEV=mps PYTORCH_ENABLE_MPS_FALLBACK=1
for n in "$@"; do for s in 0 1 2; do echo $n $s $A $B; done; done | xargs -P $([ -n "$GPU" ] && echo 1 || echo 9) -L 1 sh -c '~/dev/modifier-venv/bin/python fit.py $0 $1 $2 $3 > ../out/recipe/$0_s$1.log 2>&1'
for n in "$@"; do grep -h "done\|Error" $O/${n}_s?.log; $P best.py $n; done
