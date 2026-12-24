"""One recipe (from ONE hit) guesses all the other hits of its drum.   python guess.py <name> ...   (modifier-venv)   -> ../out/recipe/guess_<name>.npz: for every real hit 6 fresh guesses, at its strength"""
import sys; from behave import *; from sounds import *
for name in sys.argv[1:]:
    R = np.load(OUT + name + '_all.npz'); g = strengths(name, {k: level(R[k]) for k in R.files}); r = load(OUT + name + '.npz'); np.savez(OUT + f'guess_{name}.npz', **{k: np.array([hit(r, SOUNDS[name][0], g[k], 60 + s, stretch=1.) for s in range(6)]).astype(np.float32) for k in R.files})
