#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Progress figures, 2026-11-22: first C-H cleavage of CH4 on the four stage-7 models.

Fig_progress  : (a) energy along each band - A and B converged CI-NEB, C the running ordinary NEB (1598834, latest step),
                D the relaxed end states only (no band); (b) key distances along the current C band; (c) status table.
Fig_C_images  : side and top views of the eight current C images with energy and distances.

Data: _in/A_neb_profile.txt, _in/neb_profile.txt (B), _in/C_neb_profile_now.txt (read 2026-11-22 19:41),
_in/C??.vasp (current C images), D9 -> D11 +0.945 eV and D9 -> D12 -1.179 eV (relaxed E0, stage-7 table).
Run with cfpy.  Usage: python make_progress.py [1|2]
"""
import os
import sys

import matplotlib.image as mpimg
import numpy as np
from ase.io import read

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import style as S                                                     # noqa: E402
import layout                                                         # noqa: E402

BIG = {"font.size": 10, "axes.labelsize": 10.5, "xtick.labelsize": 9.5, "ytick.labelsize": 9.5}
COL = {"A": "#1F4E9A", "B": "#C0392B", "C": "#1E8449", "D": "#7D3C98"}
INK = S.INK
LBL = ["IS", "1", "2", "3", "4", "5", "6", "FS"]


def profile(fn, col=2):
    out = []
    for ln in open(os.path.join(HERE, "_in", fn)):
        p = ln.split()
        if p and p[0].isdigit() and len(p[0]) == 2:
            out.append(float(p[col]))
    return np.array(out)


def c_geometry():
    rows = []
    for k in range(8):
        a = read(os.path.join(HERE, "_in", "C%02d.vasp" % k), format="vasp")
        s = a.get_chemical_symbols()
        D = a.get_all_distances(mic=True)
        c = s.index("C")
        rh = [i for i, x in enumerate(s) if x == "Rh"]
        o = [i for i, x in enumerate(s) if x == "O"]
        assert s[45] == "H" and s[38] == "O"           # H46 breaks off, O39 (cluster O at the perimeter) takes it
        ce = [i for i, x in enumerate(s) if x == "Ce"]
        rows.append({"CH": D[c, 45], "HO": D[45, 38], "CRh": D[c, rh].min(), "CO": D[c, o].min(), "CCe": D[c, ce].min()})
    return rows


def fig1():
    S.plt.rcParams.update(dict(S.RC, **BIG))
    pg = S.Page(292, 92)
    eA, eB, eC = profile("A_neb_profile.txt"), profile("neb_profile.txt"), profile("C_neb_profile_now.txt")
    fC = profile("C_neb_profile_now.txt", 3)
    x = np.arange(8)
    ax = pg.ax(16, 14, 100, 70)
    S.boxed(ax)
    ax.plot(x, eA, "-o", color=COL["A"], lw=1.6, ms=5.5, mec=INK, mew=0.6, label="A  Rh(111), CI-NEB")
    ax.plot(x, eB, "-s", color=COL["B"], lw=1.6, ms=5.5, mec=INK, mew=0.6, label="B  Ce$_4$O$_6$ layer/Rh, CI-NEB")
    ax.plot(x, eC, "--^", color=COL["C"], lw=1.4, ms=6, mfc="white", mec=COL["C"], mew=1.2,
            label="C  Ce$_2$O$_3$ cluster/Rh, NEB running")
    ax.plot([0, 7], [0.0, 0.945], "D", color=COL["D"], ms=6, mec=INK, mew=0.6,
            label="D  Ce$_2$O$_3$/CeO$_2$, end states only")
    ax.text(7.15, 0.945, "+0.95 (CH$_3$• + OH)", ha="left", va="center", fontsize=8.5, color=COL["D"])
    ax.text(4.85, 0.80, "+0.71", ha="right", va="bottom", fontsize=8.5, color=COL["A"])
    ax.text(5.0, eB[5] + 0.07, "+1.36", ha="center", va="bottom", fontsize=8.5, color=COL["B"])
    jC = int(np.argmax(eC))
    ax.text(jC, eC[jC] + 0.07, "+%.2f" % eC[jC], ha="center", va="bottom", fontsize=8.5, color=COL["C"])
    ax.axhline(0, color=S.MID, lw=0.6)
    ax.set_xticks(x)
    ax.set_xticklabels(LBL)
    ax.set_xlim(-0.4, 10.6)
    ax.set_ylim(-0.2, 2.15)
    ax.set_xlabel("Image")
    ax.set_ylabel("E − E(IS) (eV)")
    layout.legend(ax, loc="upper left")
    pg.letter("a", 2, 89)

    g = c_geometry()
    bx = pg.ax(134, 14, 70, 70)
    S.boxed(bx)
    for key, lab, col, mk in [("CH", "C–H (breaking)", "#2C2C2C", "o"), ("HO", "H–O (cluster O)", "#7D3C98", "s"),
                              ("CRh", "C–Rh (nearest)", "#1F4E9A", "^"), ("CCe", "C–Ce (nearest)", "#B7950B", "D")]:
        bx.plot(x, [r[key] for r in g], "-" + mk, color=col, lw=1.4, ms=5, mec=INK, mew=0.6, label=lab)
    bx.set_xticks(x)
    bx.set_xticklabels(LBL)
    bx.set_xlim(-0.4, 7.4)
    bx.set_ylim(0.6, 5.6)
    bx.set_xlabel("Image (C, current band)")
    bx.set_ylabel("Distance (Å)")
    layout.legend(bx, loc="upper right")
    pg.letter("b", 120, 89)

    cx = pg.canvas(212, 6, 78, 82)
    rows = [("A", "E$_a$ 0.714 eV, CI-NEB + 1 imag. mode"),
            ("B", "C–H breaks at image 2→3: ≈1.34 eV"),
            ("", "climbing image on CH$_3$–Ce + OH plateau"),
            ("C", "ordinary NEB, %d steps, 2 Ce$^{3+}$ all images" % int(profile("C_neb_profile_now.txt", 5)[3])),
            ("", "max image +%.2f eV, F$_{max}$ %.2f eV/Å" % (eC.max(), fC[1:7].max())),
            ("D", "ΔE CH$_3$• + OH +0.95 eV (no band)"),
            ("Setup", "PBE+U (Ce 5 eV), 450 eV, ISPIN 2"),
            ("", "Rh(111) p(3×3), CeO$_2$(111) p(2×2)"),
            ("", "NEB 6 images, EDIFFG −0.05 eV/Å")]
    y = 80
    for k, v in rows:
        if k:
            y -= 1.6
            cx.plot([0, 78], [y + 3.4, y + 3.4], color=S.LINE, lw=0.5)
        cx.text(0, y, k, fontsize=9, fontweight="bold", va="center", color=COL.get(k, INK))
        cx.text(14, y, v, fontsize=9, va="center")
        y -= 5.6
    pg.letter("c", 210, 89)
    layout.audit(pg.fig)
    pg.save(HERE, "Fig_progress", rerun_args=["1"])


def fig2():
    S.plt.rcParams.update(dict(S.RC, **BIG))
    eC = profile("C_neb_profile_now.txt")
    g = c_geometry()
    W, H = 292, 140
    pg = S.Page(W, H)
    cw, gap, x0 = 34.0, 2.0, 3.0
    for j in range(8):
        n = "C%02d" % j
        xl = x0 + j * (cw + gap)
        side = mpimg.imread(os.path.join(HERE, "renders", n + "_front.png"))[900:]
        top = mpimg.imread(os.path.join(HERE, "renders", n + "_top.png"))
        hs = cw * side.shape[0] / side.shape[1]
        ht = cw * top.shape[0] / top.shape[1]
        a1 = pg.ax(xl, H - 12 - hs, cw, hs)
        a1.imshow(side)
        a1.axis("off")
        a2 = pg.ax(xl, H - 12 - hs - 2 - ht, cw, ht)
        a2.imshow(top)
        a2.axis("off")
        col = COL["C"] if j == int(np.argmax(eC)) else INK
        title = LBL[j] if LBL[j] in ("IS", "FS") else "Image " + LBL[j]
        pg.fig.text((xl + cw / 2) / W, 1 - 4.0 / H, title, ha="center", va="center", fontsize=10, fontweight="bold",
                    color=col)
        yb = H - 12 - hs - 2 - ht - 4
        r = g[j]
        txt = ["E = %+.3f eV" % (0.0 if abs(eC[j]) < 5e-4 else eC[j]),
               "C–H %.2f Å" % r["CH"], "H–O %.2f Å" % r["HO"], "C–Rh %.2f Å" % r["CRh"], "C–Ce %.2f Å" % r["CCe"]]
        for i, t in enumerate(txt):
            pg.fig.text((xl + cw / 2) / W, (yb - i * 5.2) / H, t, ha="center", va="top",
                        fontsize=10 if i == 0 else 9.5, fontweight="bold" if i == 0 else "normal",
                        color=col if i == 0 else INK)
    layout.audit(pg.fig)
    pg.save(HERE, "Fig_C_images", rerun_args=["2"])


if __name__ == "__main__":
    which = sys.argv[1:] or ["1", "2"]
    if "1" in which:
        fig1()
    if "2" in which:
        fig2()
