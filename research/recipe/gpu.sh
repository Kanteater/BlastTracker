#!/bin/bash
# Speed of the fitter on the normal processor and on the GPU, then the explosion fitted on the GPU. Run from the Terminal panel.      -> ../out/recipe/gpu.log
cd "$(dirname "$0")"; export PYTORCH_ENABLE_MPS_FALLBACK=1 KMP_WARNINGS=0 PYTHONWARNINGS=ignore; P=~/dev/modifier-venv/bin/python; L=../out/recipe/gpu.log; : > $L
for n in snare explosion; do THREADS=4 $P speed.py $n 2>&1 | tee -a $L; DEV=mps $P speed.py $n 2>&1 | tee -a $L; done
DEV=mps $P fit.py explosion 0 6 60 2>&1 | tee -a $L; echo FINISHED >> $L
