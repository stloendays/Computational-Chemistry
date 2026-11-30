"""Key distances per image of the A CI-NEB (Rh(111), A1 CH4* -> A2 CH3* + H*), minimum image in-plane.
Breaking H = the H farthest from C in the FS (A07). Writes _in/A_distances.json."""
import json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))

def load(p):
    L = open(p).read().splitlines()
    cell = np.array([[float(x) for x in L[i].split()] for i in (2, 3, 4)]) * float(L[1])
    spec, cnt = L[5].split(), [int(x) for x in L[6].split()]
    k = 7 + (L[7].strip()[:1] in "sS")
    n = sum(cnt)
    f = np.array([[float(x) for x in L[k + 1 + i].split()[:3]] for i in range(n)])
    sym = [s for s, c in zip(spec, cnt) for _ in range(c)]
    return cell, np.array(sym), f

def d(cell, fa, fb):
    df = fb - fa
    df[..., :2] -= np.round(df[..., :2])
    return np.linalg.norm(df @ cell, axis=-1)

cell, sym, f = load(os.path.join(HERE, "_in", "A07.vasp"))
iC = int(np.where(sym == "C")[0][0]); iH = np.where(sym == "H")[0]; iRh = np.where(sym == "Rh")[0]
hb = int(iH[np.argmax(d(cell, f[iC], f[iH]))])
out = {}
for i in range(8):
    cell, sym, f = load(os.path.join(HERE, "_in", "A%02d.vasp" % i))
    out["%02d" % i] = {"CH": float(d(cell, f[iC], f[hb])),
                       "HRh": float(d(cell, f[hb], f[iRh]).min()),
                       "CRh": float(d(cell, f[iC], f[iRh]).min()),
                       "Cz": float((f[iC] @ cell)[2])}
    print(i, {k: round(v, 3) for k, v in out["%02d" % i].items()})
json.dump(out, open(os.path.join(HERE, "_in", "A_distances.json"), "w"), indent=1)
print("breaking H index (0-based):", hb)
