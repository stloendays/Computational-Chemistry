#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Small-report figures, 2026-11-21: the converged CI-NEB of model B (Ce4O6 layer / Rh(111) p(3x3),
B5b CH4* -> B14 CH3O* + OH*) holds two steps.

Fig_B_profile : (a) image energies, B and the Rh(111) reference A; (b) key distances per image; (c) parameters.
Fig_B_images  : side and top views of images IS, 2, 3, 5 (climbing), 6, FS, with energy and distances.

Data: _in/neb_profile.txt (B CI-NEB 1595539), _in/A_neb_profile.txt (A CI-NEB 1539729), _in/B_distances.json
(from the image CONTCARs), _in/frequencies.txt (B image-5 frequency run 1596381), renders/ (render_B.py).
Run with the CatalystForge venv (cfpy).  Usage: python make_figs.py [1|2]
"""
import json
import os
import sys

import matplotlib.image as mpimg
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import style as S                                                     # noqa: E402
import layout                                                         # noqa: E402

BIG = {"font.size": 10, "axes.labelsize": 10.5, "xtick.labelsize": 9.5, "ytick.labelsize": 9.5}
RED, BLUE, INK = "#C0392B", "#1F4E9A", S.INK
LBL = ["IS", "1", "2", "3", "4", "5", "6", "FS"]


def profile(fn):
    e = []
    for ln in open(os.path.join(HERE, "_in", fn)):
        p = ln.split()
        if p and p[0].isdigit() and len(p[0]) == 2:
            e.append(float(p[2]))
    return np.array(e)


def fig1():
    plt_rc = dict(S.RC, **BIG)
    pg = S.Page(292, 92)
    S.plt.rcParams.update(plt_rc)
    eB, eA = profile("neb_profile.txt"), profile("A_neb_profile.txt")
    dist = json.load(open(os.path.join(HERE, "_in", "B_distances.json")))
    x = np.arange(8)

    # (a) energies
    ax = pg.ax(16, 14, 100, 70)
    S.boxed(ax)
    ax.plot(x, eA, "-o", color=BLUE, lw=1.6, ms=5.5, mec=INK, mew=0.6, label="A  Rh(111)")
    ax.plot(x, eB, "-s", color=RED, lw=1.6, ms=5.5, mec=INK, mew=0.6, label="B  Ce$_4$O$_6$ layer/Rh(111)")
    ax.scatter([5], [eB[5]], s=150, facecolors="none", edgecolors=RED, linewidths=1.0, zorder=5)
    # under the ringed point: between the B plateau (>= 1.30 eV) and the A rise (<= 0.71 eV) at x 3.9-5.3
    ax.text(4.3, 1.12, "climbing image", ha="center", va="bottom", fontsize=9, color=RED)
    for i, e in enumerate(eB):                  # the same numbers as under the structures in Fig_B_images
        lab = "%+.3f" % (0.0 if abs(e) < 5e-4 else e)
        if i == 7:                              # FS: right of the point (the 6 -> FS segment runs above-left)
            ax.text(i + 0.13, e, lab, ha="left", va="center", fontsize=8.5, color=RED)
        elif i == 2:                            # image 2: upper left (the 2 -> 3 segment rises steeply to the right)
            ax.text(i - 0.1, e + 0.05, lab, ha="right", va="bottom", fontsize=8.5, color=RED)
        else:
            ax.text(i, e + (-0.13 if i == 1 else 0.07), lab, ha="center", va="bottom", fontsize=8.5, color=RED)
    ax.annotate("+0.714 eV", xy=(5, eA[5]), xytext=(3.45, 0.72), fontsize=9, color=BLUE, ha="left",
                arrowprops=dict(arrowstyle="-", color=BLUE, lw=0.7))
    ax.axhline(0, color=S.MID, lw=0.6)
    ax.set_xticks(x)
    ax.set_xticklabels(LBL)
    ax.set_xlim(-0.4, 8.1)
    ax.set_ylim(-0.15, 1.95)
    ax.set_xlabel("Image")
    ax.set_ylabel("E − E(IS) (eV)")
    layout.legend(ax, loc="upper left")
    pg.letter("a", 2, 89)

    # (b) distances
    bx = pg.ax(134, 14, 70, 70)
    S.boxed(bx)
    ser = [("CH", "C–H (breaking)", "#2C2C2C", "o"),
           ("HO", "H–O (acceptor O)", "#7D3C98", "s"),
           ("CCe", "C–Ce", "#B7950B", "^"),
           ("CO", "C–O (methoxy O)", "#C0392B", "D")]
    for key, lab, col, mk in ser:
        bx.plot(x, [dist["%02d" % i][key] for i in x], "-" + mk, color=col, lw=1.4, ms=5, mec=INK, mew=0.6,
                label=lab)
    bx.set_xticks(x)
    bx.set_xticklabels(LBL)
    bx.set_xlim(-0.4, 7.4)
    bx.set_ylim(0.6, 5.0)
    bx.set_xlabel("Image")
    bx.set_ylabel("Distance (Å)")
    layout.legend(bx, loc="upper right")      # top-right: C-H rises late, H-O falls early, both leave it free
    pg.letter("b", 120, 89)

    # (c) parameters
    cx = pg.canvas(212, 6, 78, 82)
    rows = [("Method", "PBE+U, U$_{eff}$(Ce 4f) 5 eV"),
            ("", "ENCUT 450 eV, ISPIN 2"),
            ("Cell", "Ce$_4$O$_6$/Rh(111) p(3×3)"),
            ("", "k 4×4×1, ISMEAR 1 / σ 0.10 eV"),
            ("Band", "6 images, IDPP, FIRE"),
            ("", "IS–FS 5.68 Å, spacing 1.44–1.46 Å"),
            ("CI-NEB", "1 step after the ordinary NEB"),
            ("", "F$_{max}$ ≤ 0.041 eV/Å (EDIFFG −0.05)"),
            ("Ce$^{3+}$", "4 on every image"),
            ("Freq. (image 5)", "C + 4 H free, O/Ce/Rh fixed"),
            ("", "no imaginary mode, lowest 28.5 cm$^{-1}$"),
            ("A reference", "CI-NEB 0.714 eV, 925i cm$^{-1}$ (C–H)")]
    y = 80
    for k, v in rows:
        if k:
            y -= 1.6
            cx.plot([0, 78], [y + 3.4, y + 3.4], color=S.LINE, lw=0.5)
        cx.text(0, y, k, fontsize=9, fontweight="bold", va="center")
        cx.text(25, y, v, fontsize=9, va="center")
        y -= 5.6
    pg.letter("c", 210, 89)

    layout.audit(pg.fig)
    pg.save(HERE, "Fig_B_profile", rerun_args=["1"])


def crop(fn, top=None, bottom=None):
    im = mpimg.imread(fn)
    return im[top:bottom] if top is not None else im


def fig2():
    S.plt.rcParams.update(dict(S.RC, **BIG))
    eB = profile("neb_profile.txt")
    dist = json.load(open(os.path.join(HERE, "_in", "B_distances.json")))
    cols = [("B%02d" % i, "%02d" % i, LBL[i]) for i in range(8)]   # all eight images, labels as in Fig_B_profile
    sub = {"00": "CH$_4$*", "05": "climbing", "07": "CH$_3$O* + OH*"}
    W = 292
    pg = S.Page(W, 140)
    cw, gap, x0 = 34.0, 2.0, 3.0
    for j, (n, k, title) in enumerate(cols):
        xl = x0 + j * (cw + gap)
        side = crop(os.path.join(HERE, "renders", n + "_front.png"), top=840)
        top = crop(os.path.join(HERE, "renders", n + "_top.png"))
        hs = cw * side.shape[0] / side.shape[1]
        ht = cw * top.shape[0] / top.shape[1]
        a1 = pg.ax(xl, 140 - 12 - hs, cw, hs)
        a1.imshow(side)
        a1.axis("off")
        a2 = pg.ax(xl, 140 - 12 - hs - 2 - ht, cw, ht)
        a2.imshow(top)
        a2.axis("off")
        col = RED if k == "05" else INK
        pg.fig.text((xl + cw / 2) / W, 1 - 4.0 / 140, ("Image " + title) if title not in ("IS", "FS") else title,
                    ha="center", va="center", fontsize=10, fontweight="bold", color=col)
        if k in sub:
            pg.fig.text((xl + cw / 2) / W, 1 - 8.6 / 140, sub[k], ha="center", va="center", fontsize=9, color=col)
        d = dist[k]
        yb = 140 - 12 - hs - 2 - ht - 4
        txt = ["E = %+.3f eV" % (0.0 if abs(eB[int(k)]) < 5e-4 else eB[int(k)]),
               "C–H %.2f Å" % d["CH"], "H–O %.2f Å" % d["HO"], "C–Ce %.2f Å" % d["CCe"], "C–O %.2f Å" % d["CO"]]
        for i, t in enumerate(txt):
            pg.fig.text((xl + cw / 2) / W, (yb - i * 5.2) / 140, t, ha="center", va="top",
                        fontsize=10 if i == 0 else 9.5, fontweight="bold" if i == 0 else "normal",
                        color=col if i == 0 else INK)
    layout.audit(pg.fig)
    pg.save(HERE, "Fig_B_images", rerun_args=["2"])


if __name__ == "__main__":
    which = sys.argv[1:] or ["1", "2"]
    if "1" in which:
        fig1()
    if "2" in which:
        fig2()
