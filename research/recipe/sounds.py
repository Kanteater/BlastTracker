"""The test sounds: name -> (behaviour, the hit the recipe is learned from, strengths in dB under the hardest when the kit was levelled; None = measured from its natural loudness)"""
SOUNDS = dict(kick=('muffled kick', '19', None), groove=('muffled kick', '10', {str(l): 21 * (l / 12 - 1) for l in range(1, 13)}), sm=('muffled kick', '27_1', None), snare=('snare', '7_1', None), snsm=('snare', '28_1', None), dry=('snare', '4_1', None), dryoff=('snare', '4_1', None), naked=('snare', '4_1', None))
OLD = dict(kick='rock_L19', groove='groove_L10')          # the same hits as learned by the old kick engine
def strengths(name, L):
    """dB of force against the hit the recipe is learned from"""
    _, own, g = SOUNDS[name]; g = g or L; return {k: g[k] - g[own] for k in L}
