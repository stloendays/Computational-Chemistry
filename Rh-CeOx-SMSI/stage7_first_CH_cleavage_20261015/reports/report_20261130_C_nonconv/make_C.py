#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Advisor note 2026-11-30: why the ordinary NEB of model C (Ce2O3 cluster/Rh(111) p(3x3), CH4* -> CH3*(Rh) + OH*)
did not converge, with model B (Ce4O6 layer, converged) as the reference.

Fig_C_why      : (a) image energies at the end of each round + B; (b) Fmax history of images 03 and 06;
                 (c) largest oxide-atom move per image interval, B vs C; (d) parameters.
Fig_C_images   : side and top views of the eight C images at the stop, energy and distances.
Data: _in/C_history_raw.txt (per-step Fmax, E from the image OUTCARs of rounds 3-6), _in/C0*.vasp (images at the stop,
round 6 step 39), _in/B0*.vasp + _in/B_neb_profile.txt (converged B CI-NEB), renders/ (render_C.py).
Run with cfpy.  Usage: python make_C.py [1|2]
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
E_IS, E_FS = -309.93513569, -309.37818545
ROUNDS = [("OUTCAR_before_r4", "round 3"), ("OUTCAR_before_r5", "round 4"),
          ("OUTCAR_before_r6", "round 5"), ("OUTCAR", "round 6 (stopped)")]


def load(p):
    L = open(p).read().splitlines()
    cell = np.array([[float(x) for x in L[i].split()] for i in (2, 3, 4)]) * float(L[1])
    spec, cnt = L[5].split(), [int(x) for x in L[6].split()]
    k = 7 + (L[7].strip()[:1] in "sS")
    n = sum(cnt)
    f = np.array([[float(x) for x in L[k + 1 + i].split()[:3]] for i in range(n)])
    return cell, np.array([s for s, c in zip(spec, cnt) for _ in range(c)]), f


def dmic(cell, a, b):
    df = b - a
    df[..., :2] -= np.round(df[..., :2])
    return np.linalg.norm(df @ cell, axis=-1)


def history():
    h = {}
    for ln in open(os.path.join(HERE, "_in", "C_history_raw.txt")):
        p = ln.split()
        if len(p) == 4 and p[0].isdigit():
            h.setdefault(p[0], {}).setdefault(p[1], []).append((float(p[2]), float(p[3])))
    return h


def oxide_moves(prefix):
    P = [load(os.path.join(HERE, "_in", "%s%02d.vasp" % (prefix, i))) for i in range(8)]
    cell, s, _ = P[0]
    ox = np.where((s == "Ce") | (s == "O"))[0]
    return [float(dmic(cell, P[i][2], P[i + 1][2])[ox].max()) for i in range(7)]


def distances():
    c, s, f7 = load(os.path.join(HERE, "_in", "C07.vasp"))
    iC = int(np.where(s == "C")[0][0])
    iH = np.where(s == "H")[0]
    hb = int(iH[np.argmax(dmic(c, f7[iC], f7[iH]))])
    out = {}
    for i in range(8):
        c, s, f = load(os.path.join(HERE, "_in", "C%02d.vasp" % i))

        def near(a, el):
            return float(dmic(c, f[a], f[np.where(s == el)[0]]).min())
        out["%02d" % i] = {"CH": float(dmic(c, f[iC], f[hb])), "HO": near(hb, "O"), "CCe": near(iC, "Ce"),
                           "CRh": near(iC, "Rh")}
    json.dump(out, open(os.path.join(HERE, "_in", "C_distances.json"), "w"), indent=1)
    return out


def b_profile():
    e = []
    for ln in open(os.path.join(HERE, "_in", "B_neb_profile.txt")):
        p = ln.split()
        if p and p[0].isdigit() and len(p[0]) == 2:
            e.append(float(p[2]))
    return np.array(e)


