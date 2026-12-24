"""The best of the three starts becomes <name>.npz      python best.py <name> ..."""
import sys, numpy as np, shutil
O = '../out/recipe/'; 
for n in sys.argv[1:]:
    J = [float(np.load(f'{O}{n}_s{s}.npz')['J']) for s in range(3)]; b = int(np.argmin(J)); shutil.copy(f'{O}{n}_s{b}.npz', f'{O}{n}.npz'); print(n, 'best start', b, [round(j, 4) for j in J])
