"""2026-11-30 advisor (via the user): "摆放位置参考 Rh 上的 CH4，让 Rh 来参与一下吸附".

New C initial state C14: CH4 in the clean-Rh(111) pose of A1_CH4_top (same Rh-C vector and the same CH4
orientation up to a rotation about the surface normal), placed over the interface Rh that carries CH3 in the
C final state C9 (Rh33, 0-based). Slab, cluster, cell, atom order and fixed atoms are those of the accepted C9
CONTCAR; only C41 and H42-H45 are replaced (the OH hydrogen of C9 goes back into CH4, so O38 is bare).
The rotation about z is chosen so that one of the three upper H of CH4 points at O38, the O that takes the H in
C9; among those settings the one with the largest closest contact to the slab/cluster is kept.
NEB C2 afterwards: C14 -> C9 (CH3 drops onto Rh33, that H goes to O38).

    cfpy build_C14_CH4onRh_likeA1_20261130.py   -> next_steps/inputs_C14_20261130/C14_CH4_Rh33top_likeA1/POSCAR
"""
import os

import numpy as np
from ase.io import read, write

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "results", "raw_3x3")
OUT = os.path.join(HERE, "next_steps", "inputs_C14_20261130", "C14_CH4_Rh33top_likeA1")


def mic(cell, v):
    f = np.linalg.solve(np.array(cell).T, v)
    f[:2] -= np.round(f[:2])
    return np.array(cell).T @ f


def rz(t):
    c, s = np.cos(t), np.sin(t)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


a1 = read(os.path.join(RAW, "A1_CH4_top", "CONTCAR"), format="vasp")
c9 = read(os.path.join(RAW, "C9_CH3perimRh_HOp", "CONTCAR"), format="vasp")
s1, s9 = a1.get_chemical_symbols(), c9.get_chemical_symbols()

# A1: CH4 geometry relative to its nearest Rh
iC1 = s1.index("C")
h1 = [i for i, x in enumerate(s1) if x == "H"]
rh1 = [i for i, x in enumerate(s1) if x == "Rh"]
iRh1 = min(rh1, key=lambda j: np.linalg.norm(mic(a1.cell, a1.positions[iC1] - a1.positions[j])))
v_rc = mic(a1.cell, a1.positions[iC1] - a1.positions[iRh1])
hv = np.array([mic(a1.cell, a1.positions[j] - a1.positions[iC1]) for j in h1])
down = int(np.argmin(hv[:, 2]))
print("A1: C over Rh%d, |Rh-C| %.3f A (lateral %.2f, height %.2f); C-H %s; lowest H z-component %.2f"
      % (iRh1, np.linalg.norm(v_rc), np.linalg.norm(v_rc[:2]), v_rc[2],
         " ".join("%.3f" % np.linalg.norm(x) for x in hv), hv[down, 2]))

# C9: Rh carrying CH3, O carrying the transferred H
iC = s9.index("C")
h9 = [i for i, x in enumerate(s9) if x == "H"]
rh9 = [i for i, x in enumerate(s9) if x == "Rh"]
ox9 = [i for i, x in enumerate(s9) if x == "O"]
iRh = min(rh9, key=lambda j: np.linalg.norm(mic(c9.cell, c9.positions[iC] - c9.positions[j])))
hb = max(h9, key=lambda j: np.linalg.norm(mic(c9.cell, c9.positions[j] - c9.positions[iC])))
iO = min(ox9, key=lambda j: np.linalg.norm(mic(c9.cell, c9.positions[hb] - c9.positions[j])))
print("C9: CH3 on Rh%d, transferred H%d on O%d" % (iRh, hb, iO))

pC = c9.positions[iRh] + v_rc
to_O = mic(c9.cell, c9.positions[iO] - pC)
to_O_xy = to_O[:2] / np.linalg.norm(to_O[:2])
others = [i for i in range(len(c9)) if i != iC and i not in h9]
best = None
for t in np.radians(np.arange(0, 360, 1.0)):
    R = rz(t)
    hp = pC + hv @ R.T
    up = [k for k in range(4) if k != down]
    # alignment of the best-pointing upper H with the C -> O38 direction (in plane)
    al = max(np.dot((hv[k] @ R.T)[:2] / np.linalg.norm(hv[k][:2]), to_O_xy) for k in up)
    dmin = min(np.linalg.norm(mic(c9.cell, p - c9.positions[j])) for p in np.vstack([pC, hp]) for j in others)
    key = (round(al, 2), dmin)
    if best is None or key > best[0]:
        best = (key, t, hp)
(al, dmin), t, hp = best
print("rotation %.0f deg: upper H aligned with C->O%d cos %.2f; closest contact to slab/cluster %.2f A"
      % (np.degrees(t), iO, al, dmin))

new = c9.copy()
new.positions[iC] = pC
for k, j in enumerate(h9):
    new.positions[j] = hp[k]
new.wrap()
os.makedirs(OUT, exist_ok=True)
write(os.path.join(OUT, "POSCAR"), new, format="vasp", direct=True, sort=False)
L = open(os.path.join(OUT, "POSCAR")).read().replace("\r\n", "\n")
open(os.path.join(OUT, "POSCAR"), "w", newline="\n").write(L)
dCO = np.linalg.norm(mic(new.cell, new.positions[iC] - new.positions[iO]))
dHO = min(np.linalg.norm(mic(new.cell, new.positions[j] - new.positions[iO])) for j in h9)
dCe = min(np.linalg.norm(mic(new.cell, new.positions[iC] - new.positions[j])) for j, x in enumerate(s9) if x == "Ce")
rep = ("C14_CH4_Rh33top_likeA1: C9 slab/cluster, CH4 in the A1 pose over Rh%d (Rh-C %.2f A), rotation %.0f deg; "
       "C-O%d %.2f A, closest H-O%d %.2f A, C-Ce %.2f A, closest contact %.2f A; z_min %.3f"
       % (iRh, np.linalg.norm(v_rc), np.degrees(t), iO, dCO, iO, dHO, dCe, dmin, new.positions[:, 2].min()))
print(rep)
open(os.path.join(os.path.dirname(OUT), "BUILD_REPORT.txt"), "w", newline="\n").write(rep + "\n")