def fig1():
    S.plt.rcParams.update(dict(S.RC, **BIG))
    h = history()
    W, H = 292, 160
    pg = S.Page(W, H)
    x = np.arange(8)
    cols = ["#9AA5B8", "#5C7FB8", "#1F4E9A", RED]

    # (a) energy profile at the end of each round
    ax = pg.ax(16, 92, 112, 60)
    S.boxed(ax)
    ax.plot(x, b_profile(), "--s", color="#7F7F7F", lw=1.2, ms=4.5, mec=INK, mew=0.5, label="B layer, converged")
    for (key, lab), col in zip(ROUNDS, cols):
        e = [0.0] + [h["%02d" % k][key][-1][1] - E_IS for k in range(1, 7)] + [E_FS - E_IS]
        ax.plot(x, e, "-o", color=col, lw=1.5, ms=5, mec=INK, mew=0.5, label="C cluster, " + lab)
    ax.set_xticks(x)
    ax.set_xticklabels(LBL)
    ax.set_xlim(-0.4, 7.4)
    ax.set_ylim(-0.15, 2.45)
    ax.set_xlabel("Image")
    ax.set_ylabel("E − E(IS) (eV)")
    layout.legend(ax, loc="upper left", fontsize=8.5)
    pg.letter("a", 2, 156)

    # (b) Fmax history, images 3 and 6, rounds 3-6 concatenated
    bx = pg.ax(150, 92, 132, 60)
    S.boxed(bx)
    n0, bounds = 0, []
    for key, _ in ROUNDS:
        n0 += len(h["03"][key])
        bounds.append(n0)
    for im, col, lab in [("03", BLUE, "image 3 (C–H cleavage)"), ("06", RED, "image 6 (CH$_3$ onto Rh)")]:
        y = [fm for key, _ in ROUNDS for fm, _ in h[im][key]]
        bx.plot(np.arange(1, len(y) + 1), y, "-", color=col, lw=1.2, label=lab)
    for b in bounds[:-1]:
        bx.axvline(b + 0.5, color=S.MID, lw=0.6, ls=":")
    bx.axhline(0.05, color=INK, lw=0.8, ls="--")
    bx.text(bounds[-1] - 2, 0.058, "criterion 0.05 eV/Å", ha="right", va="bottom", fontsize=8.5)
    bx.set_yscale("log")
    bx.set_ylim(0.02, 40)
    for b0, b1, r in zip([0] + bounds[:-1], bounds, [3, 4, 5, 6]):
        bx.text((b0 + b1) / 2, 2.6, "round %d" % r, ha="center", va="bottom", fontsize=8.5, color=S.MID)
    bx.set_xlim(0, bounds[-1] + 1)
    bx.set_xlabel("Ionic step (rounds 3–6)")
    bx.set_ylabel("F$_{max}$ (eV/Å)")
    layout.legend(bx, loc="upper right", fontsize=8.5, ncol=2)
    pg.letter("b", 136, 156)

    # (c) largest oxide-atom move between neighbouring images
    cx = pg.ax(16, 14, 112, 58)
    S.boxed(cx)
    mb, mc = oxide_moves("B"), oxide_moves("C")
    xi = np.arange(7)
    cx.bar(xi - 0.19, mb, 0.36, color="#9A9A9A", edgecolor=INK, lw=0.5, label="B Ce$_4$O$_6$ layer (converged)")
    cx.bar(xi + 0.19, mc, 0.36, color=RED, edgecolor=INK, lw=0.5, label="C Ce$_2$O$_3$ cluster (stopped)")
    cx.set_xticks(xi)
    cx.set_xticklabels(["%s→%s" % (LBL[i], LBL[i + 1]) for i in range(7)])
    cx.set_ylim(0, 1.45)
    cx.set_xlabel("Image interval")
    cx.set_ylabel("Largest Ce/O move (Å)")
    layout.legend(cx, loc="upper left", fontsize=8.5)
    pg.letter("c", 2, 76)

    # (d) parameters
    dx = pg.canvas(150, 6, 136, 70)
    rows = [("Method", "PBE+U, U$_{eff}$(Ce 4f) 5 eV, ENCUT 450 eV, ISPIN 2"),
            ("Cell", "Ce$_2$O$_3$ cluster/Rh(111) p(3×3), 4 Rh layers, k 4×4×1"),
            ("Band", "6 images, IDPP, FIRE (IOPT 7), spring −5 eV/Å$^2$"),
            ("", "IS–FS 5.79 Å (dist.pl), image spacing 0.83 Å"),
            ("Run", "rounds 3–6, 394 ionic steps, 72 h per round"),
            ("", "criterion F$_{max}$ ≤ 0.05 eV/Å; at the stop 0.05–1.89"),
            ("Ce$^{3+}$", "2 on every image in every round"),
            ("Path", "C–H cleavage → CH$_3$–Ce + OH (+0.72 eV)"),
            ("", "→ CH$_3$ onto interface Rh + cluster rearranges")]
    y = 66
    for k, v in rows:
        if k:
            y -= 1.4
            dx.plot([0, 136], [y + 3.4, y + 3.4], color=S.LINE, lw=0.5)
        dx.text(0, y, k, fontsize=9, fontweight="bold", va="center")
        dx.text(22, y, v, fontsize=9, va="center")
        y -= 5.8
    pg.letter("d", 136, 76)

    layout.audit(pg.fig)
    pg.save(HERE, "Fig_C_why", rerun_args=["1"])


