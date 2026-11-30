#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Small-report figures, 2026-11-22, for the advisor's question on model B (Ce4O6 layer / Rh(111) p(3x3)):
is CH3 most stable on O, and CH4 on Ce?

Fig_B_sites      : (a) E - E(layer/Rh) - E(CH4, g) of every CH4* and CH3* + OH* state, both layer registries;
                   (b) parameters.
Fig_B_sites_view : side and top views of the states, energy and the key distance under each.

Energies: E0 (sigma -> 0) of the newest relaxation OUTCAR of each system on Vanda (inputs/, inputs_3x3/), read
2026-11-22; G_CH4 -24.03718833 eV. The unrelaxed CH3-Ce + OH point is image 4 of the converged CI-NEB B
(E - E(B5b) = +1.309 eV). Run with cfpy.  Usage: python make_sites.py [1|2]
"""
import os
import sys

import matplotlib.image as mpimg
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import style as S                                                     # noqa: E402
import layout                                                         # noqa: E402

BIG = {"font.size": 10, "axes.labelsize": 10.5, "xtick.labelsize": 9.5, "ytick.labelsize": 9.5}
RED, GREY, INK = "#C0392B", "#5A6480", S.INK
G = -24.03718833
PARENT = {"old": -329.38004710, "new": -329.56571310}
E0 = {"B1_CH4_Ce": -353.42867200, "B2_CH4_Os": -353.45276226, "B3_CH3Ce_HOs": -352.14177676,
      "B4_CH3Os_HOs": -353.08418597, "B5b_CH4_toB4_fromB2": -353.71444320, "B12_CH3Os_HOs_fromB5b": -353.10349630,
      "B14_CH3O43_HO45_fromB5b": -353.39910672}
REG = {"B1_CH4_Ce": "old", "B2_CH4_Os": "old", "B3_CH3Ce_HOs": "old", "B4_CH3Os_HOs": "old",
       "B5b_CH4_toB4_fromB2": "new", "B12_CH3Os_HOs_fromB5b": "new", "B14_CH3O43_HO45_fromB5b": "new"}


def eads(n):
    return E0[n] - PARENT[REG[n]] - G


NEB_IMG4 = eads("B5b_CH4_toB4_fromB2") + 1.309      # CH3-Ce + OH on the current registry, unrelaxed band image


def fig1():
    pg = S.Page(250, 92)
    S.plt.rcParams.update(dict(S.RC, **BIG))
    ax = pg.ax(18, 22, 140, 64)
    S.boxed(ax)
    cats = ["CH$_4$* over Ce", "CH$_4$* over O", "CH$_3$ on Ce + OH", "CH$_3$ on O + OH"]
    old = [(0, eads("B1_CH4_Ce")), (1, eads("B2_CH4_Os")), (2, eads("B3_CH3Ce_HOs")), (3, eads("B4_CH3Os_HOs"))]
    new = [(0, eads("B5b_CH4_toB4_fromB2")), (3, eads("B12_CH3Os_HOs_fromB5b")),
           (3, eads("B14_CH3O43_HO45_fromB5b"))]
    off = 0.13
    ax.scatter([c - off for c, _ in old], [e for _, e in old], s=70, marker="o", color=GREY, edgecolors=INK,
               linewidths=0.6, zorder=3, label="Layer as first relaxed (parent B0)")
    ax.scatter([c + off for c, _ in new], [e for _, e in new], s=70, marker="s", color=RED, edgecolors=INK,
               linewidths=0.6, zorder=3, label="Layer after the 0.5 Å slide (parent B11, used for the NEB)")
    ax.scatter([2 + off], [NEB_IMG4], s=70, marker="s", facecolors="white", edgecolors=RED, linewidths=1.2, zorder=3,
               label="CI-NEB image 4 (unrelaxed)")
    lab = {("o", 0): "B1", ("o", 1): "B2", ("o", 2): "B3", ("o", 3): "B4"}
    for c, e in old:
        ax.text(c - off - 0.09, e, "%s  %+.2f" % (lab[("o", c)], e), ha="right", va="center", fontsize=8.5,
                color=GREY)
    names = ["B5b", "B12 (O41)", "B14 (O44)"]
    for (c, e), nm in zip(new, names):
        ax.text(c + off + 0.09, e, "%s  %+.2f" % (nm, e), ha="left", va="center", fontsize=8.5, color=RED)
    ax.text(2 + off + 0.09, NEB_IMG4, "image 4  %+.2f" % NEB_IMG4, ha="left", va="center", fontsize=8.5, color=RED)
    ax.axhline(0, color=S.MID, lw=0.6)
    ax.set_xticks(range(4))
    ax.set_xticklabels(cats)
    ax.set_xlim(-0.75, 4.45)
    ax.set_ylim(-0.35, 1.55)
    ax.set_ylabel("E − E(layer/Rh) − E(CH$_4$, g)  (eV)")
    layout.legend(ax, loc="upper left")
    pg.letter("a", 2, 89)

    cx = pg.canvas(170, 8, 78, 80)
    rows = [("Method", "PBE+U, U$_{eff}$(Ce 4f) 5 eV"),
            ("", "ENCUT 450 eV, ISPIN 2"),
            ("Cell", "Ce$_4$O$_6$/Rh(111) p(3×3), 51 atoms"),
            ("", "k 4×4×1, ISMEAR 1 / σ 0.10 eV"),
            ("Energy", "E$_0$ (σ→0) of the relaxation"),
            ("", "EDIFFG −0.02 eV/Å"),
            ("Reference", "own parent + CH$_4$(g)"),
            ("", "B11 is 0.186 eV below B0"),
            ("Ce$^{3+}$", "4 in every state")]
    y = 78
    for k, v in rows:
        if k:
            y -= 1.6
            cx.plot([0, 78], [y + 3.4, y + 3.4], color=S.LINE, lw=0.5)
        cx.text(0, y, k, fontsize=9, fontweight="bold", va="center")
        cx.text(24, y, v, fontsize=9, va="center")
        y -= 5.6
    pg.letter("b", 166, 89)
    layout.audit(pg.fig)
    pg.save(HERE, "Fig_B_sites", rerun_args=["1"])


def fig2():
    S.plt.rcParams.update(dict(S.RC, **BIG))
    cols = [("B1_CH4_Ce", "B1", "CH$_4$* over Ce", "old"), ("B2_CH4_Os", "B2", "CH$_4$* over O", "old"),
            ("B5b_CH4_toB4_fromB2", "B5b", "CH$_4$* (NEB IS)", "new"),
            ("B3_CH3Ce_HOs", "B3", "CH$_3$ on Ce + OH", "old"), ("B4_CH3Os_HOs", "B4", "CH$_3$ on O + OH", "old"),
            ("B12_CH3Os_HOs_fromB5b", "B12", "CH$_3$ on O41 + OH", "new"),
            ("B14_CH3O43_HO45_fromB5b", "B14", "CH$_3$ on O44 + OH", "new")]
    key = {"B1": "C–Ce 4.51 Å", "B2": "C–O 3.69 Å", "B5b": "C–Ce 4.21 Å", "B3": "C–Ce 2.63 Å",
           "B4": "C–O 1.43 Å", "B12": "C–O 1.43 Å", "B14": "C–O 1.42 Å"}
    W, H = 292, 132
    pg = S.Page(W, H)
    cw, gap, x0 = 39.0, 2.4, 3.0
    for j, (n, short, title, reg) in enumerate(cols):
        xl = x0 + j * (cw + gap)
        side = mpimg.imread(os.path.join(HERE, "renders", n + "_front.png"))[860:]
        top = mpimg.imread(os.path.join(HERE, "renders", n + "_top.png"))
        hs = cw * side.shape[0] / side.shape[1]
        ht = cw * top.shape[0] / top.shape[1]
        a1 = pg.ax(xl, H - 13 - hs, cw, hs)
        a1.imshow(side)
        a1.axis("off")
        a2 = pg.ax(xl, H - 13 - hs - 2 - ht, cw, ht)
        a2.imshow(top)
        a2.axis("off")
        col = RED if reg == "new" else GREY
        pg.fig.text((xl + cw / 2) / W, 1 - 4.0 / H, short, ha="center", va="center", fontsize=10, fontweight="bold",
                    color=col)
        pg.fig.text((xl + cw / 2) / W, 1 - 8.8 / H, title, ha="center", va="center", fontsize=9, color=INK)
        yb = H - 13 - hs - 2 - ht - 4
        for i, t in enumerate(["%+.3f eV" % eads(n), key[short]]):
            pg.fig.text((xl + cw / 2) / W, (yb - i * 5.2) / H, t, ha="center", va="top",
                        fontsize=10 if i == 0 else 9.5, fontweight="bold" if i == 0 else "normal",
                        color=col if i == 0 else INK)
    layout.audit(pg.fig)
    pg.save(HERE, "Fig_B_sites_view", rerun_args=["2"])


if __name__ == "__main__":
    which = sys.argv[1:] or ["1", "2"]
    if "1" in which:
        fig1()
    if "2" in which:
        fig2()
