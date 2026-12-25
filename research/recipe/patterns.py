"""Snare patterns for the listening pages: name -> (seconds per step, steps, snare hits (step, strength in %), kick hits (step, loudness))"""
PAT = dict(ghost=(60 / 96 / 4, 32, [(2, 30), (4, 95), (7, 35), (9, 25), (10, 40), (12, 100), (15, 30), (18, 25), (20, 95), (22, 35), (23, 45), (25, 30), (28, 100), (30, 50), (31, 65)], [(0, 1), (6, .8), (8, .9), (16, 1), (19, .7), (24, .9), (26, .8)]),
           roll=(60 / 130 / 4, 20, [(i, 15 + 85 * (i / 16) ** 1.2 - (6 if i % 2 else 0)) for i in range(17)], []),
           blast=(60 / 210 / 4, 32, [(i, (92, 80, 86, 78)[i // 2 % 4]) for i in range(1, 32, 2)], [(i, 1) for i in range(0, 32, 2)]))
PAT = {k: (a, b, [(s, int(5 * round(p / 5))) for s, p in h], q) for k, (a, b, h, q) in PAT.items()}