def fig2():
    S.plt.rcParams.update(dict(S.RC, **BIG))
    h = history()
    dist = distances()
    E = [0.0] + [h["%02d" % k]["OUTCAR"][-1][1] - E_IS for k in range(1, 7)] + [E_FS - E_IS]
    sub = {"00": "CH$_4$*", "04": "CH$_3$–Ce + OH", "06": "F$_{max}$ 1.89 eV/Å", "07": "CH$_3$*(Rh) + OH*"}
    W, H = 292, 140
    pg = S.Page(W, H)
    cw, gap, x0 = 34.0, 2.0, 3.0
    for j in range(8):
        k, n = "%02d" % j, "C%02d" % j
        xl = x0 + j * (cw + gap)
        side = mpimg.imread(os.path.join(HERE, "renders", n + "_front.png"))[1851 - 977:]
        top = mpimg.imread(os.path.join(HERE, "renders", n + "_top.png"))
        o = (side.shape[1] - 521) // 2            # renders are 521-526 px wide: keep the same 521 px in every column
        side = side[:, o:o + 521]
        o = (top.shape[0] - 521) // 2
        top = top[o:o + 521]
        hs = cw * side.shape[0] / side.shape[1]
        ht = cw * top.shape[0] / top.shape[1]
        a1 = pg.ax(xl, H - 12 - hs, cw, hs)
        a1.imshow(side)
        a1.axis("off")
        a2 = pg.ax(xl, H - 12 - hs - 2 - ht, cw, ht)
        a2.imshow(top)
        a2.axis("off")
        col = RED if k == "06" else INK
        t = LBL[j]
        pg.fig.text((xl + cw / 2) / W, 1 - 4.0 / H, ("Image " + t) if t not in ("IS", "FS") else t,
                    ha="center", va="center", fontsize=10, fontweight="bold", color=col)
        if k in sub:
            pg.fig.text((xl + cw / 2) / W, 1 - 8.6 / H, sub[k], ha="center", va="center", fontsize=9, color=col)
        d = dist[k]
        yb = H - 12 - hs - 2 - ht - 4
        txt = ["E = %+.3f eV" % (0.0 if abs(E[j]) < 5e-4 else E[j]),
               "C–H %.2f Å" % d["CH"], "H–O %.2f Å" % d["HO"], "C–Ce %.2f Å" % d["CCe"], "C–Rh %.2f Å" % d["CRh"]]
        for i, tx in enumerate(txt):
            pg.fig.text((xl + cw / 2) / W, (yb - i * 5.2) / H, tx, ha="center", va="top",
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
