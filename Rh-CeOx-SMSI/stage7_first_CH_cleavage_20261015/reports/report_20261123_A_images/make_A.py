#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Fig_A_images, 2026-11-23: side and top views of the eight images of the converged CI-NEB on clean Rh(111)
(model A, p(3x3), A1 CH4* -> A2 CH3* + H*, job 1539729), same layout as ../report_20261121_B_two_step/Fig_B_images.

Data: _in/A_neb_profile.txt (A CI-NEB 1539729), _in/A_distances.json (dist_A.py), renders/ (render_A.py).
Run with the CatalystForge venv (cfpy)."""
import json
import os
import sys

import matplotlib.image as mpimg

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import style as S                                                     # noqa: E402
import layout                                                         # noqa: E402

BIG = {"font.size": 10, "axes.labelsize": 10.5, "xtick.labelsize": 9.5, "ytick.labelsize": 9.5}
RED, INK = "#C0392B", S.INK
LBL = ["IS", "1", "2", "3", "4", "5", "6", "FS"]
TOP_CROP = 1606 - 977          # keep the same 977 px (same Å per px) as the B side views


def profile(fn):
    e = []
    for ln in open(os.path.join(HERE, "_in", fn)):
        p = ln.split()
        if p and p[0].isdigit() and len(p[0]) == 2:
            e.append(float(p[2]))
    return e


def main():
    S.plt.rcParams.update(dict(S.RC, **BIG))
    eA = profile("A_neb_profile.txt")
    dist = json.load(open(os.path.join(HERE, "_in", "A_distances.json")))
    sub = {"00": "CH$_4$*", "05": "climbing", "07": "CH$_3$* + H*"}
    W, H = 292, 134
    pg = S.Page(W, H)
    cw, gap, x0 = 34.0, 2.0, 3.0
    for j in range(8):
        k, n, title = "%02d" % j, "A%02d" % j, LBL[j]
        xl = x0 + j * (cw + gap)
        side = mpimg.imread(os.path.join(HERE, "renders", n + "_front.png"))[TOP_CROP:]
        top = mpimg.imread(os.path.join(HERE, "renders", n + "_top.png"))
        hs = cw * side.shape[0] / side.shape[1]
        ht = cw * top.shape[0] / top.shape[1]
        a1 = pg.ax(xl, H - 12 - hs, cw, hs)
        a1.imshow(side)
        a1.axis("off")
        a2 = pg.ax(xl, H - 12 - hs - 2 - ht, cw, ht)
        a2.imshow(top)
        a2.axis("off")
        col = RED if k == "05" else INK
        pg.fig.text((xl + cw / 2) / W, 1 - 4.0 / H, ("Image " + title) if title not in ("IS", "FS") else title,
                    ha="center", va="center", fontsize=10, fontweight="bold", color=col)
        if k in sub:
            pg.fig.text((xl + cw / 2) / W, 1 - 8.6 / H, sub[k], ha="center", va="center", fontsize=9, color=col)
        d = dist[k]
        yb = H - 12 - hs - 2 - ht - 4
        txt = ["E = %+.3f eV" % (0.0 if abs(eA[j]) < 5e-4 else eA[j]),
               "C–H %.2f Å" % d["CH"], "H–Rh %.2f Å" % d["HRh"], "C–Rh %.2f Å" % d["CRh"]]
        for i, t in enumerate(txt):
            pg.fig.text((xl + cw / 2) / W, (yb - i * 5.2) / H, t, ha="center", va="top",
                        fontsize=10 if i == 0 else 9.5, fontweight="bold" if i == 0 else "normal",
                        color=col if i == 0 else INK)
    layout.audit(pg.fig)
    pg.save(HERE, "Fig_A_images", rerun_args=[])


if __name__ == "__main__":
    main()
